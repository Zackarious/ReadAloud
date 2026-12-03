import os
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
from gi.repository import Adw, Gio, GLib

_res_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "readaloud.gresource"))
if os.path.exists(_res_path):
    try:
        Gio.Resource.load(_res_path)._register()
    except Exception:
        pass

import numpy as np

from src.audio_backend import SoundDeviceAudioPlayer, StreamingPCMBuffer
from src.reader import Reader
from src.window import ReadAloudWindow


class _DummyChunk:
    def __init__(self, num_samples: int, fill_val: int = 100):
        arr = np.full(num_samples, fill_val, dtype=np.int16)
        self.audio_int16_bytes = arr.tobytes()


class TestStreamingAndParallelSynthesis(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Adw.init()

    def test_streaming_pcm_buffer_progressive_reads_and_underrun(self):
        buf = StreamingPCMBuffer(sample_rate=1000, channels=1)
        self.assertEqual(buf.available_duration(), 0.0)

        # Underrun before EOF returns 0 frames and final_eof=False
        chunk, produced, eof = buf.read_resampled_float32_nonblocking(0, 200, 1000)
        self.assertIsNone(chunk)
        self.assertEqual(produced, 0)
        self.assertFalse(eof)

        # Append 500 samples (0.5s)
        pcm = (np.arange(500, dtype=np.int16)).tobytes()
        buf.append_int16_bytes(pcm)
        self.assertAlmostEqual(buf.available_duration(), 0.5, places=3)

        chunk, produced, eof = buf.read_resampled_float32_nonblocking(0, 300, 1000)
        self.assertEqual(produced, 300)
        self.assertFalse(eof)
        self.assertEqual(chunk.shape, (300, 1))

        # Resampled read (1000 Hz -> 2000 Hz doubles output frame count to 1000)
        chunk_2x, prod_2x, eof_2x = buf.read_resampled_float32_nonblocking(0, 400, 2000)
        self.assertEqual(prod_2x, 400)
        self.assertFalse(eof_2x)
        self.assertEqual(chunk_2x.shape, (400, 1))

        buf.mark_eof()
        _, prod_end, eof_end = buf.read_resampled_float32_nonblocking(500, 100, 1000)
        self.assertEqual(prod_end, 0)
        self.assertTrue(eof_end)

    def test_streaming_blocking_read_wakes_on_append_and_eof(self):
        buf = StreamingPCMBuffer(sample_rate=1000, channels=1)
        results = []

        def consumer():
            offset = 0
            while True:
                raw, frames, is_eof = buf.read_frames_blocking(offset, 250)
                if frames > 0:
                    results.append(frames)
                    offset += frames
                elif is_eof:
                    break

        t = threading.Thread(target=consumer)
        t.start()
        time.sleep(0.03)
        buf.append_int16_bytes(b"\x01\x00" * 400)
        time.sleep(0.03)
        buf.append_int16_bytes(b"\x02\x00" * 200)
        buf.mark_eof()
        t.join(timeout=2.0)

        self.assertEqual(sum(results), 600)

    def test_sounddevice_seek_clamps_to_available_stream_duration(self):
        player = SoundDeviceAudioPlayer()
        buf = StreamingPCMBuffer(sample_rate=1000, channels=1)
        buf.append_int16_bytes(b"\x00\x00" * 10000)  # 10.0s buffered so far
        player._stream_buffer = buf
        player._sample_rate = 1000
        player._current_frame = 2000  # At 2.0s

        # Seeking +15s while only 10.0s is buffered clamps safely to 9.8s (9800 frames)
        self.assertTrue(player.seek(15.0))
        self.assertEqual(player._current_frame, 9800)
        self.assertAlmostEqual(player.get_position(), 9.8, places=2)

        # Seeking -5s rewinds to 4.8s
        self.assertTrue(player.seek(-5.0))
        self.assertAlmostEqual(player.get_position(), 4.8, places=2)

    def test_parallel_and_sequential_synthesis_produce_exact_ordered_wav_and_timings(self):
        """Verify multi-worker parallel sentence pipeline preserves strict sentence order & word timings."""
        text = "First sentence here. Second sentence follows. Third sentence now. Fourth sentence ends."

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            espeak_dir = tmp_path / "espeak-ng-data"
            espeak_dir.mkdir()
            (espeak_dir / "phontab").write_bytes(b"phontab")
            model_file = tmp_path / "test_voice.onnx"
            config_file = tmp_path / "test_voice.onnx.json"
            model_file.write_bytes(b"onnx")
            config_file.write_text('{"num_speakers": 1}', encoding="utf-8")

            def make_fake_voice():
                v = MagicMock()
                v.config = MagicMock()
                v.config.sample_rate = 19000

                def fake_synth(sent_str, syn_config=None):
                    # Distinct sample value & length per sentence to verify exact ordering!
                    if "First" in sent_str:
                        time.sleep(0.01)
                        return [_DummyChunk(1900, fill_val=11)]
                    if "Second" in sent_str:
                        time.sleep(0.03)  # Slower than Third to prove out-of-order completion is reordered!
                        return [_DummyChunk(3800, fill_val=22)]
                    if "Third" in sent_str:
                        time.sleep(0.005)
                        return [_DummyChunk(1900, fill_val=33)]
                    return [_DummyChunk(1900, fill_val=44)]

                v.synthesize.side_effect = fake_synth
                return v

            outputs = []
            for num_workers in (1, 3):
                reader = Reader.__new__(Reader)
                reader.window = None
                reader.original_text = text
                reader.start_char_offset = 0
                reader.selected_voice = "test_voice"
                reader.play_audio = False
                reader.on_complete = None
                reader.hide_dialog_on_complete = True
                reader.accel_mode = "auto"
                reader._dialog_ready = threading.Event()
                reader._dialog_ready.set()
                reader._cancelled = False
                reader._stopped = False
                reader._is_paused = False
                reader.voicemanager = MagicMock()
                reader.voicemanager.get_installed_voices.return_value = [{"id": "test_voice", "name": "test_voice"}]
                reader.get_voice_path = lambda _lc, _vid: (str(model_file), str(config_file))

                fake_voice = make_fake_voice()
                with patch("src.paths.get_espeak_data_dir", return_value=espeak_dir), \
                     patch("src.reader.SynthesisConfig", MagicMock()), \
                     patch("src.reader._VOICE_SESSION_CACHE.get_or_create_voice", return_value=(fake_voice, "CPUExecutionProvider", num_workers, True)):
                    reader._synthesize_audio(text, "en", "test_voice", 1.0, 1.0)

                self.assertIsNotNone(reader.temp_path)
                self.assertTrue(os.path.exists(reader.temp_path))
                with wave.open(reader.temp_path, "rb") as wf:
                    pcm = wf.readframes(wf.getnframes())
                os.unlink(reader.temp_path)
                outputs.append((pcm, reader.word_timings))

            # Verify 1-worker and 3-worker outputs are byte-for-byte identical!
            self.assertEqual(outputs[0][0], outputs[1][0])
            self.assertEqual(outputs[0][1], outputs[1][1])

            # Verify exact sample ordering (11, then 22, then 33, then 44)
            samples = np.frombuffer(outputs[1][0], dtype=np.int16)
            self.assertEqual(len(samples), 1900 + 3800 + 1900 + 1900)
            self.assertTrue(np.all(samples[:1900] == 11))
            self.assertTrue(np.all(samples[1900:5700] == 22))
            self.assertTrue(np.all(samples[5700:7600] == 33))
            self.assertTrue(np.all(samples[7600:] == 44))

    def test_window_hardware_acceleration_action_registered_and_updates_state(self):
        win = ReadAloudWindow()
        try:
            act = win.lookup_action("hardware-acceleration")
            self.assertIsNotNone(act)
            act.change_state(GLib.Variant.new_string("cpu"))
            self.assertEqual(win.hardware_acceleration, "cpu")
            self.assertEqual(act.get_state().get_string(), "cpu")
        finally:
            win.destroy()


if __name__ == "__main__":
    unittest.main()
