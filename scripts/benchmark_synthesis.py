#!/usr/bin/env python3
"""benchmark_synthesis.py - Reproducible TTS synthesis benchmark for ReadAloud.

Measures:
  1. Cold voice load time (ms)
  2. Warm cached voice load time (ms)
  3. Time-to-First-Audio (TTFA, ms) - Sentence 1 ready
  4. Total generation time (s) & Real-Time Factor (RTF = gen_time / audio_duration)
  5. Comparison across sequential (baseline), cached, parallel CPU workers, and providers.
"""

import argparse
import concurrent.futures
import json
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Automatically include local build-dir site-packages if piper is not in default sys.path
for candidate in (
    REPO_ROOT / "build-dir" / "files" / f"lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages",
    REPO_ROOT / ".flatpak-builder/build/readaloud-13/dist/staging-deb/usr/lib/readaloud/venv" / f"lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages",
):
    if candidate.is_dir() and str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

import numpy as np
import onnxruntime
from piper import PiperConfig, PiperVoice, SynthesisConfig

from src.paths import get_espeak_data_dir, get_model_search_paths
from src.reader import extract_sentences_and_words

SAMPLE_SENTENCES = [
    "ReadAloud transforms written text into natural-sounding speech directly on your computer.",
    "Every syllable is synthesized locally using efficient neural voice models without requiring an internet connection.",
    "During audio playback, each spoken word is highlighted in real time while the page scrolls smoothly to keep your place in view.",
    "When you open a multi-chapter book or PDF document, chapters are neatly organized into separate tabs for effortless navigation.",
    "Intelligent sentence segmentation joins hyphenated words across line breaks and protects common abbreviations like Dr. and Mr. from awkward pauses.",
    "Users can switch between British and American English accents on the fly, choosing faster models for instant previews or high-fidelity models for rich narration.",
    "Even when adjusting playback speed from deliberate study pacing up to rapid reading rates, vocal pitch remains clear and natural.",
    "Hardware acceleration and parallel sentence processing allow modern multi-core processors and dedicated graphics cards to generate audio significantly faster.",
    "Because progressive streaming begins playing the very first sentence as soon as it is ready, you no longer have to wait for an entire article to finish generating.",
    "All documents, study notes, and exported recordings remain completely private under your personal control at all times.",
]


def resolve_voice(voice_id: str) -> tuple[Path, Path]:
    for base in [REPO_ROOT / "models", *get_model_search_paths()]:
        m = Path(base) / f"{voice_id}.onnx"
        c = Path(base) / f"{voice_id}.onnx.json"
        if m.is_file() and c.is_file():
            return m, c
    raise FileNotFoundError(f"Could not find model files for '{voice_id}'")


def build_text(num_sentences: int) -> str:
    out = []
    for i in range(num_sentences):
        out.append(SAMPLE_SENTENCES[i % len(SAMPLE_SENTENCES)])
    return " ".join(out)


