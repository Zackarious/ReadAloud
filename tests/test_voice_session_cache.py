import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import src.reader as reader_mod
from src.reader import VoiceSessionCache


class _FakeConfig:
    def __init__(self, sample_rate: int):
        self.sample_rate = sample_rate

    @classmethod
    def from_dict(cls, d: dict):
        return cls(sample_rate=int(d.get("audio", {}).get("sample_rate", 22050)))


class _FakePiperVoice:
    def __init__(self, config, session, espeak_data_dir=None, download_dir=None):
        self.config = config
        self.session = session
        self.espeak_data_dir = espeak_data_dir


class TestVoiceSessionCache(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.temp_dir.name)
        self.models = []
        for idx in range(3):
            m = self.base / f"voice_{idx}.onnx"
            c = self.base / f"voice_{idx}.onnx.json"
            m.write_bytes(b"fake-onnx-bytes")
            c.write_text(json.dumps({"num_speakers": 1, "audio": {"sample_rate": 22050}}), encoding="utf-8")
            self.models.append((str(m), str(c)))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_cache_hit_miss_and_lru_eviction(self):
        cache = VoiceSessionCache(max_entries=2)
        created_sessions = []

        def fake_create_session(model_path, num_speakers=1, mode="auto", model_path_hint=None):
            sess = MagicMock(name=f"sess_{Path(model_path).stem}")
            created_sessions.append(model_path)
            return sess, "CPUExecutionProvider", 2

        with patch.object(reader_mod, "PiperConfig", _FakeConfig), \
             patch.object(reader_mod, "PiperVoice", _FakePiperVoice), \
             patch.object(reader_mod, "SynthesisConfig", MagicMock()), \
             patch.object(reader_mod, "create_accelerated_session", side_effect=fake_create_session):

            v0_a, ep, workers, hit0_a = cache.get_or_create_voice(*self.models[0], self.base)
            self.assertFalse(hit0_a)
            self.assertEqual(ep, "CPUExecutionProvider")
            self.assertEqual(workers, 2)
            self.assertEqual(len(created_sessions), 1)

            # Second request for voice_0 hits cache without creating a new ONNX session
            v0_b, _, _, hit0_b = cache.get_or_create_voice(*self.models[0], self.base)
            self.assertTrue(hit0_b)
            self.assertIs(v0_a.session, v0_b.session)
            self.assertIsNot(v0_a.config, v0_b.config)
            self.assertEqual(len(created_sessions), 1)

            # Mutating sample_rate on v0_a does NOT corrupt v0_b or subsequent cached instances
            v0_a.config.sample_rate = 15000
            v0_c, _, _, hit0_c = cache.get_or_create_voice(*self.models[0], self.base)
            self.assertTrue(hit0_c)
            self.assertEqual(v0_c.config.sample_rate, 22050)

            # Load voice_1 and voice_2 -> voice_0 should be evicted (max_entries=2)
            cache.get_or_create_voice(*self.models[1], self.base)
            cache.get_or_create_voice(*self.models[2], self.base)
            self.assertEqual(cache.size(), 2)

            _, _, _, hit_after_evict = cache.get_or_create_voice(*self.models[0], self.base)
            self.assertFalse(hit_after_evict)

    def test_thread_safe_concurrent_access(self):
        cache = VoiceSessionCache(max_entries=2)
        errors = []

        def fake_create_session(model_path, num_speakers=1, mode="auto", model_path_hint=None):
            return MagicMock(), "CPUExecutionProvider", 2

        with patch.object(reader_mod, "PiperConfig", _FakeConfig), \
             patch.object(reader_mod, "PiperVoice", _FakePiperVoice), \
             patch.object(reader_mod, "SynthesisConfig", MagicMock()), \
             patch.object(reader_mod, "create_accelerated_session", side_effect=fake_create_session):

            def worker(i):
                try:
                    for _ in range(10):
                        m, c = self.models[i % 2]
                        v, _, _, _ = cache.get_or_create_voice(m, c, self.base)
                        v.config.sample_rate = 19000 + i * 100
                except Exception as e:
                    errors.append(e)

            threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
