# tests/test_navigation_session.py
#
# Automated unit tests for Navigation & Session Continuity:
# 1. Live word count & remaining duration clock
# 2. Interactive timeline scrub bar & absolute seeking
# 3. Click-any-word live jump (cached fast-seek & re-stream fallback) + From Start button
# 4. In-app volume slider & mute toggle across GStreamer / SoundDevice / Reader
# 5. Persistent workspace tabs & reading bookmarks across restarts
# 6. Loop playback + configurable pause gap countdown

import os
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

src_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
xml_path = os.path.join(src_dir, "readaloud.gresource.xml")

if os.path.exists(xml_path):
    with tempfile.NamedTemporaryFile(suffix=".gresource", delete=False) as tmp_res:
        tmp_res_path = tmp_res.name
    subprocess.run(
        [
            "glib-compile-resources",
            f"--target={tmp_res_path}",
            f"--sourcedir={src_dir}",
            xml_path,
        ],
        check=True,
    )
    try:
        res = Gio.Resource.load(tmp_res_path)
        res._register()
    finally:
        if os.path.exists(tmp_res_path):
            os.unlink(tmp_res_path)

from src.audio_backend import GStreamerAudioPlayer, SoundDeviceAudioPlayer
from src.navigation_session import (
    clamp_loop_gap_seconds,
    clamp_volume,
    count_words,
    estimate_speaking_seconds,
    find_word_timing_at_char_offset,
    format_active_playback_clock,
    format_duration_clock,
    format_idle_stats_label,
    load_workspace_session,
    save_workspace_session,
    snap_buffer_offset_to_word_start,
)
from src.reader import Reader
from src.window import ReadAloudWindow


