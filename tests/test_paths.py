# tests/test_paths.py
import unittest
import sys
from pathlib import Path
from src.paths import (
    is_frozen,
    get_app_dir,
    get_app_data_dir,
    get_executable_dir,
    get_user_data_dir,
    get_user_data_file_path,
    get_model_search_paths,
    get_resource_bundle_path,
)

class TestPaths(unittest.TestCase):
    def test_is_frozen_in_normal_python(self):
        self.assertFalse(is_frozen())

    def test_get_app_dir_returns_valid_path(self):
        app_dir = get_app_dir()
        self.assertIsInstance(app_dir, Path)
        self.assertTrue(app_dir.is_dir())

    def test_get_executable_dir_returns_valid_path(self):
        exe_dir = get_executable_dir()
        self.assertIsInstance(exe_dir, Path)
        self.assertTrue(exe_dir.is_dir())

    def test_get_user_data_dir(self):
        user_dir = get_user_data_dir()
        self.assertIsInstance(user_dir, Path)
        self.assertTrue(len(str(user_dir)) > 0)

    def test_get_model_search_paths(self):
        paths = get_model_search_paths()
        self.assertIsInstance(paths, list)
        self.assertTrue(len(paths) > 0)
        # Verify repository models directory is in search paths
        repo_models = Path(__file__).resolve().parent.parent / "models"
        self.assertIn(repo_models.resolve(), paths)

    def test_windows_mock_paths(self):
        """Simulate Windows frozen bundle environment."""
        orig_frozen = getattr(sys, "frozen", False)
        orig_platform = sys.platform
        orig_executable = sys.executable

        try:
            sys.frozen = True
            sys.platform = "win32"
            sys.executable = r"C:\Program Files\ReadAloud\ReadAloud.exe"

            exe_dir = get_executable_dir()
            self.assertEqual(str(exe_dir), r"C:\Program Files\ReadAloud")

            search_paths = [str(p) for p in get_model_search_paths()]
            self.assertTrue(any("ReadAloud" in p and "models" in p for p in search_paths))
        finally:
            if hasattr(sys, "frozen") and not orig_frozen:
                del sys.frozen
            sys.platform = orig_platform
            sys.executable = orig_executable

    def test_linux_model_search_paths_include_both_casings(self):
        """Ensure Linux checks both ~/.local/share/readaloud/models and ~/.local/share/ReadAloud/models."""
        from unittest.mock import patch

        orig_platform = sys.platform
        try:
            sys.platform = "linux"

            # Case 1: GLib.get_user_data_dir() returns ~/.local/share
            with patch("src.paths.get_user_data_dir", return_value=Path("/tmp/fake_home/.local/share")):
                paths = [str(p) for p in get_model_search_paths()]
                self.assertIn("/tmp/fake_home/.local/share/readaloud/models", paths)
                self.assertIn("/tmp/fake_home/.local/share/ReadAloud/models", paths)

            # Case 2: POSIX fallback returns ~/.local/share/ReadAloud
            with patch("src.paths.get_user_data_dir", return_value=Path("/tmp/fake_home/.local/share/ReadAloud")):
                paths = [str(p) for p in get_model_search_paths()]
                self.assertIn("/tmp/fake_home/.local/share/readaloud/models", paths)
                self.assertIn("/tmp/fake_home/.local/share/ReadAloud/models", paths)

            # Case 3: lowercase ~/.local/share/readaloud returned directly
            with patch("src.paths.get_user_data_dir", return_value=Path("/tmp/fake_home/.local/share/readaloud")):
                paths = [str(p) for p in get_model_search_paths()]
                self.assertIn("/tmp/fake_home/.local/share/readaloud/models", paths)
                self.assertIn("/tmp/fake_home/.local/share/ReadAloud/models", paths)

            # Case 4: ~/readaloud/models and ~/ReadAloud/models both included
            paths = [str(p) for p in get_model_search_paths()]
            self.assertIn(str(Path.home() / "readaloud" / "models"), paths)
            self.assertIn(str(Path.home() / "ReadAloud" / "models"), paths)
        finally:
            sys.platform = orig_platform

    def test_app_data_dir_and_legacy_fallback(self):
        """Ensure native Linux files are scoped under readaloud/ while reading legacy root files."""
        import tempfile
        from unittest.mock import patch

        orig_platform = sys.platform
        try:
            sys.platform = "linux"
            with tempfile.TemporaryDirectory() as td:
                share_dir = Path(td) / ".local" / "share"
                share_dir.mkdir(parents=True)
                legacy_file = share_dir / "settings.json"
                legacy_file.write_text('{"legacy": true}', encoding="utf-8")

                with patch("src.paths.get_user_data_dir", return_value=share_dir):
                    self.assertEqual(get_app_data_dir(), share_dir / "readaloud")
                    self.assertEqual(
                        get_user_data_file_path("settings.json", for_write=True),
                        share_dir / "readaloud" / "settings.json",
                    )
                    # Falls back to legacy ~/.local/share/settings.json when new path doesn't exist
                    self.assertEqual(
                        get_user_data_file_path("settings.json", for_write=False),
                        legacy_file,
                    )
                    # Prefers app-scoped file once written
                    new_file = share_dir / "readaloud" / "settings.json"
                    new_file.parent.mkdir(parents=True)
                    new_file.write_text('{"legacy": false}', encoding="utf-8")
                    self.assertEqual(
                        get_user_data_file_path("settings.json", for_write=False),
                        new_file,
                    )

                # Flatpak data dir stays flat (already sandboxed)
                flatpak_dir = Path(td) / ".var" / "app" / "im.zackarious.ReadAloud" / "data"
                with patch("src.paths.get_user_data_dir", return_value=flatpak_dir):
                    self.assertEqual(get_app_data_dir(), flatpak_dir)
        finally:
            sys.platform = orig_platform

    def test_macos_and_flatpak_model_paths(self):
        """Verify macOS Application Support and Flatpak casing variants are searched."""
        from unittest.mock import patch

        orig_platform = sys.platform
        try:
            sys.platform = "darwin"
            paths = [str(p) for p in get_model_search_paths()]
            self.assertIn(str(Path.home() / "Library" / "Application Support" / "ReadAloud" / "models"), paths)
            self.assertIn(str(Path.home() / "Library" / "Application Support" / "readaloud" / "models"), paths)

            sys.platform = "linux"
            paths = [str(p) for p in get_model_search_paths()]
            fp_base = Path.home() / ".var" / "app" / "im.zackarious.ReadAloud" / "data"
            self.assertIn(str(fp_base / "models"), paths)
            self.assertIn(str(fp_base / "readaloud" / "models"), paths)
            self.assertIn(str(fp_base / "ReadAloud" / "models"), paths)
        finally:
            sys.platform = orig_platform

    def test_voice_manager_case_insensitive_and_special_chars(self):
        """Verify VoiceManager handles uppercase .ONNX, case-insensitive lang code, and [bracket] dirs."""
        import tempfile
        from unittest.mock import patch
        from src.pipervoice import VoiceManager

        with tempfile.TemporaryDirectory(prefix="ra_[models]_") as td:
            model_dir = Path(td)
            (model_dir / "EN_GB-alba-medium.ONNX").write_bytes(b"fake")
            (model_dir / "en_US-amy-low.onnx").write_bytes(b"fake")

            with patch("src.pipervoice.get_model_search_paths", return_value=[model_dir]):
                vm = VoiceManager()
                gb_voices = vm.get_installed_voices("en_gb")
                self.assertEqual(len(gb_voices), 1)
                self.assertEqual(gb_voices[0]["id"], "EN_GB-alba-medium")
                us_voices = vm.get_installed_voices("en_US")
                self.assertEqual(len(us_voices), 1)
                self.assertEqual(us_voices[0]["id"], "en_US-amy-low")

    def test_permission_error_guarded_in_model_search_paths(self):
        """Verify OSError/PermissionError during path probing does not crash get_model_search_paths()."""
        from unittest.mock import patch

        with patch.object(Path, "exists", side_effect=PermissionError("denied")):
            paths = get_model_search_paths()
            self.assertIsInstance(paths, list)
            self.assertTrue(len(paths) > 0)

    def test_reader_find_voice_files_case_insensitive(self):
        """Verify _find_voice_files_in_dir resolves uppercase .ONNX / .ONNX.JSON files."""
        import tempfile
        from src.reader import _find_voice_files_in_dir

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            m = d / "EN_GB-alba-medium.ONNX"
            c = d / "EN_GB-alba-medium.ONNX.JSON"
            m.write_bytes(b"m")
            c.write_bytes(b"c")
            pair = _find_voice_files_in_dir(d, "en_gb-alba-medium")
            self.assertEqual(pair, (m, c))
            self.assertIsNone(_find_voice_files_in_dir(d, "nonexistent-voice"))

    def test_zip_lookup_case_insensitive_and_url_decoded(self):
        """Verify EPUB/DOCX archive lookup handles casing, backslashes, and %20 encoding."""
        from src.document_importer import _build_zip_lookup, _resolve_zip_entry

        namelist = ["Word\\Document.XML", "OEBPS/Chapter 1.xhtml", "META-INF/CONTAINER.XML"]
        lookup = _build_zip_lookup(namelist)
        self.assertEqual(_resolve_zip_entry(lookup, "word/document.xml"), "Word\\Document.XML")
        self.assertEqual(_resolve_zip_entry(lookup, "oebps/chapter%201.xhtml"), "OEBPS/Chapter 1.xhtml")
        self.assertEqual(_resolve_zip_entry(lookup, "META-INF/container.xml"), "META-INF/CONTAINER.XML")

    def test_appimage_launcher_respects_xdg_data_home(self):
        """Verify appimage_launcher.get_data_dir() honors XDG_DATA_HOME when set."""
        import os
        import tempfile
        from unittest.mock import patch
        from build_linux import appimage_launcher

        with tempfile.TemporaryDirectory() as td:
            with patch.dict(os.environ, {"XDG_DATA_HOME": td}):
                data_dir = appimage_launcher.get_data_dir()
                self.assertEqual(data_dir, Path(td) / "readaloud")
                self.assertTrue(data_dir.is_dir())

    def test_sanitize_export_filename_windows_rules(self):
        """Verify trailing dots/spaces, forbidden chars, and DOS reserved names are sanitized."""
        from src.window import ReadAloudWindow

        s = ReadAloudWindow._sanitize_export_filename
        self.assertEqual(s("NOTES.TXT", ".txt"), "NOTES.txt")
        self.assertEqual(s("Hello... ", ".mp3"), "Hello.mp3")
        self.assertEqual(s("CON", ".txt"), "_CON.txt")
        self.assertEqual(s("a/b:c*d?", ".txt"), "abcd.txt")
        self.assertEqual(s("   ", ".txt", fallback="text"), "text.txt")

    def test_relative_xdg_data_home_ignored(self):
        """Per XDG spec, relative XDG_DATA_HOME values must be ignored."""
        import os
        from unittest.mock import patch
        from build_linux import appimage_launcher
        from src.paths import get_espeak_data_dir

        with patch.dict(os.environ, {"XDG_DATA_HOME": "relative/share"}):
            self.assertEqual(appimage_launcher.get_data_dir(), Path.home() / ".local" / "share" / "readaloud")

        with patch.object(Path, "is_file", side_effect=PermissionError("denied")):
            self.assertIsNone(get_resource_bundle_path())
        with patch.object(Path, "is_dir", side_effect=PermissionError("denied")):
            self.assertIsNone(get_espeak_data_dir())

    def test_save_audio_file_virtual_location_raises_value_error(self):
        """Verify save_audio_file() raises a clear ValueError when Gio.File.get_path() returns None."""
        import tempfile
        from unittest.mock import MagicMock
        from src.reader import Reader

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            reader = Reader.__new__(Reader)
            reader.temp_path = tmp_path
            fake_gfile = MagicMock()
            fake_gfile.get_path.return_value = None
            with self.assertRaises(ValueError):
                reader.save_audio_file(fake_gfile)
        finally:
            Path(tmp_path).unlink(missing_ok=True)

    def test_voice_manager_deduplicates_case_variants(self):
        """Verify VoiceManager deduplicates identical voices with different filename casing."""
        import tempfile
        from unittest.mock import patch
        from src.pipervoice import VoiceManager

        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            (Path(d1) / "en_GB-alba-medium.onnx").write_bytes(b"a")
            (Path(d2) / "EN_GB-alba-medium.ONNX").write_bytes(b"b")
            with patch("src.pipervoice.get_model_search_paths", return_value=[Path(d1), Path(d2)]):
                voices = VoiceManager().get_installed_voices("en_gb")
                self.assertEqual(len(voices), 1)

if __name__ == "__main__":
    unittest.main()
