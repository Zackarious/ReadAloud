# src/subtitle_exporter.py
"""Time-synced SubRip (.srt) subtitle generator for ReadAloud.

Converts Piper neural TTS word-level timing maps (`Reader.word_timings`) into
broadcast-friendly, two-line balanced `.srt` caption cues for pairing with
exported `.mp3` and `.wav` audio files or standalone `.srt` export.
"""

from __future__ import annotations

import os
import re
import wave
from pathlib import Path
from typing import Iterable, Sequence

_SENTENCE_END_RE = re.compile(r'[.!?]+["\'”’)\]}]*$')
_CLAUSE_END_RE = re.compile(r'[,;:—–]+["\'”’)\]}]*$')


def format_srt_timestamp(seconds: float) -> str:
    """Formats a timestamp in seconds as SubRip `HH:MM:SS,mmm`."""
    clamped = max(0.0, float(seconds or 0.0))
    total_ms = int(round(clamped * 1000.0))
    hours, rem_ms = divmod(total_ms, 3_600_000)
    minutes, rem_ms = divmod(rem_ms, 60_000)
    secs, millis = divmod(rem_ms, 1_000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def wrap_cue_text(text: str, max_line_length: int = 42) -> str:
    """Balances a subtitle cue into 1 or 2 readable lines without splitting words."""
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned or len(cleaned) <= max_line_length or " " not in cleaned:
        return cleaned

    words = cleaned.split(" ")
    if len(words) <= 1:
        return cleaned

    # Find the split index that minimizes the maximum line width (balanced 2-line caption)
    best_split = 1
    best_score = len(cleaned) + 100
    midpoint = len(cleaned) / 2.0
    running_len = 0

    for idx in range(1, len(words)):
        running_len += len(words[idx - 1]) + (1 if idx > 1 else 0)
        left_len = running_len
        right_len = len(cleaned) - left_len - 1
        longest = max(left_len, right_len)
        imbalance = abs(left_len - midpoint)
        # Prefer splits where both lines stay <= max_line_length, otherwise most balanced split
        penalty = 0 if longest <= max_line_length else (longest - max_line_length) * 4
        score = penalty + imbalance
        if score < best_score:
            best_score = score
            best_split = idx

    line1 = " ".join(words[:best_split]).strip()
    line2 = " ".join(words[best_split:]).strip()
    if not line1 or not line2:
        return cleaned
    return f"{line1}\n{line2}"


def synthesize_fallback_word_timings(text: str, total_duration: float) -> list[dict]:
    """Builds proportional word timings when only plain text and total audio duration are available."""
    tokens = [tok for tok in re.split(r"\s+", (text or "").strip()) if tok]
    if not tokens:
        return []

    dur = max(0.25, float(total_duration or 0.0))
    if dur <= 0.25 and len(tokens) > 1:
        # Approximate ~150 wpm if WAV duration was unavailable
        dur = max(0.8, len(tokens) * 0.4)

    weights = [max(1.0, float(len(tok))) for tok in tokens]
    total_weight = sum(weights) or 1.0

    timings: list[dict] = []
    cursor = 0.0
    for tok, w in zip(tokens, weights):
        span = (w / total_weight) * dur
        timings.append({
            "word": tok,
            "start_time": cursor,
            "end_time": cursor + span,
        })
        cursor += span
    return timings


def group_word_timings_into_cues(
    word_timings: Iterable[dict],
    max_chars_per_cue: int = 84,
    max_words_per_cue: int = 14,
    max_cue_duration: float = 6.0,
    max_line_length: int = 42,
) -> list[dict]:
    """Groups word-level timing records into natural, sentence-aware SubRip subtitle cues."""
    valid_words: list[dict] = []
    for item in word_timings or ():
        if not isinstance(item, dict):
            continue
        word_str = re.sub(r"\s+", " ", str(item.get("word") or "")).strip()
        if not word_str:
            continue
        start_t = max(0.0, float(item.get("start_time", 0.0) or 0.0))
        end_t = max(start_t, float(item.get("end_time", start_t) or start_t))
        valid_words.append({
            "word": word_str,
            "start_time": start_t,
            "end_time": end_t,
        })

    if not valid_words:
        return []

    raw_cues: list[dict] = []
    cur_words: list[str] = []
    cur_start = 0.0
    cur_end = 0.0
    cur_chars = 0

    def flush_current():
        nonlocal cur_words, cur_start, cur_end, cur_chars
        if not cur_words:
            return
        cue_end = max(cur_end, cur_start + 0.08)
        raw_cues.append({
            "start_time": cur_start,
            "end_time": cue_end,
            "text": wrap_cue_text(" ".join(cur_words), max_line_length=max_line_length),
        })
        cur_words = []
        cur_chars = 0

    for w in valid_words:
        token = w["word"]
        w_start = w["start_time"]
        w_end = w["end_time"]

        if cur_words:
            projected_chars = cur_chars + 1 + len(token)
            projected_duration = max(w_end, cur_end) - cur_start
            silence_gap = w_start - cur_end
            if (
                len(cur_words) >= max_words_per_cue
                or projected_chars > max_chars_per_cue
                or (projected_duration > max_cue_duration and len(cur_words) >= 2)
                or silence_gap >= 0.45
            ):
                flush_current()

        if not cur_words:
            cur_start = w_start
            cur_end = w_end
            cur_words = [token]
            cur_chars = len(token)
        else:
            cur_words.append(token)
            cur_end = max(cur_end, w_end)
            cur_chars += 1 + len(token)

        cue_dur = cur_end - cur_start
        if _SENTENCE_END_RE.search(token):
            flush_current()
        elif _CLAUSE_END_RE.search(token) and (
            len(cur_words) >= 6 or cur_chars >= 38 or cue_dur >= 2.8
        ):
            flush_current()

    flush_current()

    # Prevent any micro-overlap caused by minimum 80ms cue floor
    finalized: list[dict] = []
    for idx, cue in enumerate(raw_cues):
        start_t = cue["start_time"]
        end_t = cue["end_time"]
        if idx + 1 < len(raw_cues):
            next_start = raw_cues[idx + 1]["start_time"]
            if end_t > next_start and next_start > start_t:
                end_t = next_start
        if end_t <= start_t:
            end_t = start_t + 0.05
        finalized.append({
            "index": idx + 1,
            "start_time": start_t,
            "end_time": end_t,
            "text": cue["text"],
        })

    return finalized


def generate_srt_from_word_timings(
    word_timings: Sequence[dict] | None,
    fallback_text: str = "",
    fallback_duration: float = 0.0,
) -> str:
    """Generates a complete SubRip (.srt) string from word timings (or fallback text/duration)."""
    timings = list(word_timings or [])
    if not timings and fallback_text and fallback_text.strip():
        timings = synthesize_fallback_word_timings(fallback_text, fallback_duration)

    cues = group_word_timings_into_cues(timings)
    if not cues:
        return ""

    blocks: list[str] = []
    for cue in cues:
        start_str = format_srt_timestamp(cue["start_time"])
        end_str = format_srt_timestamp(cue["end_time"])
        blocks.append(f"{cue['index']}\n{start_str} --> {end_str}\n{cue['text']}")

    return "\n\n".join(blocks) + "\n"


def derive_srt_sidecar_path(audio_or_srt_path: str | os.PathLike) -> str:
    """Returns the companion `.srt` path for an exported `.mp3`, `.wav`, or `.srt` path."""
    path_str = os.fspath(audio_or_srt_path)
    if path_str.lower().endswith(".srt"):
        return path_str
    stem, _ext = os.path.splitext(path_str)
    return f"{stem}.srt"


def get_wav_duration_seconds(wav_path: str | os.PathLike | None) -> float:
    """Reads exact PCM duration in seconds from a WAV file, returning 0.0 on failure."""
    if not wav_path:
        return 0.0
    p = Path(wav_path)
    if not p.is_file():
        return 0.0
    try:
        with wave.open(str(p), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            if rate > 0 and frames >= 0:
                return float(frames) / float(rate)
    except Exception:
        pass
    return 0.0


def write_srt_file(
    dest_srt_path: str | os.PathLike,
    word_timings: Sequence[dict] | None,
    fallback_text: str = "",
    fallback_duration: float = 0.0,
) -> str | None:
    """Writes UTF-8 SubRip (.srt) subtitles to `dest_srt_path`. Returns path string if written."""
    srt_content = generate_srt_from_word_timings(
        word_timings,
        fallback_text=fallback_text,
        fallback_duration=fallback_duration,
    )
    if not srt_content:
        return None

    out_path = Path(dest_srt_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(srt_content, encoding="utf-8")
    return str(out_path)
