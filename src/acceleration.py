# acceleration.py
#
# Copyright 2026 zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Hardware acceleration detection, ONNX Runtime session builder, and CPU/GPU topology tuning."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Callable

import numpy as np

ACCEL_AUTO = "auto"
ACCEL_GPU = "gpu"
ACCEL_CPU = "cpu"
VALID_ACCEL_MODES = (ACCEL_AUTO, ACCEL_GPU, ACCEL_CPU)

GPU_PROVIDER_PRIORITY = (
    "CUDAExecutionProvider",
    "DmlExecutionProvider",
    "ROCMExecutionProvider",
    "CoreMLExecutionProvider",
    "OpenVINOExecutionProvider",
)

# Models larger than ~85 MB (e.g. 28-32M parameter 'high' VITS models) saturate memory bandwidth
# with a single full-core session; smaller 'low'/'medium' models benefit from multi-worker parallelism.
HIGH_MODEL_BYTES_THRESHOLD = 85 * 1024 * 1024

_nvidia_hw_cache: bool | None = None


def normalize_accel_mode(mode: str | None) -> str:
    """Normalizes user acceleration preference to 'auto', 'gpu', or 'cpu'."""
    if not mode:
        return ACCEL_AUTO
    cleaned = str(mode).strip().lower()
    return cleaned if cleaned in VALID_ACCEL_MODES else ACCEL_AUTO