def benchmark_legacy_baseline(model_path: Path, config_path: Path, espeak_dir: Path, text: str) -> dict:
    """Simulates exact pre-optimization Reader._synthesize_audio behavior (reload model + sequential loop + wait all)."""
    t0 = time.perf_counter()
    voice = PiperVoice.load(str(model_path), str(config_path), espeak_data_dir=str(espeak_dir))
    t_loaded = time.perf_counter()

    sentences = extract_sentences_and_words(text)
    syn_config = SynthesisConfig(length_scale=0.8)
    total_samples = 0
    first_sent_ready = None

    for idx, s in enumerate(sentences):
        chunks = list(voice.synthesize(s["sentence_text"], syn_config=syn_config))
        total_samples += sum(len(c.audio_int16_bytes) // 2 for c in chunks)
        if idx == 0:
            first_sent_ready = time.perf_counter()

    t_done = time.perf_counter()
    audio_dur = total_samples / float(voice.config.sample_rate)
    total_time = t_done - t0
    return {
        "mode": "baseline_sequential_uncached",
        "load_ms": (t_loaded - t0) * 1000.0,
        "ttfa_ms": total_time * 1000.0,  # Legacy blocks playback until ALL sentences complete
        "first_sent_ms": ((first_sent_ready or t_done) - t0) * 1000.0,
        "total_s": total_time,
        "audio_s": audio_dur,
        "rtf": total_time / max(audio_dur, 1e-6),
        "speedup_vs_realtime": audio_dur / max(total_time, 1e-6),
    }


def create_optimized_voice(model_path: Path, config_path: Path, espeak_dir: Path, provider: str, intra_threads: int) -> PiperVoice:
    with open(config_path, "r", encoding="utf-8") as f:
        config_dict = json.load(f)

    opts = onnxruntime.SessionOptions()
    opts.graph_optimization_level = onnxruntime.GraphOptimizationLevel.ORT_ENABLE_ALL
    if intra_threads > 0:
        opts.intra_op_num_threads = intra_threads
        opts.inter_op_num_threads = 1

    avail = onnxruntime.get_available_providers()
    if provider == "cuda" and "CUDAExecutionProvider" in avail:
        providers = [("CUDAExecutionProvider", {"cudnn_conv_algo_search": "HEURISTIC"}), "CPUExecutionProvider"]
    elif provider == "dml" and "DmlExecutionProvider" in avail:
        providers = ["DmlExecutionProvider", "CPUExecutionProvider"]
    elif provider == "auto":
        providers = []
        if "CUDAExecutionProvider" in avail:
            providers.append(("CUDAExecutionProvider", {"cudnn_conv_algo_search": "HEURISTIC"}))
        if "DmlExecutionProvider" in avail:
            providers.append("DmlExecutionProvider")
        providers.append("CPUExecutionProvider")
    else:
        providers = ["CPUExecutionProvider"]

    session = onnxruntime.InferenceSession(str(model_path), sess_options=opts, providers=providers)
    return PiperVoice(
        config=PiperConfig.from_dict(config_dict),
        session=session,
        espeak_data_dir=espeak_dir,
    )


def benchmark_optimized(
    voice: PiperVoice,
    text: str,
    workers: int,
    label: str,
) -> dict:
    """Simulates warm cached voice + streaming TTFA + parallel CPU inference workers."""
    t0 = time.perf_counter()
    sentences = extract_sentences_and_words(text)
    syn_config = SynthesisConfig(length_scale=0.8)

    def synth_phoneme_ids(p_ids: list[int]) -> int:
        audio = voice.phoneme_ids_to_audio(p_ids, syn_config)
        if isinstance(audio, tuple):
            audio = audio[0]
        return int(audio.shape[0])

    total_samples = 0
    ttfa_ms = None

    if workers <= 1:
        for idx, s in enumerate(sentences):
            sent_samples = 0
            for phonemes in voice.phonemize(s["sentence_text"]):
                if phonemes:
                    p_ids = voice.phonemes_to_ids(phonemes)
                    sent_samples += synth_phoneme_ids(p_ids)
            total_samples += sent_samples
            if idx == 0:
                ttfa_ms = (time.perf_counter() - t0) * 1000.0
    else:
        # Synthesize Sentence 0 solo for minimal TTFA, then dispatch Sentences 1..N-1 across workers
        s0_samples = 0
        for phonemes in voice.phonemize(sentences[0]["sentence_text"]):
            if phonemes:
                s0_samples += synth_phoneme_ids(voice.phonemes_to_ids(phonemes))
        total_samples += s0_samples
        ttfa_ms = (time.perf_counter() - t0) * 1000.0

        if len(sentences) > 1:
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                futures_by_sent: list[list[concurrent.futures.Future]] = []
                for s in sentences[1:]:
                    sent_futs = []
                    for phonemes in voice.phonemize(s["sentence_text"]):
                        if phonemes:
                            p_ids = voice.phonemes_to_ids(phonemes)
                            sent_futs.append(pool.submit(synth_phoneme_ids, p_ids))
                    futures_by_sent.append(sent_futs)

                for sent_futs in futures_by_sent:
                    total_samples += sum(f.result() for f in sent_futs)

    t_done = time.perf_counter()
    total_time = t_done - t0
    audio_dur = total_samples / float(voice.config.sample_rate)
    return {
        "mode": label,
        "load_ms": 0.0,
        "ttfa_ms": ttfa_ms if ttfa_ms is not None else total_time * 1000.0,
        "total_s": total_time,
        "audio_s": audio_dur,
        "rtf": total_time / max(audio_dur, 1e-6),
        "speedup_vs_realtime": audio_dur / max(total_time, 1e-6),
    }


def main():
    parser = argparse.ArgumentParser(description="Benchmark ReadAloud TTS synthesis")
    parser.add_argument(
        "--voices",
        nargs="+",
        default=["en_US-ryan-low", "en_GB-alan-medium", "en_GB-cori-high"],
        help="Voice IDs to benchmark",
    )
    parser.add_argument("--sentences", type=int, default=20, help="Number of sentences in test passage")
    parser.add_argument("--provider", default="auto", choices=["cpu", "cuda", "dml", "auto"])
    args = parser.parse_args()

    espeak_dir = get_espeak_data_dir()
    if not espeak_dir:
        for p in sys.path:
            cand = Path(p) / "piper" / "espeak-ng-data"
            if (cand / "phontab").is_file():
                espeak_dir = cand
                break
    if not espeak_dir:
        raise RuntimeError("Could not locate espeak-ng-data")

    os.environ["ESPEAK_DATA_PATH"] = str(espeak_dir)
    os.environ["ESPEAK_DATA_DIR"] = str(espeak_dir)

    text = build_text(args.sentences)
    phys_cores = max(1, (os.cpu_count() or 4) // 2)
    print(f"ONNX Runtime {onnxruntime.__version__} | Providers: {onnxruntime.get_available_providers()}")
    print(f"Logical CPUs: {os.cpu_count()} (~{phys_cores} physical cores) | Test length: {args.sentences} sentences\n")

    header = f"{'Voice':<22} {'Configuration':<32} {'TTFA (ms)':>10} {'Total (s)':>10} {'Audio (s)':>10} {'RTF':>7} {'xRT':>7}"
    print(header)
    print("-" * len(header))

    for voice_id in args.voices:
        try:
            model_path, config_path = resolve_voice(voice_id)
        except FileNotFoundError as e:
            print(f"Skipping {voice_id}: {e}")
            continue

        base = benchmark_legacy_baseline(model_path, config_path, Path(espeak_dir), text)
        print(
            f"{voice_id:<22} {'1. Legacy (uncached+blocking)':<32} "
            f"{base['ttfa_ms']:>10.0f} {base['total_s']:>10.2f} {base['audio_s']:>10.1f} "
            f"{base['rtf']:>7.3f} {base['speedup_vs_realtime']:>6.1f}x"
        )

        # Cached + Streaming (1 worker, intra_threads=phys_cores)
        v1 = create_optimized_voice(model_path, config_path, Path(espeak_dir), args.provider, phys_cores)
        active_ep = v1.session.get_providers()[0]
        r1 = benchmark_optimized(v1, text, workers=1, label=f"2. Cached+Stream ({active_ep[:6]}, 1w)")
        print(
            f"{voice_id:<22} {r1['mode']:<32} "
            f"{r1['ttfa_ms']:>10.0f} {r1['total_s']:>10.2f} {r1['audio_s']:>10.1f} "
            f"{r1['rtf']:>7.3f} {r1['speedup_vs_realtime']:>6.1f}x"
        )

        if active_ep == "CPUExecutionProvider" and phys_cores >= 2:
            from src.acceleration import compute_optimal_cpu_topology
            workers, intra = compute_optimal_cpu_topology(model_path)
            vp = create_optimized_voice(model_path, config_path, Path(espeak_dir), "cpu", intra)
            rp = benchmark_optimized(vp, text, workers=workers, label=f"3. Adaptive Production ({workers}w×{intra}t)")
            print(
                f"{voice_id:<22} {rp['mode']:<32} "
                f"{rp['ttfa_ms']:>10.0f} {rp['total_s']:>10.2f} {rp['audio_s']:>10.1f} "
                f"{rp['rtf']:>7.3f} {rp['speedup_vs_realtime']:>6.1f}x"
            )
        print()


if __name__ == "__main__":
    main()
