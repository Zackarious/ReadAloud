# audio_backend.py
#
# Copyright 2025-2026 Walter Bernard / zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
import time
import wave
import threading
from pathlib import Path
from typing import Any

# Try importing GStreamer
HAS_GST = False
try:
    import gi
    gi.require_version('Gst', '1.0')
    from gi.repository import Gst, GLib
    try:
        Gst.init([])
    except TypeError:
        Gst.init(None)
    HAS_GST = True
except Exception:
    HAS_GST = False

HAS_NUMPY = False
try:
    import numpy as np
    HAS_NUMPY = True
except Exception:
    HAS_NUMPY = False

# Try importing sounddevice for native fallback playback
HAS_SOUNDDEVICE = False
try:
    import sounddevice as sd
    HAS_SOUNDDEVICE = HAS_NUMPY
except Exception:
    HAS_SOUNDDEVICE = False

# Try importing lameenc for native WAV->MP3 encoding fallback
HAS_LAMEENC = False
try:
    import lameenc
    HAS_LAMEENC = True
except Exception:
    HAS_LAMEENC = False

# Try importing winsound for zero-dependency Windows fallback playback
HAS_WINSOUND = False
if sys.platform == "win32":
    try:
        import winsound
        HAS_WINSOUND = True
    except Exception:
        HAS_WINSOUND = False


def get_gst_audio_sink_candidates() -> list[str]:
    """Returns candidate GStreamer audio sink element names ordered by platform preference."""
    candidates = []
    if sys.platform == "win32":
        candidates = ["autoaudiosink", "wasapisink", "directsoundsink"]
    elif sys.platform == "darwin":
        candidates = ["autoaudiosink", "osxaudiosink"]
    else:
        candidates = ["autoaudiosink", "pulsesink", "pipewiresink", "alsasink"]

    universal = ["autoaudiosink", "wasapisink", "directsoundsink", "pulsesink", "pipewiresink", "alsasink", "osxaudiosink"]
    for c in universal:
        if c not in candidates:
            candidates.append(c)
    return candidates


def get_best_gst_audio_sink() -> str | None:
    """Finds the best available GStreamer audio sink element that is registered in Gst."""
    if not HAS_GST:
        return None
    for sink in get_gst_audio_sink_candidates():
        try:
            factory = Gst.ElementFactory.find(sink)
            if factory is not None:
                return sink
        except Exception:
            continue
    return None