class TestNavigationAndSessionContinuity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Adw.init()
        cls.app = Adw.Application(application_id="im.zackarious.ReadAloud.TestNavSession")
        cls.app.register()

    def setUp(self):
        with patch("os.path.exists", return_value=False):
            self.window = ReadAloudWindow(application=self.app)
        self.drain_main_loop()

    def tearDown(self):
        if hasattr(self.window, "_cancel_loop_countdown"):
            self.window._cancel_loop_countdown()
        if hasattr(self.window, "_cleanup_temp_audio"):
            self.window._cleanup_temp_audio()
        self.window.destroy()
        self.drain_main_loop()

    def drain_main_loop(self):
        ctx = GLib.MainContext.default()
        while ctx.iteration(False):
            pass

    # =========================================================================
    # 1. Live Word Count & Remaining Duration Clock
    # =========================================================================

    def test_word_count_and_duration_clock_formatters(self):
        """count_words, estimate_speaking_seconds, and clock formatters produce clean human labels."""
        self.assertEqual(count_words(""), 0)
        self.assertEqual(count_words("   ---   "), 0)
        self.assertEqual(count_words("Hello world, this is ReadAloud!"), 5)

        self.assertEqual(format_duration_clock(0), "00:00")
        self.assertEqual(format_duration_clock(125), "02:05")
        self.assertEqual(format_duration_clock(3661), "01:01:01")

        slower = estimate_speaking_seconds(300, speed_multiplier=0.6)
        faster = estimate_speaking_seconds(300, speed_multiplier=1.2)
        self.assertGreater(slower, faster)

        self.assertEqual(format_idle_stats_label(0, 0), "0 words")
        idle_lbl = format_idle_stats_label(500, 180, bookmark_offset=250, total_chars=1000)
        self.assertIn("500 words", idle_lbl)
        self.assertIn("~03:00", idle_lbl)
        self.assertIn("Bookmarked 25%", idle_lbl)

        active_lbl = format_active_playback_clock(40.0, 100.0, is_paused=False)
        self.assertEqual(active_lbl, "40% · 00:40 / 01:40 (-01:00)")
        paused_lbl = format_active_playback_clock(40.0, 100.0, is_paused=True)
        self.assertTrue(paused_lbl.startswith("Paused 40%"))

    def test_live_word_stats_update_as_buffer_and_playback_change(self):
        """word_stats_label updates live when text is typed and shows remaining clock during playback."""
        self.assertEqual(self.window.word_stats_label.get_label(), "0 words")

        buf = self.window.main_text_view.get_buffer()
        buf.set_text(" ".join(["word"] * 120))
        self.drain_main_loop()
        self.assertIn("120 words", self.window.word_stats_label.get_label())

        mock_reader = MagicMock()
        mock_reader.get_playback_position.return_value = 30.0
        mock_reader.get_total_duration.return_value = 120.0
        mock_reader.word_timings = [{"start_time": 0.0, "end_time": 120.0, "start_char": 0, "end_char": 4}]
        self.window.reader = mock_reader
        self.window.is_playing = True
        self.window.is_paused = False

        self.window._update_word_stats_and_timeline()
        self.assertEqual(self.window.word_stats_label.get_label(), "25% · 00:30 / 02:00 (-01:30)")
        self.assertAlmostEqual(self.window.timeline_adjustment.get_value(), 0.25, places=2)
        self.assertTrue(self.window.timeline_scale.get_sensitive())

    # =========================================================================
    # 2. Interactive Timeline Scrub Bar & Absolute Seeking
    # =========================================================================

    def test_timeline_scrub_bar_seeks_within_synthesized_audio(self):
        """Scrubbing timeline_scale calls reader.seek_to with proportional target timestamp."""
        mock_reader = MagicMock()
        mock_reader.get_total_duration.return_value = 200.0
        mock_reader.get_synthesized_duration.return_value = 200.0
        mock_reader.get_playback_position.return_value = 100.0
        mock_reader.seek_to.return_value = True
        mock_reader.word_timings = [
            {"start_time": 0.0, "end_time": 90.0, "start_char": 0, "end_char": 5},
            {"start_time": 90.0, "end_time": 200.0, "start_char": 6, "end_char": 11},
        ]

        self.window.main_text_view.get_buffer().set_text("First second")
        self.window.reader = mock_reader
        self.window.is_playing = True
        self.window.is_paused = False

        ok = self.window.seek_to_timeline_fraction(0.5)
        self.assertTrue(ok)
        mock_reader.seek_to.assert_called_once_with(100.0)

    def test_timeline_never_freezes_at_zero_after_scrubbing_and_restarting_playback(self):
        """Regression test: scrubbing timeline_scale never leaves slider frozen at 0% on subsequent playbacks."""
        self.window.main_text_view.get_buffer().set_text(
            "Can you please convert this audio recording to a court style transcript"
        )
        mock_reader = MagicMock()
        mock_reader.start_char_offset = 0
        mock_reader._synthesis_finished = True
        mock_reader.get_total_duration.return_value = 4.0
        mock_reader.get_synthesized_duration.return_value = 4.0
        mock_reader.get_playback_position.return_value = 1.0
        mock_reader.seek_to.return_value = True
        mock_reader.word_timings = [
            {"start_time": 0.0, "end_time": 2.5, "start_char": 0, "end_char": 3},
            {"start_time": 2.5, "end_time": 4.0, "start_char": 49, "end_char": 54},
        ]

        self.window.reader = mock_reader
        self.window.is_playing = True
        self.window.is_paused = False

        # Simulate user dragging / clicking timeline_scale multiple times (rapid drag + coalesce)
        self.window.timeline_scale.emit("change-value", Gtk.ScrollType.JUMP, 0.25)
        self.window.timeline_scale.emit("change-value", Gtk.ScrollType.JUMP, 0.75)
        if self.window._scrub_coalesce_timer_id is not None:
            self.window._flush_pending_timeline_scrub()
        self.assertEqual(mock_reader.seek_to.call_args[0][0], 3.0)

        # Stop playback -> resets to idle
        self.window.stop_playback()
        self.assertEqual(self.window.timeline_adjustment.get_value(), 0.0)

        # Start a new playback and advance to 68% (2.72s / 4.0s)
        self.window.reader = mock_reader
        self.window.is_playing = True
        self.window.is_paused = False
        self.window._last_user_scrub_monotonic = 0.0
        mock_reader.get_playback_position.return_value = 2.72

        self.window._update_word_stats_and_timeline()
        self.assertIn("68%", self.window.word_stats_label.get_label())
        self.assertAlmostEqual(self.window.timeline_adjustment.get_value(), 0.68, places=2)

    def test_idle_timeline_scrub_sets_bookmark_and_gstreamer_retains_post_seek_position(self):
        """Scrubbing timeline while idle pre-positions reading bookmark; GStreamer retains sought timestamp during pre-roll."""
        sample = "Word one two three four five six seven eight nine ten."
        self.window.main_text_view.get_buffer().set_text(sample)
        self.drain_main_loop()
        self.assertTrue(self.window.timeline_scale.get_sensitive())

        # Scrub while idle to 50% -> sets reading bookmark
        self.window.timeline_scale.emit("change-value", Gtk.ScrollType.JUMP, 0.5)
        cur_page = self.window.tab_view.get_selected_page()
        self.assertGreater(self.window._get_page_bookmark_offset(cur_page), 0)
        self.assertIn("Bookmarked", self.window.word_stats_label.get_label())

        # Verify GStreamerAudioPlayer returns sought target during transient query_position failure
        gst_player = GStreamerAudioPlayer()
        fake_pipeline = MagicMock()
        fake_pipeline.query_duration.return_value = (True, 4_000_000_000)
        fake_pipeline.seek_simple.return_value = True
        fake_pipeline.query_position.return_value = (False, -1)
        gst_player._pipeline = fake_pipeline

        self.assertTrue(gst_player.seek_to(2.5))
        self.assertAlmostEqual(gst_player.get_position(), 2.5, places=2)

    def test_sounddevice_and_gstreamer_players_support_volume_and_seek_to(self):
        """Audio backend players clamp volume [0.0, 1.0] and support seek_to / get_duration."""
        sd_player = SoundDeviceAudioPlayer()
        sd_player.set_volume(0.35)
        self.assertAlmostEqual(sd_player.get_volume(), 0.35)

        gst_player = GStreamerAudioPlayer()
        gst_player.set_volume(1.5)
        self.assertAlmostEqual(gst_player.get_volume(), 1.0)
        gst_player.set_volume(-0.4)
        self.assertAlmostEqual(gst_player.get_volume(), 0.0)

    # =========================================================================
    # 3. Click-Any-Word Live Jump & Restart From Start
    # =========================================================================

    def test_snap_and_word_timing_offset_lookup(self):
        """snap_buffer_offset_to_word_start and find_word_timing_at_char_offset locate target word cleanly."""
        sample = "Alpha Beta Gamma"
        self.assertEqual(snap_buffer_offset_to_word_start(sample, 0), 0)
        self.assertEqual(snap_buffer_offset_to_word_start(sample, 3), 0)   # inside 'Alpha'
        self.assertEqual(snap_buffer_offset_to_word_start(sample, 5), 6)   # space before 'Beta'
        self.assertEqual(snap_buffer_offset_to_word_start(sample, 8), 6)   # inside 'Beta'
        self.assertEqual(snap_buffer_offset_to_word_start(sample, 13), 11) # inside 'Gamma'

        timings = [
            {"start_char": 0, "end_char": 5, "start_time": 0.0, "end_time": 0.5},
            {"start_char": 6, "end_char": 10, "start_time": 0.5, "end_time": 1.0},
            {"start_char": 11, "end_char": 16, "start_time": 1.0, "end_time": 1.6},
        ]
        self.assertEqual(find_word_timing_at_char_offset(timings, 6)["start_time"], 0.5)
        self.assertEqual(find_word_timing_at_char_offset(timings, 11)["start_time"], 1.0)
        self.assertIsNone(find_word_timing_at_char_offset(timings, 25))

    def test_click_word_live_jump_fast_seek_and_restream_fallback(self):
        """jump_playback_to_char_offset uses fast seek_to when synthesized, and re-streams when outside range."""
        text = "First sentence here. Second sentence ahead. Third sentence far away."
        self.window.main_text_view.get_buffer().set_text(text)

        second_idx = text.index("Second")
        third_idx = text.index("Third")

        mock_reader = MagicMock()
        mock_reader.start_char_offset = 0
        mock_reader.get_total_duration.return_value = 9.0
        mock_reader.seek_to.return_value = True
        # Only first two sentences synthesized so far
        mock_reader.word_timings = [
            {"start_char": 0, "end_char": 5, "start_time": 0.0, "end_time": 1.0},
            {"start_char": second_idx, "end_char": second_idx + 6, "start_time": 3.2, "end_time": 3.8},
        ]
        self.window.reader = mock_reader
        self.window.is_playing = True
        self.window.is_paused = False

        # 1. Fast path: click inside "Second" -> instant seek_to(3.2) without creating a new Reader!
        with patch("src.window.Reader") as new_reader_cls:
            self.assertTrue(self.window.jump_playback_to_char_offset(second_idx + 2))
            mock_reader.seek_to.assert_called_once_with(3.2)
            new_reader_cls.assert_not_called()
            self.assertEqual(self.window.main_text_view._highlight_range, (second_idx, second_idx + 6))

        # 2. Fallback path: click inside "Third" (not yet synthesized) -> seamlessly re-streams from Third!
        replacement_reader = MagicMock()
        replacement_reader.temp_path = None
        with patch("src.window.Reader", return_value=replacement_reader) as new_reader_cls:
            self.assertTrue(self.window.jump_playback_to_char_offset(third_idx + 2))
            new_reader_cls.assert_called_once()
            called_args, called_kwargs = new_reader_cls.call_args
            self.assertTrue(called_args[0].startswith("Third sentence"))
            self.assertEqual(called_kwargs["start_char_offset"], third_idx)

    # =========================================================================
    # 4. In-App Volume Slider & Mute Toggle
    # =========================================================================

    def test_in_app_volume_slider_and_mute_forward_to_active_reader(self):
        """Adjusting playback_volume and toggle_mute updates active Reader volume and speaker icons."""
        mock_reader = MagicMock()
        self.window.reader = mock_reader

        self.window.set_playback_volume(0.5)
        self.assertAlmostEqual(self.window.playback_volume, 0.5)
        mock_reader.set_volume.assert_called_with(0.5)
        self.assertEqual(self.window.volume_menu_button.get_icon_name(), "audio-volume-medium-symbolic")

        # Mute preserves underlying 50% level while reporting 0.0 effective volume
        self.window.toggle_mute()
        self.assertTrue(self.window.playback_muted)
        self.assertAlmostEqual(self.window.playback_volume, 0.0)
        mock_reader.set_volume.assert_called_with(0.0)
        self.assertEqual(self.window.volume_menu_button.get_icon_name(), "audio-volume-muted-symbolic")

        # Unmute restores 50%
        self.window.toggle_mute()
        self.assertFalse(self.window.playback_muted)
        self.assertAlmostEqual(self.window.playback_volume, 0.5)
        mock_reader.set_volume.assert_called_with(0.5)

    # =========================================================================
    # 5. Persistent Workspace Tabs & Reading Bookmarks Across Restarts
    # =========================================================================

    def test_persistent_session_and_reading_bookmarks_roundtrip(self):
        """Open tabs, titles, contents, active tab, and reading bookmark offsets survive restart."""
        with tempfile.TemporaryDirectory() as tmpdir:
            session_file = Path(tmpdir) / "session.json"

            # Populate Tab 1 and Tab 2 with distinct reading bookmarks
            p1 = self.window.tab_view.get_nth_page(0)
            p1.set_title("Chapter 1 — Introduction")
            t1 = "Welcome to chapter one. Here is the bookmarked sentence in the middle."
            self.window.main_text_view.get_buffer().set_text(t1)
            bmk1 = t1.index("Here is")
            self.window._apply_bookmark_to_page(p1, bmk1)

            t2 = "Chapter two continues the story with offline neural narration."
            p2 = self.window.create_new_tab(title="Chapter 2 — Deep Dive", text=t2)
            bmk2 = t2.index("offline")
            self.window._apply_bookmark_to_page(p2, bmk2)
            self.window.tab_view.set_selected_page(p2)

            self.assertTrue(self.window.save_workspace_session_state(session_path=session_file))
            self.assertTrue(session_file.is_file())

            # Create a brand-new window simulating an application restart
            with patch("os.path.exists", return_value=False):
                restarted_win = ReadAloudWindow(application=self.app)
            try:
                self.assertTrue(restarted_win.restore_workspace_session_state(session_path=session_file))
                self.drain_main_loop()

                self.assertEqual(restarted_win.tab_view.get_n_pages(), 2)
                rp1 = restarted_win.tab_view.get_nth_page(0)
                rp2 = restarted_win.tab_view.get_nth_page(1)
                self.assertEqual(rp1.get_title(), "Chapter 1 — Introduction")
                self.assertEqual(rp2.get_title(), "Chapter 2 — Deep Dive")
                self.assertEqual(restarted_win.tab_view.get_selected_page(), rp2)

                # Verify bookmarks restored and status badge reflects Bookmarked %
                self.assertEqual(restarted_win._get_page_bookmark_offset(rp1), bmk1)
                self.assertEqual(restarted_win._get_page_bookmark_offset(rp2), bmk2)
                self.assertIn("Bookmarked", restarted_win.word_stats_label.get_label())
                self.assertTrue(restarted_win.restart_from_top_button.get_visible())

                # Pressing Read Text resumes directly from the bookmarked word!
                started_offsets = []
                restarted_win.start_playback = lambda *_a, **kw: started_offsets.append(kw.get("start_char_offset"))
                restarted_win.read_text()
                self.assertEqual(started_offsets, [bmk2])
            finally:
                restarted_win.destroy()
                self.drain_main_loop()

    # =========================================================================
    # 6. Loop Playback + Configurable Pause Gap
    # =========================================================================

    def test_loop_playback_shortcut_countdown_and_stop_cancellation(self):
        """Ctrl+L toggles Loop Playback; natural EOS counts down loop_gap_seconds and replays or cancels on Stop."""
        self.window.main_text_view.get_buffer().set_text("Practice sentence for language shadowing.")

        # Ctrl+L enables Loop Playback
        handled = self.window._on_key_pressed(None, Gdk.KEY_l, 0, Gdk.ModifierType.CONTROL_MASK)
        self.assertTrue(handled)
        self.assertTrue(self.window.loop_playback)
        self.assertTrue(self.window.loop_menu_button.has_css_class("comfort-active-btn"))

        # 1. Immediate replay when gap == 0s
        self.window.set_loop_gap_seconds(0)
        replays = []
        with patch.object(self.window, "_trigger_loop_replay", side_effect=lambda: replays.append(True)):
            self.window.is_playing = True
            self.window.on_playback_finished_naturally()
            self.assertEqual(len(replays), 1)

        # 2. Countdown gap == 2s ticks down and triggers replay
        self.window.set_loop_gap_seconds(2)
        self.window.is_playing = True
        self.window.on_playback_finished_naturally()
        self.assertIn("2s", self.window.word_stats_label.get_label())
        self.assertIsNotNone(self.window._loop_countdown_timer_id)

        # Simulate first 1-second tick -> 1s remaining
        keep_going = self.window._on_loop_countdown_tick()
        self.assertTrue(keep_going)
        self.assertIn("1s", self.window.word_stats_label.get_label())

        # Stopping playback mid-countdown cancels the loop cleanly without replaying
        self.window.stop_playback()
        self.assertIsNone(self.window._loop_countdown_timer_id)
        self.assertFalse(self.window.is_playing)

    def test_normalizers_clamp_volume_and_loop_gap(self):
        """clamp_volume and clamp_loop_gap_seconds enforce safe bounds."""
        self.assertEqual(clamp_volume(2.5), 1.0)
        self.assertEqual(clamp_volume(-1.0), 0.0)
        self.assertEqual(clamp_volume("bad", default=0.8), 0.8)
        self.assertEqual(clamp_loop_gap_seconds(-5), 0)
        self.assertEqual(clamp_loop_gap_seconds(9999), 600)
        self.assertEqual(clamp_loop_gap_seconds("bad", default=3), 3)


if __name__ == "__main__":
    unittest.main()