def get_physical_core_count() -> int:
    """Estimates physical CPU core count without external psutil dependency."""
    logical = os.cpu_count() or 2
    if sys.platform.startswith("linux"):
        try:
            core_ids = set()
            phys_id = "0"
            with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("physical id"):
                        phys_id = line.split(":", 1)[1].strip()
                    elif line.startswith("core id"):
                        core_ids.add((phys_id, line.split(":", 1)[1].strip()))
            if core_ids:
                return max(1, len(core_ids))
        except Exception:
            pass
    # Fallback: assume 2 threads/core on >=4 logical CPUs
    if logical >= 4:
        return max(2, logical // 2)
    return max(1, logical)


def compute_optimal_cpu_topology(model_path: str | Path | None = None) -> tuple[int, int]:
    """Returns (num_workers, intra_op_num_threads) tuned for CPU cache & model size."""
    phys = get_physical_core_count()
    is_heavy_model = False
    if model_path:
        p = Path(model_path)
        if "-high" in p.stem.lower():
            is_heavy_model = True
        else:
            try:
                if p.is_file() and p.stat().st_size >= HIGH_MODEL_BYTES_THRESHOLD:
                    is_heavy_model = True
            except Exception:
                pass

    if is_heavy_model or phys < 4:
        return 1, phys

    workers = min(4, max(2, phys // 2))
    intra_threads = max(1, phys // workers)
    return workers, intra_threads


def get_available_execution_providers(ort_module: Any = None) -> list[str]:
    """Safely queries available ONNX Runtime execution providers."""
    if ort_module is None:
        try:
            import onnxruntime as ort_module
        except Exception:
            return ["CPUExecutionProvider"]

    getter = getattr(ort_module, "get_available_providers", None)
    if callable(getter):
        try:
            providers = list(getter())
            if providers:
                return providers
        except Exception:
            pass
    return ["CPUExecutionProvider"]


def has_gpu_execution_provider(ort_module: Any = None) -> bool:
    """Returns True if any hardware-accelerated GPU execution provider is available in ONNX Runtime."""
    avail = set(get_available_execution_providers(ort_module))
    return any(ep in avail for ep in GPU_PROVIDER_PRIORITY)


def detect_nvidia_gpu_hardware() -> bool:
    """Detects whether an NVIDIA GPU is present on the host system."""
    global _nvidia_hw_cache
    if _nvidia_hw_cache is not None:
        return _nvidia_hw_cache

    if sys.platform.startswith("linux") and Path("/dev/nvidia0").exists():
        _nvidia_hw_cache = True
        return True

    nvidia_smi = shutil.which("nvidia-smi")
    if nvidia_smi:
        try:
            res = subprocess.run(
                [nvidia_smi, "-L"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                timeout=2.0,
                check=False,
            )
            if res.returncode == 0 and b"GPU " in res.stdout:
                _nvidia_hw_cache = True
                return True
        except Exception:
            pass

    _nvidia_hw_cache = False
    return False


def resolve_provider_chain(mode: str = ACCEL_AUTO, ort_module: Any = None) -> list[Any]:
    """Builds the ordered ONNX Runtime provider list for the requested mode."""
    norm_mode = normalize_accel_mode(mode)
    if norm_mode == ACCEL_CPU:
        return ["CPUExecutionProvider"]

    avail = set(get_available_execution_providers(ort_module))
    chain: list[Any] = []
    for ep in GPU_PROVIDER_PRIORITY:
        if ep in avail:
            if ep == "CUDAExecutionProvider":
                chain.append(("CUDAExecutionProvider", {"cudnn_conv_algo_search": "HEURISTIC"}))
            else:
                chain.append(ep)

    if "CPUExecutionProvider" not in chain:
        chain.append("CPUExecutionProvider")
    return chain


def _warmup_session(session: Any, num_speakers: int = 1) -> None:
    """Runs a tiny 3-token inference pass to verify GPU kernels & pre-compile shaders."""
    dummy_ids = np.array([[1, 2, 0]], dtype=np.int64)
    dummy_lengths = np.array([3], dtype=np.int64)
    dummy_scales = np.array([0.667, 1.0, 0.8], dtype=np.float32)
    args: dict[str, Any] = {
        "input": dummy_ids,
        "input_lengths": dummy_lengths,
        "scales": dummy_scales,
    }
    input_names = {inp.name for inp in getattr(session, "get_inputs", lambda: [])()}
    if num_speakers > 1 or "sid" in input_names:
        args["sid"] = np.array([0], dtype=np.int64)
    session.run(None, args)


def _build_session_options(ort_module: Any, intra_threads: int) -> Any:
    opts = ort_module.SessionOptions()
    graph_opt = getattr(ort_module, "GraphOptimizationLevel", None)
    if graph_opt is not None and hasattr(graph_opt, "ORT_ENABLE_ALL"):
        try:
            opts.graph_optimization_level = graph_opt.ORT_ENABLE_ALL
        except Exception:
            pass

    exec_mode = getattr(ort_module, "ExecutionMode", None)
    if exec_mode is not None and hasattr(exec_mode, "ORT_SEQUENTIAL"):
        try:
            opts.execution_mode = exec_mode.ORT_SEQUENTIAL
        except Exception:
            pass

    if intra_threads > 0:
        try:
            opts.intra_op_num_threads = int(intra_threads)
        except Exception:
            pass
        try:
            opts.inter_op_num_threads = 1
        except Exception:
            pass
    return opts


def create_accelerated_session(
    model_or_path: str | Path | bytes,
    num_speakers: int = 1,
    mode: str = ACCEL_AUTO,
    model_path_hint: str | Path | None = None,
    ort_module: Any = None,
) -> tuple[Any, str, int]:
    """Creates an ONNX InferenceSession with automatic GPU warmup and safe CPU fallback.

    Returns:
        (session, active_provider_name, recommended_cpu_workers)
    """
    if ort_module is None:
        import onnxruntime as ort_module

    norm_mode = normalize_accel_mode(mode)
    hint = model_path_hint if model_path_hint is not None else (
        model_or_path if isinstance(model_or_path, (str, Path)) else None
    )
    cpu_workers, cpu_intra_threads = compute_optimal_cpu_topology(hint)

    provider_chain = resolve_provider_chain(norm_mode, ort_module=ort_module)
    wants_gpu = norm_mode in (ACCEL_AUTO, ACCEL_GPU) and len(provider_chain) > 1

    if wants_gpu:
        try:
            gpu_opts = _build_session_options(ort_module, intra_threads=max(1, min(2, cpu_intra_threads)))
            session = ort_module.InferenceSession(
                str(model_or_path) if isinstance(model_or_path, Path) else model_or_path,
                sess_options=gpu_opts,
                providers=provider_chain,
            )
            active_providers = getattr(session, "get_providers", lambda: ["CPUExecutionProvider"])()
            primary = active_providers[0] if active_providers else "CPUExecutionProvider"
            if primary != "CPUExecutionProvider":
                _warmup_session(session, num_speakers=num_speakers)
                print(f"[Acceleration] Active GPU execution provider: {primary}")
                return session, primary, 1
        except Exception as gpu_err:
            print(f"[Acceleration] GPU provider unavailable or failed warmup ({gpu_err}); falling back to CPU.")

    # CPU session with tuned thread topology
    cpu_opts = _build_session_options(ort_module, intra_threads=cpu_intra_threads)
    try:
        session = ort_module.InferenceSession(
            str(model_or_path) if isinstance(model_or_path, Path) else model_or_path,
            sess_options=cpu_opts,
            providers=["CPUExecutionProvider"],
        )
    except TypeError:
        # Minimal shim compatibility if providers kwarg is positional/optional
        session = ort_module.InferenceSession(
            str(model_or_path) if isinstance(model_or_path, Path) else model_or_path,
            sess_options=cpu_opts,
        )
    return session, "CPUExecutionProvider", cpu_workers


def format_provider_label(provider_name: str) -> str:
    """Returns a user-friendly label for an ONNX Runtime execution provider."""
    mapping = {
        "CUDAExecutionProvider": "NVIDIA CUDA (GPU)",
        "DmlExecutionProvider": "DirectML (DirectX 12 GPU)",
        "ROCMExecutionProvider": "AMD ROCm (GPU)",
        "CoreMLExecutionProvider": "Apple CoreML",
        "OpenVINOExecutionProvider": "Intel OpenVINO",
        "CPUExecutionProvider": "Multi-Core CPU",
    }
    return mapping.get(provider_name, provider_name)


def can_install_linux_cuda_runtime(ort_module: Any = None) -> bool:
    """Returns True on Linux when an NVIDIA GPU is present but CUDAExecutionProvider is missing."""
    if not sys.platform.startswith("linux"):
        return False
    if os.environ.get("FLATPAK_ID"):
        return False
    if has_gpu_execution_provider(ort_module=ort_module):
        return False
    return detect_nvidia_gpu_hardware()


def install_linux_cuda_runtime_async(on_complete: Callable[[bool, str], None] | None = None) -> threading.Thread:
    """Installs onnxruntime-gpu into user site-packages in a background daemon thread."""
    def _worker():
        cmd = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--user",
            "--upgrade",
            "--break-system-packages",
            "onnxruntime-gpu",
        ]
        try:
            proc = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                if on_complete:
                    on_complete(True, "NVIDIA CUDA acceleration runtime installed successfully.")
            else:
                tail = (proc.stdout or "")[-400:].strip()
                if on_complete:
                    on_complete(False, f"pip exited with code {proc.returncode}: {tail}")
        except Exception as exc:
            if on_complete:
                on_complete(False, str(exc))

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
    return thread