class StreamingPCMBuffer:
    """Thread-safe growable 16-bit mono PCM buffer for progressive streaming playback & seeking."""

    def __init__(self, sample_rate: int, channels: int = 1):
        self.sample_rate = max(1, int(sample_rate))
        self.channels = max(1, int(channels))
        self.bytes_per_frame = 2 * self.channels
        self._buf = bytearray()
        self._eof = False
        self._aborted = False
        self._cond = threading.Condition()

    @property
    def is_eof(self) -> bool:
        with self._cond:
            return self._eof

    @property
    def is_aborted(self) -> bool:
        with self._cond:
            return self._aborted

    @property
    def total_frames(self) -> int:
        with self._cond:
            return len(self._buf) // self.bytes_per_frame

    def available_duration(self) -> float:
        with self._cond:
            frames = len(self._buf) // self.bytes_per_frame
            return frames / float(self.sample_rate)

    def append_int16_bytes(self, pcm_bytes: bytes | bytearray | memoryview) -> None:
        if not pcm_bytes:
            return
        with self._cond:
            if self._aborted:
                return
            usable = (len(pcm_bytes) // self.bytes_per_frame) * self.bytes_per_frame
            if usable > 0:
                self._buf.extend(pcm_bytes[:usable])
                self._cond.notify_all()

    def mark_eof(self) -> None:
        with self._cond:
            self._eof = True
            self._cond.notify_all()

    def mark_aborted(self) -> None:
        with self._cond:
            self._aborted = True
            self._eof = True
            self._cond.notify_all()

    def wake_waiters(self) -> None:
        with self._cond:
            self._cond.notify_all()

    def read_frames_blocking(
        self,
        frame_offset: int,
        max_frames: int,
        stop_check=None,
        wait_slice: float = 0.05,
    ) -> tuple[bytes, int, bool]:
        """Blocks until at least 1 frame is available at frame_offset, EOF is reached, or stop_check() is True.

        Returns (raw_bytes, frames_read, reached_eof).
        """
        frame_offset = max(0, int(frame_offset))
        max_frames = max(1, int(max_frames))
        start_byte = frame_offset * self.bytes_per_frame

        with self._cond:
            while True:
                if self._aborted or (stop_check and stop_check()):
                    return b"", 0, True

                avail_bytes = len(self._buf) - start_byte
                avail_frames = avail_bytes // self.bytes_per_frame
                if avail_frames > 0:
                    take_frames = min(max_frames, avail_frames)
                    end_byte = start_byte + take_frames * self.bytes_per_frame
                    return bytes(self._buf[start_byte:end_byte]), take_frames, False

                if self._eof:
                    return b"", 0, True

                self._cond.wait(timeout=wait_slice)

    def read_resampled_float32_nonblocking(
        self,
        out_frame_offset: int,
        out_frames: int,
        target_sample_rate: int,
    ) -> tuple[Any, int, bool]:
        """Non-blocking read for real-time PortAudio callback, with optional sample-rate interpolation.

        Returns (float32_2d_array_or_None, out_frames_produced, reached_final_eof).
        """
        if not HAS_NUMPY:
            return None, 0, True

        target_sr = max(1, int(target_sample_rate))
        ratio = self.sample_rate / float(target_sr)

        with self._cond:
            if self._aborted:
                return None, 0, True

            total_src_frames = len(self._buf) // self.bytes_per_frame
            total_out_frames = int(total_src_frames / ratio) if target_sr != self.sample_rate else total_src_frames

            remaining_out = total_out_frames - out_frame_offset
            if remaining_out <= 0:
                return None, 0, self._eof

            take_out = min(out_frames, remaining_out)
            if target_sr == self.sample_rate:
                b_start = out_frame_offset * self.bytes_per_frame
                b_end = (out_frame_offset + take_out) * self.bytes_per_frame
                arr = np.frombuffer(self._buf, dtype=np.int16, count=take_out * self.channels, offset=b_start)
                out = (arr.astype(np.float32) / 32768.0).reshape(-1, self.channels)
                return out, take_out, False

            # Linear interpolation across the small callback window
            src_start = int(out_frame_offset * ratio)
            src_end = min(total_src_frames, int((out_frame_offset + take_out) * ratio) + 2)
            src_count = max(1, src_end - src_start)
            b_start = src_start * self.bytes_per_frame
            raw = np.frombuffer(self._buf, dtype=np.int16, count=src_count * self.channels, offset=b_start)
            src_float = (raw.astype(np.float32) / 32768.0).reshape(-1, self.channels)

            positions = (np.arange(out_frame_offset, out_frame_offset + take_out, dtype=np.float64) * ratio) - src_start
            positions = np.clip(positions, 0.0, max(0.0, len(src_float) - 1.0))
            idx_low = positions.astype(np.int64)
            idx_high = np.minimum(idx_low + 1, len(src_float) - 1)
            frac = (positions - idx_low).astype(np.float32)[:, None]
            interp = src_float[idx_low] * (1.0 - frac) + src_float[idx_high] * frac
            return interp.astype(np.float32), take_out, False


class BaseAudioPlayer:
    """Abstract interface for audio playback with position tracking."""
    supports_streaming: bool = False

    def play(self, file_path: str, on_eos=None, on_error=None, start_paused=False) -> bool:
        raise NotImplementedError

    def play_stream(
        self,
        pcm_buffer: StreamingPCMBuffer,
        on_eos=None,
        on_error=None,
        start_paused=False,
    ) -> bool:
        return False

    def pause(self) -> bool:
        raise NotImplementedError

    def resume(self) -> bool:
        raise NotImplementedError

    def stop(self):
        raise NotImplementedError

    def get_position(self) -> float:
        """Returns current playback position in seconds, or -1.0 if not playing."""
        return -1.0

    def get_duration(self) -> float:
        """Returns total or currently available playback duration in seconds, or -1.0 if unknown."""
        return -1.0

    def seek(self, seconds_delta: float) -> bool:
        """Seeks playback relatively by seconds_delta seconds."""
        return False

    def seek_to(self, target_seconds: float) -> bool:
        """Seeks playback to an absolute timestamp in seconds."""
        return False

    def set_volume(self, volume: float) -> None:
        """Sets per-player audio volume in [0.0, 1.0]."""
        self._volume = max(0.0, min(1.0, float(volume)))

    def get_volume(self) -> float:
        """Returns current per-player audio volume in [0.0, 1.0]."""
        return float(getattr(self, "_volume", 1.0))


class GStreamerAudioPlayer(BaseAudioPlayer):
    """Audio player using GStreamer 1.0 (default on Linux and supported on Windows with GStreamer)."""
    supports_streaming: bool = True

    def __init__(self):
        self._pipeline = None
        self._bus = None
        self._watch_added = False
        self._is_paused = False
        self._stopped = False
        self._seeking = False
        self._stream_buffer: StreamingPCMBuffer | None = None
        self._stream_frame_offset = 0
        self._volume = 1.0
        self._volume_elem = None
        self._last_seek_target: float | None = None
        self._last_seek_monotonic: float = 0.0
        self._on_eos = None
        self._on_error = None

    def play(self, file_path: str, on_eos=None, on_error=None, start_paused=False) -> bool:
        self.stop()
        self._stopped = False
        self._is_paused = start_paused
        self._on_eos = on_eos
        self._on_error = on_error

        if not HAS_GST:
            if self._on_error:
                self._on_error("GStreamer is not available")
            return False

        clean_path = str(Path(file_path).resolve()).replace("\\", "/")
        available_sinks = [s for s in get_gst_audio_sink_candidates() if Gst.ElementFactory.find(s)]
        if not available_sinks:
            available_sinks = ["autoaudiosink"]

        last_error = None
        for sink in available_sinks:
            try:
                pipeline = None
                for with_vol in (True, False):
                    vol_stage = "volume name=vol ! " if with_vol else ""
                    pipeline_str = f'filesrc location="{clean_path}" ! decodebin ! audioconvert ! audioresample ! {vol_stage}{sink}'
                    try:
                        pipeline = Gst.parse_launch(pipeline_str)
                    except Exception:
                        pipeline = None
                    if pipeline:
                        break
                if not pipeline:
                    continue

                vol_elem = pipeline.get_by_name("vol")
                if vol_elem is not None:
                    try:
                        vol_elem.set_property("volume", float(self._volume))
                    except Exception:
                        pass

                bus = pipeline.get_bus()
                bus.add_signal_watch()
                self._watch_added = True
                bus.connect("message", self._on_bus_message)

                initial_state = Gst.State.PAUSED if start_paused else Gst.State.PLAYING
                ret = pipeline.set_state(initial_state)
                if ret == Gst.StateChangeReturn.FAILURE:
                    try:
                        if self._watch_added:
                            bus.remove_signal_watch()
                            self._watch_added = False
                    except Exception:
                        pass
                    pipeline.set_state(Gst.State.NULL)
                    continue

                self._pipeline = pipeline
                self._bus = bus
                self._volume_elem = vol_elem
                return True
            except Exception as e:
                last_error = e
                continue

        self.stop()
        if self._on_error:
            self._on_error(str(last_error or "Failed to create any GStreamer audio pipeline"))
        return False

    def play_stream(
        self,
        pcm_buffer: StreamingPCMBuffer,
        on_eos=None,
        on_error=None,
        start_paused=False,
    ) -> bool:
        self.stop()
        self._stopped = False
        self._seeking = False
        self._is_paused = start_paused
        self._stream_buffer = pcm_buffer
        self._stream_frame_offset = 0
        self._on_eos = on_eos
        self._on_error = on_error

        if not HAS_GST:
            if self._on_error:
                self._on_error("GStreamer is not available")
            return False

        rate = pcm_buffer.sample_rate
        channels = pcm_buffer.channels
        chunk_frames = max(1024, rate // 5)  # ~200ms per push-buffer

        available_sinks = [s for s in get_gst_audio_sink_candidates() if Gst.ElementFactory.find(s)]
        if not available_sinks:
            available_sinks = ["autoaudiosink"]

        def _on_need_data(src, _length):
            if self._stopped or self._seeking or self._stream_buffer is None:
                return
            raw, n_frames, is_eof = self._stream_buffer.read_frames_blocking(
                self._stream_frame_offset,
                chunk_frames,
                stop_check=lambda: self._stopped or self._seeking,
            )
            if self._stopped or self._seeking:
                return
            if n_frames > 0:
                buf = Gst.Buffer.new_wrapped(raw)
                buf.pts = int(self._stream_frame_offset * Gst.SECOND // rate)
                buf.duration = int(n_frames * Gst.SECOND // rate)
                self._stream_frame_offset += n_frames
                src.emit("push-buffer", buf)
            elif is_eof:
                src.emit("end-of-stream")

        def _on_seek_data(_src, offset_ns):
            if self._stream_buffer is None:
                return False
            max_frames = self._stream_buffer.total_frames
            target_frame = max(0, min(max_frames, int(offset_ns * rate // Gst.SECOND)))
            self._stream_frame_offset = target_frame
            self._seeking = False
            return True

        last_error = None
        for sink in available_sinks:
            try:
                pipeline = None
                for with_vol in (True, False):
                    vol_stage = "volume name=vol ! " if with_vol else ""
                    pipeline_str = (
                        f"appsrc name=src format=time stream-type=seekable max-bytes={rate * channels * 2} "
                        f"! audioconvert ! audioresample ! {vol_stage}{sink}"
                    )
                    try:
                        pipeline = Gst.parse_launch(pipeline_str)
                    except Exception:
                        pipeline = None
                    if pipeline:
                        break
                if not pipeline:
                    continue

                vol_elem = pipeline.get_by_name("vol")
                if vol_elem is not None:
                    try:
                        vol_elem.set_property("volume", float(self._volume))
                    except Exception:
                        pass

                src = pipeline.get_by_name("src")
                caps = Gst.Caps.from_string(
                    f"audio/x-raw,format=S16LE,channels={channels},rate={rate},layout=interleaved"
                )
                src.set_property("caps", caps)
                src.connect("need-data", _on_need_data)
                src.connect("seek-data", _on_seek_data)

                bus = pipeline.get_bus()
                bus.add_signal_watch()
                self._watch_added = True
                bus.connect("message", self._on_bus_message)

                initial_state = Gst.State.PAUSED if start_paused else Gst.State.PLAYING
                ret = pipeline.set_state(initial_state)
                if ret == Gst.StateChangeReturn.FAILURE:
                    try:
                        if self._watch_added:
                            bus.remove_signal_watch()
                            self._watch_added = False
                    except Exception:
                        pass
                    pipeline.set_state(Gst.State.NULL)
                    continue

                self._pipeline = pipeline
                self._bus = bus
                self._volume_elem = vol_elem
                return True
            except Exception as e:
                last_error = e
                continue

        self.stop()
        if self._on_error:
            self._on_error(str(last_error or "Failed to create streaming GStreamer pipeline"))
        return False

    def _on_bus_message(self, bus, message):
        if message.type == Gst.MessageType.EOS:
            self.stop()
            if self._on_eos:
                self._on_eos()
        elif message.type == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            self.stop()
            if self._on_error:
                self._on_error(f"{err}: {debug}")

    def pause(self) -> bool:
        self._is_paused = True
        if self._pipeline:
            ret = self._pipeline.set_state(Gst.State.PAUSED)
            return ret != Gst.StateChangeReturn.FAILURE
        return True

    def resume(self) -> bool:
        self._is_paused = False
        if self._pipeline:
            ret = self._pipeline.set_state(Gst.State.PLAYING)
            return ret != Gst.StateChangeReturn.FAILURE
        return False

    def stop(self):
        self._stopped = True
        self._seeking = False
        self._is_paused = False
        if self._stream_buffer is not None:
            self._stream_buffer.wake_waiters()
        if self._pipeline:
            try:
                if self._watch_added and self._bus:
                    self._bus.remove_signal_watch()
                    self._watch_added = False
            except Exception:
                pass
            self._pipeline.set_state(Gst.State.NULL)
            self._pipeline = None
            self._bus = None
        self._volume_elem = None
        self._stream_buffer = None
        self._last_seek_target = None
        self._last_seek_monotonic = 0.0

    def set_volume(self, volume: float) -> None:
        self._volume = max(0.0, min(1.0, float(volume)))
        if self._volume_elem is not None:
            try:
                self._volume_elem.set_property("volume", self._volume)
            except Exception:
                pass

    def get_duration(self) -> float:
        if self._stream_buffer is not None:
            avail = self._stream_buffer.available_duration()
            if avail > 0:
                return avail
        if self._pipeline:
            success, dur_ns = self._pipeline.query_duration(Gst.Format.TIME)
            if success and dur_ns > 0:
                return dur_ns / Gst.SECOND
        return -1.0

    def get_position(self) -> float:
        if self._pipeline:
            success, pos_ns = self._pipeline.query_position(Gst.Format.TIME)
            if success and pos_ns >= 0:
                pos_s = pos_ns / Gst.SECOND
                self._last_seek_target = pos_s
                return pos_s
            # During async FLUSH seek pre-roll (~20-80ms), return the sought timestamp instead of -1.0
            if (
                self._last_seek_target is not None
                and (time.monotonic() - self._last_seek_monotonic) < 0.45
            ):
                return float(self._last_seek_target)
        return -1.0

    def seek_to(self, target_seconds: float) -> bool:
        if not self._pipeline:
            return False
        try:
            max_ns = None
            success_dur, dur_ns = self._pipeline.query_duration(Gst.Format.TIME)
            if success_dur and dur_ns > 0:
                max_ns = dur_ns
            if max_ns is None and self._stream_buffer is not None:
                avail_s = self._stream_buffer.available_duration()
                if avail_s > 0:
                    max_ns = int(avail_s * Gst.SECOND)

            target_ns = max(0, int(float(target_seconds) * Gst.SECOND))
            if max_ns is not None:
                target_ns = min(target_ns, max(0, max_ns - int(0.05 * Gst.SECOND)))

            if self._stream_buffer is not None:
                self._seeking = True
                self._stream_buffer.wake_waiters()
            flags = Gst.SeekFlags.FLUSH | Gst.SeekFlags.KEY_UNIT
            res = self._pipeline.seek_simple(Gst.Format.TIME, flags, target_ns)
            self._seeking = False
            if res:
                self._last_seek_target = target_ns / Gst.SECOND
                self._last_seek_monotonic = time.monotonic()
            return bool(res)
        except Exception:
            self._seeking = False
            return False

    def seek(self, seconds_delta: float) -> bool:
        pos = self.get_position()
        if pos < 0:
            return False
        return self.seek_to(max(0.0, pos + float(seconds_delta)))


class SoundDeviceAudioPlayer(BaseAudioPlayer):
    """
    Pure Python/C fallback audio player using sounddevice and numpy.
    Provides sample-accurate position tracking on Windows without GStreamer.
    """
    supports_streaming: bool = True

    def __init__(self):
        self._stream = None
        self._audio_data = None
        self._stream_buffer: StreamingPCMBuffer | None = None
        self._stream_reached_eof = False
        self._sample_rate = 22050
        self._current_frame = 0
        self._volume = 1.0
        self._is_paused = False
        self._stopped = False
        self._on_eos = None
        self._on_error = None
        self._lock = threading.Lock()

    def play(self, file_path: str, on_eos=None, on_error=None, start_paused=False) -> bool:
        self.stop()
        self._stopped = False
        self._is_paused = start_paused
        self._on_eos = on_eos
        self._on_error = on_error
        self._current_frame = 0

        try:
            with wave.open(file_path, "rb") as wf:
                self._sample_rate = wf.getframerate()
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                n_frames = wf.getnframes()
                raw_bytes = wf.readframes(n_frames)

            dtype = np.int16 if sampwidth == 2 else np.uint8
            data = np.frombuffer(raw_bytes, dtype=dtype)
            if n_channels > 1:
                data = data.reshape(-1, n_channels)
            else:
                data = data.reshape(-1, 1)

            # Normalize to float32 for sounddevice
            self._audio_data = data.astype(np.float32) / 32768.0

            # Hardware Sample-Rate Auto-Resampling:
            # Shared-mode WASAPI/PortAudio requires hardware device sample rates (e.g. 44100 or 48000 Hz).
            # Interpolate frames dynamically if hardware output rate differs from source WAV.
            try:
                dev_info = sd.query_devices(kind='output')
                dev_sr = int(dev_info.get('default_samplerate', self._sample_rate))
                if dev_sr in (44100, 48000, 96000) and dev_sr != self._sample_rate:
                    orig_len = len(self._audio_data)
                    new_len = int(round(orig_len * dev_sr / self._sample_rate))
                    x_old = np.linspace(0.0, 1.0, orig_len)
                    x_new = np.linspace(0.0, 1.0, new_len)
                    if n_channels == 1:
                        resampled = np.interp(x_new, x_old, self._audio_data[:, 0])
                        self._audio_data = resampled.reshape(-1, 1).astype(np.float32)
                    else:
                        channels = [np.interp(x_new, x_old, self._audio_data[:, ch]) for ch in range(n_channels)]
                        self._audio_data = np.column_stack(channels).astype(np.float32)
                    self._sample_rate = dev_sr
            except Exception:
                pass

            def callback(outdata, frames, time_info, status):
                with self._lock:
                    if self._stopped or self._is_paused or self._audio_data is None:
                        outdata.fill(0)
                        return

                    remaining = len(self._audio_data) - self._current_frame
                    if remaining <= 0:
                        outdata.fill(0)
                        raise sd.CallbackStop()

                    chunk_size = min(frames, remaining)
                    slice_data = self._audio_data[self._current_frame:self._current_frame + chunk_size]
                    vol = self._volume
                    outdata[:chunk_size] = slice_data if vol >= 0.999 else (slice_data * vol)
                    if chunk_size < frames:
                        outdata[chunk_size:].fill(0)
                    self._current_frame += chunk_size

            def finished_callback():
                if not self._stopped and self._current_frame >= len(self._audio_data):
                    if self._on_eos:
                        self._on_eos()

            self._stream = sd.OutputStream(
                samplerate=self._sample_rate,
                channels=n_channels,
                callback=callback,
                finished_callback=finished_callback,
            )
            self._stream.start()
            return True
        except Exception as e:
            self.stop()
            if self._on_error:
                self._on_error(str(e))
            return False

    def play_stream(
        self,
        pcm_buffer: StreamingPCMBuffer,
        on_eos=None,
        on_error=None,
        start_paused=False,
    ) -> bool:
        self.stop()
        if not HAS_SOUNDDEVICE:
            if on_error:
                on_error("sounddevice is not available")
            return False

        self._stopped = False
        self._is_paused = start_paused
        self._stream_buffer = pcm_buffer
        self._stream_reached_eof = False
        self._on_eos = on_eos
        self._on_error = on_error
        self._current_frame = 0
        self._sample_rate = pcm_buffer.sample_rate
        n_channels = pcm_buffer.channels

        try:
            try:
                dev_info = sd.query_devices(kind='output')
                dev_sr = int(dev_info.get('default_samplerate', self._sample_rate))
                if dev_sr in (44100, 48000, 96000) and dev_sr != self._sample_rate:
                    self._sample_rate = dev_sr
            except Exception:
                pass

            def callback(outdata, frames, _time_info, _status):
                with self._lock:
                    if self._stopped or self._is_paused or self._stream_buffer is None:
                        outdata.fill(0)
                        return

                    chunk, produced, final_eof = self._stream_buffer.read_resampled_float32_nonblocking(
                        self._current_frame,
                        frames,
                        self._sample_rate,
                    )
                    if produced <= 0:
                        outdata.fill(0)
                        if final_eof:
                            self._stream_reached_eof = True
                            raise sd.CallbackStop()
                        # Transient underrun while producer is still synthesizing: stay silent without advancing
                        return

                    vol = self._volume
                    outdata[:produced] = chunk if vol >= 0.999 else (chunk * vol)
                    if produced < frames:
                        outdata[produced:].fill(0)
                    self._current_frame += produced

            def finished_callback():
                if not self._stopped and self._stream_reached_eof:
                    if self._on_eos:
                        self._on_eos()

            self._stream = sd.OutputStream(
                samplerate=self._sample_rate,
                channels=n_channels,
                callback=callback,
                finished_callback=finished_callback,
            )
            self._stream.start()
            return True
        except Exception as e:
            self.stop()
            if self._on_error:
                self._on_error(str(e))
            return False

    def pause(self) -> bool:
        with self._lock:
            self._is_paused = True
        return True

    def resume(self) -> bool:
        with self._lock:
            self._is_paused = False
        return True

    def stop(self):
        with self._lock:
            self._stopped = True
            self._is_paused = False
            self._audio_data = None
            self._stream_buffer = None
            self._stream_reached_eof = False
            self._current_frame = 0

        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def set_volume(self, volume: float) -> None:
        with self._lock:
            self._volume = max(0.0, min(1.0, float(volume)))

    def get_duration(self) -> float:
        with self._lock:
            if self._audio_data is not None and self._sample_rate > 0:
                return len(self._audio_data) / float(self._sample_rate)
            if self._stream_buffer is not None:
                avail = self._stream_buffer.available_duration()
                return avail if avail > 0 else -1.0
        return -1.0

    def get_position(self) -> float:
        with self._lock:
            if (self._audio_data is not None or self._stream_buffer is not None) and self._sample_rate > 0:
                return self._current_frame / float(self._sample_rate)
        return -1.0

    def seek_to(self, target_seconds: float) -> bool:
        with self._lock:
            if self._sample_rate <= 0:
                return False
            if self._audio_data is not None:
                total_sec = len(self._audio_data) / float(self._sample_rate)
            elif self._stream_buffer is not None:
                total_sec = self._stream_buffer.available_duration()
                if total_sec <= 0:
                    return False
            else:
                return False
            target_sec = max(0.0, float(target_seconds))
            target_sec = min(target_sec, max(0.0, total_sec - 0.2))
            self._current_frame = int(target_sec * self._sample_rate)
            return True

    def seek(self, seconds_delta: float) -> bool:
        pos = self.get_position()
        if pos < 0:
            return False
        return self.seek_to(max(0.0, pos + float(seconds_delta)))


class WinSoundAudioPlayer(BaseAudioPlayer):
    """
    Zero-dependency fallback audio player for Windows using Python standard library winsound.
    Guarantees audible playback even when GStreamer plugins and sounddevice PortAudio are missing.
    """

    def __init__(self):
        self._file_path = None
        self._start_time = 0.0
        self._duration = 0.0
        self._is_paused = False
        self._stopped = True
        self._on_eos = None
        self._on_error = None
        self._timer = None
        self._lock = threading.Lock()

    def play(self, file_path: str, on_eos=None, on_error=None, start_paused=False) -> bool:
        self.stop()
        if not HAS_WINSOUND:
            if on_error:
                on_error("winsound is not available on this platform")
            return False

        try:
            # Determine duration from WAV file if possible
            duration = 0.0
            try:
                with wave.open(file_path, "rb") as wf:
                    frames = wf.getnframes()
                    rate = wf.getframerate()
                    if rate > 0:
                        duration = frames / float(rate)
            except Exception:
                pass

            with self._lock:
                self._stopped = False
                self._is_paused = start_paused
                self._file_path = file_path
                self._duration = duration
                self._on_eos = on_eos
                self._on_error = on_error
                self._start_time = time.time()

            if not start_paused:
                winsound.PlaySound(file_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                if duration > 0:
                    self._schedule_eos(duration)
            return True
        except Exception as e:
            self.stop()
            if on_error:
                on_error(str(e))
            return False

    def _schedule_eos(self, delay: float):
        if self._timer:
            self._timer.cancel()

        def _eos_worker():
            with self._lock:
                if self._stopped or self._is_paused:
                    return
            if self._on_eos:
                self._on_eos()

        self._timer = threading.Timer(delay, _eos_worker)
        self._timer.daemon = True
        self._timer.start()

    def pause(self) -> bool:
        with self._lock:
            if self._stopped or self._is_paused:
                return True
            self._is_paused = True
            try:
                if HAS_WINSOUND:
                    winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
            if self._timer:
                self._timer.cancel()
                self._timer = None
            return True

    def resume(self) -> bool:
        with self._lock:
            if self._stopped or not self._is_paused:
                return True
            self._is_paused = False
            if self._file_path and os.path.isfile(self._file_path):
                try:
                    if HAS_WINSOUND:
                        winsound.PlaySound(self._file_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                    remaining = max(0.1, self._duration - (time.time() - self._start_time))
                    self._schedule_eos(remaining)
                    return True
                except Exception:
                    return False
            return False

    def stop(self):
        with self._lock:
            self._stopped = True
            self._is_paused = False
            if self._timer:
                self._timer.cancel()
                self._timer = None
            try:
                if HAS_WINSOUND:
                    winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def get_position(self) -> float:
        with self._lock:
            if self._stopped or self._is_paused:
                return -1.0
            elapsed = time.time() - self._start_time
            if self._duration > 0:
                return min(elapsed, self._duration)
            return elapsed

    def seek(self, seconds_delta: float) -> bool:
        # winsound does not support offset seeking
        return False


class SubprocessAudioPlayer(BaseAudioPlayer):
    """
    Subprocess fallback player using system CLI audio tools (aplay, paplay, pw-play, ffplay).
    """

    def __init__(self):
        self._proc = None
        self._stopped = True
        self._is_paused = False
        self._start_time = 0.0
        self._duration = 0.0
        self._on_eos = None
        self._on_error = None
        self._thread = None
        self._lock = threading.Lock()

    @staticmethod
    def is_available() -> bool:
        import shutil
        return any(shutil.which(cmd) for cmd in ["aplay", "paplay", "pw-play", "ffplay"])

    def play(self, file_path: str, on_eos=None, on_error=None, start_paused=False) -> bool:
        self.stop()
        import shutil
        import subprocess

        cmd = None
        for c in ["aplay", "paplay", "pw-play"]:
            if shutil.which(c):
                cmd = [c, file_path]
                break
        if not cmd and shutil.which("ffplay"):
            cmd = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", file_path]

        if not cmd:
            if on_error:
                on_error("No CLI audio playback tool available")
            return False

        try:
            duration = 0.0
            try:
                with wave.open(file_path, "rb") as wf:
                    frames = wf.getnframes()
                    rate = wf.getframerate()
                    if rate > 0:
                        duration = frames / float(rate)
            except Exception:
                pass

            with self._lock:
                self._stopped = False
                self._is_paused = start_paused
                self._duration = duration
                self._on_eos = on_eos
                self._on_error = on_error
                self._start_time = time.time()

            self._proc = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            def _wait():
                self._proc.wait()
                with self._lock:
                    stopped = self._stopped
                if not stopped and self._on_eos:
                    self._on_eos()

            self._thread = threading.Thread(target=_wait, daemon=True)
            self._thread.start()
            return True
        except Exception as e:
            self.stop()
            if on_error:
                on_error(str(e))
            return False

    def pause(self) -> bool:
        return False

    def resume(self) -> bool:
        return False

    def stop(self):
        with self._lock:
            self._stopped = True
            if self._proc:
                try:
                    self._proc.terminate()
                except Exception:
                    pass
                self._proc = None

    def get_position(self) -> float:
        with self._lock:
            if self._stopped or self._is_paused:
                return -1.0
            elapsed = time.time() - self._start_time
            if self._duration > 0:
                return min(elapsed, self._duration)
            return elapsed

    def seek(self, seconds_delta: float) -> bool:
        return False


def get_audio_player_chain() -> list[BaseAudioPlayer]:
    """Returns an ordered list of audio player instances to try in sequence."""
    players = []
    seen_classes = set()

    def add(player_cls, *args, **kwargs):
        if player_cls not in seen_classes:
            try:
                p = player_cls(*args, **kwargs)
                players.append(p)
                seen_classes.add(player_cls)
            except Exception:
                pass

    if sys.platform == "win32":
        if HAS_SOUNDDEVICE:
            add(SoundDeviceAudioPlayer)
        if HAS_GST and get_best_gst_audio_sink() is not None:
            add(GStreamerAudioPlayer)
        if HAS_WINSOUND:
            add(WinSoundAudioPlayer)
        if HAS_GST:
            add(GStreamerAudioPlayer)
    else:
        if HAS_GST and get_best_gst_audio_sink() is not None:
            add(GStreamerAudioPlayer)
        if HAS_SOUNDDEVICE:
            add(SoundDeviceAudioPlayer)
        if SubprocessAudioPlayer.is_available():
            add(SubprocessAudioPlayer)
        if HAS_GST:
            add(GStreamerAudioPlayer)

    if not players:
        players.append(BaseAudioPlayer())
    return players


def create_audio_player() -> BaseAudioPlayer:
    """Factory creating best available audio player with multi-tier fallback."""
    chain = get_audio_player_chain()
    return chain[0] if chain else BaseAudioPlayer()


def convert_wav_to_mp3(src_wav_path: str, dest_mp3_path: str, bitrate: int = 64, mono: bool = True):
    """
    Converts a WAV file to MP3 (default 64 kbps mono CBR).
    Uses GStreamer lamemp3enc if available; falls back to lameenc Python library.
    """
    # 1. Try GStreamer lamemp3enc
    if HAS_GST:
        try:
            mono_str = "true" if mono else "false"
            clean_src = str(Path(src_wav_path).resolve()).replace("\\", "/")
            clean_dest = str(Path(dest_mp3_path).resolve()).replace("\\", "/")
            pipe_str = (
                f'filesrc location="{clean_src}" ! decodebin ! audioconvert ! audioresample ! '
                f'lamemp3enc bitrate={bitrate} mono={mono_str} cbr=true ! id3v2mux ! filesink location="{clean_dest}"'
            )
            pipeline = Gst.parse_launch(pipe_str)
            if pipeline:
                pipeline.set_state(Gst.State.PLAYING)
                bus = pipeline.get_bus()
                msg = bus.timed_pop_filtered(Gst.CLOCK_TIME_NONE, Gst.MessageType.ERROR | Gst.MessageType.EOS)
                pipeline.set_state(Gst.State.NULL)
                if msg and msg.type == Gst.MessageType.EOS:
                    return
                elif msg and msg.type == Gst.MessageType.ERROR:
                    err, debug = msg.parse_error()
                    print(f"GStreamer MP3 encoding failed: {err} ({debug}), attempting fallback...")
        except Exception as e:
            print(f"GStreamer encoding error: {e}, attempting fallback...")

    # 2. Try lameenc (Python wheel, highly reliable on Windows without GStreamer plugins)
    if HAS_LAMEENC:
        with wave.open(src_wav_path, "rb") as wf:
            n_channels = wf.getnchannels()
            sample_rate = wf.getframerate()
            pcm_data = wf.readframes(wf.getnframes())

        encoder = lameenc.Encoder()
        encoder.set_bit_rate(bitrate)
        encoder.set_in_sample_rate(sample_rate)
        encoder.set_channels(n_channels)
        encoder.set_quality(2)  # High quality encoding
        mp3_data = encoder.encode(pcm_data)
        mp3_data += encoder.flush()

        with open(dest_mp3_path, "wb") as f:
            f.write(mp3_data)
        return

    # 3. Try system lame CLI encoder
    try:
        import subprocess
        cmd = ["lame", "-b", str(bitrate), src_wav_path, dest_mp3_path]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if res.returncode == 0 and os.path.isfile(dest_mp3_path):
            return
    except Exception:
        pass

    raise RuntimeError(
        "MP3 encoding failed: Neither GStreamer lamemp3enc, lameenc, nor lame CLI encoder is available."
    )
