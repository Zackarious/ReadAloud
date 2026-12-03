import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

from src.acceleration import (
    ACCEL_AUTO,
    ACCEL_CPU,
    ACCEL_GPU,
    HIGH_MODEL_BYTES_THRESHOLD,
    compute_optimal_cpu_topology,
    create_accelerated_session,
    format_provider_label,
    has_gpu_execution_provider,
    normalize_accel_mode,
    resolve_provider_chain,
)


class _DummyOrtModule:
    class GraphOptimizationLevel:
        ORT_ENABLE_ALL = 99

    class ExecutionMode:
        ORT_SEQUENTIAL = 0

    class SessionOptions:
        def __init__(self):
            self.graph_optimization_level = 0
            self.execution_mode = 0
            self.intra_op_num_threads = 0
            self.inter_op_num_threads = 0

    def __init__(self, available_providers, fail_gpu_init=False, fail_gpu_warmup=False):
        self._available = list(available_providers)
        self._fail_gpu_init = fail_gpu_init
        self._fail_gpu_warmup = fail_gpu_warmup
        self.created_calls = []

    def get_available_providers(self):
        return list(self._available)

    def InferenceSession(self, model_path, sess_options=None, providers=None):
        self.created_calls.append((model_path, sess_options, providers))
        prov_names = [p[0] if isinstance(p, tuple) else p for p in (providers or ["CPUExecutionProvider"])]
        wants_gpu = any(p != "CPUExecutionProvider" for p in prov_names)
        if wants_gpu and self._fail_gpu_init:
            raise RuntimeError("Simulated missing cuDNN / DirectML DLL")

        active = prov_names[0]
        sess = MagicMock()
        sess.get_providers.return_value = [active, "CPUExecutionProvider"] if active != "CPUExecutionProvider" else ["CPUExecutionProvider"]
        inp = MagicMock()
        inp.name = "input"
        sess.get_inputs.return_value = [inp]

        if wants_gpu and self._fail_gpu_warmup:
            sess.run.side_effect = RuntimeError("Simulated CUDA kernel launch error")
        else:
            sess.run.return_value = [np.zeros((1, 1, 256), dtype=np.float32)]
        return sess


class TestAcceleration(unittest.TestCase):
    def test_normalize_accel_mode(self):
        self.assertEqual(normalize_accel_mode(None), ACCEL_AUTO)
        self.assertEqual(normalize_accel_mode("  GPU "), ACCEL_GPU)
        self.assertEqual(normalize_accel_mode("CPU"), ACCEL_CPU)
        self.assertEqual(normalize_accel_mode("invalid_value"), ACCEL_AUTO)

    def test_resolve_provider_chain_priority(self):
        ort = _DummyOrtModule(["DmlExecutionProvider", "CUDAExecutionProvider", "CPUExecutionProvider"])
        chain = resolve_provider_chain(ACCEL_AUTO, ort_module=ort)
        self.assertEqual(chain[0][0], "CUDAExecutionProvider")
        self.assertIn("DmlExecutionProvider", chain)
        self.assertEqual(chain[-1], "CPUExecutionProvider")

        cpu_chain = resolve_provider_chain(ACCEL_CPU, ort_module=ort)
        self.assertEqual(cpu_chain, ["CPUExecutionProvider"])

    def test_has_gpu_execution_provider(self):
        cpu_only = _DummyOrtModule(["AzureExecutionProvider", "CPUExecutionProvider"])
        self.assertFalse(has_gpu_execution_provider(ort_module=cpu_only))

        with_dml = _DummyOrtModule(["DmlExecutionProvider", "CPUExecutionProvider"])
        self.assertTrue(has_gpu_execution_provider(ort_module=with_dml))

    def test_compute_optimal_cpu_topology_adapts_to_model_size(self):
        with patch("src.acceleration.get_physical_core_count", return_value=6):
            w_med, t_med = compute_optimal_cpu_topology("en_GB-alan-medium.onnx")
            self.assertEqual(w_med, 3)
            self.assertEqual(t_med, 2)

            w_high, t_high = compute_optimal_cpu_topology("en_GB-cori-high.onnx")
            self.assertEqual(w_high, 1)
            self.assertEqual(t_high, 6)

            with tempfile.NamedTemporaryFile(suffix=".onnx", delete=False) as tf:
                tf.seek(HIGH_MODEL_BYTES_THRESHOLD + 1024)
                tf.write(b"\x00")
                big_path = tf.name
            try:
                w_big, t_big = compute_optimal_cpu_topology(big_path)
                self.assertEqual(w_big, 1)
                self.assertEqual(t_big, 6)
            finally:
                os.unlink(big_path)

    def test_create_accelerated_session_uses_gpu_when_healthy(self):
        ort = _DummyOrtModule(["CUDAExecutionProvider", "CPUExecutionProvider"])
        session, active_ep, workers = create_accelerated_session(
            "dummy-medium.onnx",
            num_speakers=1,
            mode=ACCEL_AUTO,
            ort_module=ort,
        )
        self.assertEqual(active_ep, "CUDAExecutionProvider")
        self.assertEqual(workers, 1)
        session.run.assert_called_once()  # Warmup executed

    def test_create_accelerated_session_falls_back_to_cpu_on_init_or_warmup_failure(self):
        for fail_init, fail_warmup in ((True, False), (False, True)):
            ort = _DummyOrtModule(
                ["CUDAExecutionProvider", "CPUExecutionProvider"],
                fail_gpu_init=fail_init,
                fail_gpu_warmup=fail_warmup,
            )
            with patch("src.acceleration.get_physical_core_count", return_value=6):
                _session, active_ep, workers = create_accelerated_session(
                    "dummy-medium.onnx",
                    num_speakers=2,
                    mode=ACCEL_GPU,
                    ort_module=ort,
                )
            self.assertEqual(active_ep, "CPUExecutionProvider")
            self.assertEqual(workers, 3)
            self.assertEqual(len(ort.created_calls), 2)

    def test_format_provider_label(self):
        self.assertIn("CUDA", format_provider_label("CUDAExecutionProvider"))
        self.assertIn("DirectML", format_provider_label("DmlExecutionProvider"))
        self.assertIn("CPU", format_provider_label("CPUExecutionProvider"))


if __name__ == "__main__":
    unittest.main()
