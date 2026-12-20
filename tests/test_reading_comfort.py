# tests/test_reading_comfort.py
#
# Automated unit tests for Offline Accessibility & Reading Comfort:
# - Bundled offline OpenDyslexic font discovery, registration, and attribution
# - Dyslexia font toggle & automatic relaxed line/letter spacing
# - Low-glare paper tints (System Default, Warm Cream, Classic Sepia, Soft Sage, Calm Sky, Warm Night)
# - Full-Screen Focus Mode (chrome hiding, centered book-column margins, floating exit pill, shortcuts)
# - Settings persistence

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

from src.main import LICENSING_TEXT, ReadAloudApplication
from src.reading_comfort import (
    BUNDLED_DYSLEXIA_FONTS,
    DYSLEXIA_FONT_FAMILY,
    PAPER_TINTS,
    SPACING_NORMAL,
    SPACING_RELAXED,
    SPACING_WIDE,
    TINT_CREAM,
    TINT_DEFAULT,
    TINT_NIGHT,
    TINT_SAGE,
    TINT_SEPIA,
    TINT_SKY,
    build_reading_comfort_css,
    compute_focus_horizontal_margin,
    get_bundled_font_paths,
    is_dyslexia_font_available,
    normalize_paper_tint,
    normalize_spacing_mode,
    register_bundled_fonts,
)
from src.window import ReadAloudWindow


class TestReadingComfortAndAccessibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Adw.init()
        cls.app = Adw.Application(application_id="im.zackarious.ReadAloud.TestReadingComfort")
        cls.app.register()

    def setUp(self):
        with patch("os.path.exists", return_value=False):
            self.window = ReadAloudWindow(application=self.app)
        self.drain_main_loop()

    def tearDown(self):
        if hasattr(self.window, "_cleanup_temp_audio"):
            self.window._cleanup_temp_audio()
        self.window.destroy()
        self.drain_main_loop()

    def drain_main_loop(self):
        ctx = GLib.MainContext.default()
        while ctx.iteration(False):
            pass

    # =========================================================================
    # 1. Offline Bundled OpenDyslexic Font & Legal Attribution
    # =========================================================================

    def test_bundled_opendyslexic_font_files_exist_offline(self):
        """Both OpenDyslexic Regular and Bold OTF files and OFL.txt exist offline in src/fonts."""
        paths = get_bundled_font_paths()
        names = [p.name for p in paths]
        for expected in BUNDLED_DYSLEXIA_FONTS:
            self.assertIn(expected, names)
        for p in paths:
            self.assertTrue(p.is_file())
            self.assertGreater(p.stat().st_size, 50_000)

        ofl_path = Path(src_dir) / "fonts" / "OFL.txt"
        self.assertTrue(ofl_path.is_file())
        self.assertIn("SIL OPEN FONT LICENSE", ofl_path.read_text(encoding="utf-8"))

    def test_runtime_font_registration_makes_opendyslexic_available_to_pango(self):
        """register_bundled_fonts registers OpenDyslexic with Fontconfig/Pango offline."""
        self.assertTrue(register_bundled_fonts(force=True))
        self.assertTrue(is_dyslexia_font_available())

    def test_gresource_contains_embedded_opendyslexic_fonts(self):
        """GResource bundle embeds OpenDyslexic OTFs as a portable fallback."""
        for fname in BUNDLED_DYSLEXIA_FONTS:
            gbytes = Gio.resources_lookup_data(
                f"/im/zackarious/ReadAloud/fonts/{fname}",
                Gio.ResourceLookupFlags.NONE,
            )
            self.assertGreater(len(gbytes.get_data()), 50_000)

    def test_licensing_and_credits_include_opendyslexic_sil_ofl(self):
        """Legal text and Credits subpage attribute Abbie Gonzalez and SIL Open Font License v1.1."""
        self.assertIn("OpenDyslexic", LICENSING_TEXT)
        self.assertIn("SIL Open Font License", LICENSING_TEXT)
        self.assertIn("https://opendyslexic.org", LICENSING_TEXT)

        app = ReadAloudApplication()
        about = app._create_about_window()
        rows = {}

        def walk(widget):
            if isinstance(widget, Adw.ActionRow):
                rows[widget.get_title()] = widget.get_subtitle()
            child = widget.get_first_child()
            while child:
                walk(child)
                child = child.get_next_sibling()

        walk(about)
        self.assertEqual(rows.get("Abbie Gonzalez (OpenDyslexic Font)"), "https://opendyslexic.org")
        self.assertEqual(rows.get("SIL Open Font License v1.1"), "https://openfontlicense.org")

    # =========================================================================
    # 2. GTK4 CSS Validity Across All Font, Spacing & Paper Tint Combinations
    # =========================================================================

    def test_all_css_combinations_parse_without_gtk4_errors(self):
        """Every combination of Dyslexia font, spacing preset, paper tint, and Focus Mode produces 0 GTK4 CSS warnings."""
        for dys in (False, True):
            for spacing in (SPACING_NORMAL, SPACING_RELAXED, SPACING_WIDE):
                for tint in PAPER_TINTS:
                    for focus in (False, True):
                        css = build_reading_comfort_css(
                            zoom_percent=150,
                            dyslexia_font=dys,
                            spacing_mode=spacing,
                            paper_tint=tint,
                            focus_mode=focus,
                        )
                        provider = Gtk.CssProvider()
                        errors = []
                        provider.connect("parsing-error", lambda _p, _s, err: errors.append(str(err)))
                        provider.load_from_string(css)
                        self.assertEqual(
                            errors,
                            [],
                            f"GTK4 CSS parse error for dys={dys}, spacing={spacing}, tint={tint}, focus={focus}: {errors}",
                        )
                        if dys:
                            self.assertIn(DYSLEXIA_FONT_FAMILY, css)
                        if tint != TINT_DEFAULT:
                            self.assertIn(str(PAPER_TINTS[tint]["bg"]), css)

    # =========================================================================
    # 3. Dyslexia Font & Reading Spacing Actions, Auto-Bump, and Multi-Tab Sync
    # =========================================================================

    def test_dyslexia_font_auto_bumps_and_restores_relaxed_spacing(self):
        """Enabling Dyslexia font automatically switches standard spacing to relaxed and restores on disable."""
        self.assertFalse(self.window.dyslexia_font)
        self.assertEqual(self.window.reading_spacing, SPACING_NORMAL)

        # Turn ON -> auto-bumps spacing to 'relaxed'
        self.window.set_dyslexia_font(True)
        self.drain_main_loop()
        self.assertTrue(self.window.dyslexia_font)
        self.assertEqual(self.window.reading_spacing, SPACING_RELAXED)
        self.assertTrue(self.window.reading_comfort_button.has_css_class("comfort-active-btn"))

        tv = self.window.main_text_view
        self.assertGreater(tv.get_pixels_inside_wrap(), 0)
        self.assertGreater(tv.get_pixels_below_lines(), 0)

        # Turn OFF -> restores spacing back to 'normal'
        self.window.set_dyslexia_font(False)
        self.drain_main_loop()
        self.assertFalse(self.window.dyslexia_font)
        self.assertEqual(self.window.reading_spacing, SPACING_NORMAL)
        self.assertEqual(tv.get_pixels_inside_wrap(), 0)
        self.assertFalse(self.window.reading_comfort_button.has_css_class("comfort-active-btn"))

    def test_explicit_wide_spacing_preserved_when_dyslexia_font_disabled(self):
        """If the user explicitly selects Wide spacing, disabling Dyslexia font preserves Wide spacing."""
        self.window.set_dyslexia_font(True)
        self.window.set_reading_spacing(SPACING_WIDE)
        self.window. _spacing_auto_bumped = False
        self.window.set_dyslexia_font(False)
        self.assertEqual(self.window.reading_spacing, SPACING_WIDE)

    def test_new_tabs_inherit_active_spacing_and_focus_margins(self):
        """Newly opened tabs immediately receive active line spacing and Focus Mode column margins."""
        self.window.set_reading_spacing(SPACING_WIDE)
        self.window.set_focus_mode(True)
        self.drain_main_loop()

        self.window.create_new_tab(title="Chapter 2", text="Sample text.")
        tv2 = self.window.main_text_view
        self.assertEqual(tv2.get_pixels_inside_wrap(), 10)
        self.assertGreaterEqual(tv2.get_left_margin(), 28)
        self.assertEqual(tv2.get_top_margin(), 36)
        self.assertGreaterEqual(tv2.get_bottom_margin(), 300)

    # =========================================================================
    # 4. Low-Glare Paper Tints & Reset Reading Comfort
    # =========================================================================

    def test_paper_tints_action_and_reset(self):
        """Switching paper tints updates action state and active indicator; reset restores defaults."""
        action = self.window.lookup_action("paper-tint")
        self.assertIsNotNone(action)
        self.assertEqual(self.window.paper_tint, TINT_DEFAULT)
        self.assertTrue(self.window.editor_overlay.has_css_class("reading-surface"))

        for tint_id in (TINT_CREAM, TINT_SEPIA, TINT_SAGE, TINT_SKY, TINT_NIGHT):
            action.change_state(GLib.Variant.new_string(tint_id))
            self.drain_main_loop()
            self.assertEqual(self.window.paper_tint, tint_id)
            self.assertTrue(self.window.reading_comfort_button.has_css_class("comfort-active-btn"))

            # Verify GTK4 actually applies the tint foreground ink color onto main_text_view
            expected_rgba = Gdk.RGBA()
            expected_rgba.parse(str(PAPER_TINTS[tint_id]["fg"]))
            actual_rgba = self.window.main_text_view.get_color()
            self.assertAlmostEqual(actual_rgba.red, expected_rgba.red, places=2)
            self.assertAlmostEqual(actual_rgba.green, expected_rgba.green, places=2)
            self.assertAlmostEqual(actual_rgba.blue, expected_rgba.blue, places=2)

        self.window.set_dyslexia_font(True)
        self.window.reset_reading_comfort()
        self.drain_main_loop()

        self.assertFalse(self.window.dyslexia_font)
        self.assertEqual(self.window.reading_spacing, SPACING_NORMAL)
        self.assertEqual(self.window.paper_tint, TINT_DEFAULT)
        self.assertFalse(self.window.reading_comfort_button.has_css_class("comfort-active-btn"))

    # =========================================================================
    # 5. Full-Screen Distraction-Free Focus Mode & Keyboard Shortcuts
    # =========================================================================

    def test_focus_mode_hides_chrome_centers_column_and_restores_cleanly(self):
        """Entering Focus Mode hides header/tab chrome, reveals exit pill, centers margins, and exits cleanly."""
        self.assertFalse(self.window.focus_mode)
        self.assertTrue(self.window.header_bar.get_visible())
        self.assertTrue(self.window.tab_bar_overlay.get_visible())
        self.assertFalse(self.window.focus_exit_revealer.get_reveal_child())

        # Enter Focus Mode
        self.window.set_focus_mode(True)
        self.drain_main_loop()
        self.assertTrue(self.window.focus_mode)
        self.assertTrue(self.window.has_css_class("focus-mode-active"))
        self.assertFalse(self.window.header_bar.get_visible())
        self.assertFalse(self.window.tab_bar_overlay.get_visible())
        self.assertTrue(self.window.focus_exit_revealer.get_reveal_child())
        self.assertTrue(self.window.focus_exit_revealer.get_can_target())
        self.assertEqual(self.window.main_text_view.get_top_margin(), 36)
        self.assertGreaterEqual(self.window.main_text_view.get_left_margin(), 28)

        # Clicking floating Exit Focus button restores normal chrome
        self.window.focus_exit_button.emit("clicked")
        self.drain_main_loop()
        self.assertFalse(self.window.focus_mode)
        self.assertFalse(self.window.has_css_class("focus-mode-active"))
        self.assertTrue(self.window.header_bar.get_visible())
        self.assertTrue(self.window.tab_bar_overlay.get_visible())
        self.assertFalse(self.window.focus_exit_revealer.get_reveal_child())
        self.assertEqual(self.window.main_text_view.get_left_margin(), 12)
        self.assertEqual(self.window.main_text_view.get_top_margin(), 6)

    def test_keyboard_shortcuts_ctrl_shift_d_ctrl_shift_f_and_escape(self):
        """Ctrl+Shift+D toggles Dyslexia font, Ctrl+Shift+F toggles Focus Mode, and Esc exits Focus Mode when idle."""
        mods = Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK

        # Ctrl+Shift+D -> Dyslexia font ON
        self.assertTrue(self.window._on_key_pressed(None, Gdk.KEY_D, 0, mods))
        self.assertTrue(self.window.dyslexia_font)

        # Ctrl+Shift+F -> Focus Mode ON
        self.assertTrue(self.window._on_key_pressed(None, Gdk.KEY_F, 0, mods))
        self.assertTrue(self.window.focus_mode)

        # When playing, Escape stops playback first without exiting Focus Mode
        stopped = []
        self.window.is_playing = True
        orig_stop = self.window.stop_playback
        self.window.stop_playback = lambda *_a: (stopped.append(True), setattr(self.window, "is_playing", False))
        try:
            self.assertTrue(self.window._on_key_pressed(None, Gdk.KEY_Escape, 0, Gdk.ModifierType.NO_MODIFIER_MASK))
            self.assertEqual(len(stopped), 1)
            self.assertTrue(self.window.focus_mode)

            # Second Escape while idle exits Focus Mode
            self.assertTrue(self.window._on_key_pressed(None, Gdk.KEY_Escape, 0, Gdk.ModifierType.NO_MODIFIER_MASK))
            self.assertFalse(self.window.focus_mode)
        finally:
            self.window.stop_playback = orig_stop

    def test_compute_focus_horizontal_margin_scales_for_wide_displays(self):
        """compute_focus_horizontal_margin keeps column ~860px wide on Full HD and >=28px on compact windows."""
        self.assertEqual(compute_focus_horizontal_margin(700), 28)
        self.assertEqual(compute_focus_horizontal_margin(1920), (1920 - 860) // 2)
        self.assertEqual(compute_focus_horizontal_margin(2560), (2560 - 860) // 2)

    # =========================================================================
    # 6. Settings Persistence & Normalization
    # =========================================================================

    def test_reading_comfort_saved_in_settings_json(self):
        """_save_settings persists dyslexia_font, reading_spacing, and paper_tint."""
        self.window.set_dyslexia_font(True)
        self.window.set_reading_spacing(SPACING_WIDE)
        self.window.set_paper_tint(TINT_SEPIA)

        with patch("json.dump") as mock_dump, patch("builtins.open"):
            self.window._save_settings()
            saved = mock_dump.call_args[0][0]
            self.assertTrue(saved["dyslexia_font"])
            self.assertEqual(saved["reading_spacing"], SPACING_WIDE)
            self.assertEqual(saved["paper_tint"], TINT_SEPIA)

    def test_normalizers_handle_invalid_values_safely(self):
        """Normalizers fall back to safe defaults for unknown values."""
        self.assertEqual(normalize_spacing_mode("unknown"), SPACING_NORMAL)
        self.assertEqual(normalize_spacing_mode(None), SPACING_NORMAL)
        self.assertEqual(normalize_paper_tint("unknown"), TINT_DEFAULT)
        self.assertEqual(normalize_paper_tint(123), TINT_DEFAULT)


if __name__ == "__main__":
    unittest.main()
