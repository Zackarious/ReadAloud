"""Automated repository drift-guard tests to prevent packaging, asset, and version desync."""

import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestRepoIntegrity(unittest.TestCase):
    def test_models_have_matching_json_sidecars(self):
        models_dir = REPO_ROOT / "models"
        onnx_ids = {p.stem for p in models_dir.glob("*.onnx")}
        json_ids = {p.name[:-len(".onnx.json")] for p in models_dir.glob("*.onnx.json")}
        self.assertEqual(onnx_ids - json_ids, set(), "ONNX models missing .onnx.json sidecar")
        self.assertEqual(json_ids - onnx_ids, set(), ".onnx.json sidecars missing .onnx model")

    def test_models_meson_build_matches_disk(self):
        models_dir = REPO_ROOT / "models"
        disk = {
            p.name for p in models_dir.iterdir()
            if p.is_file() and p.name.endswith((".onnx", ".onnx.json"))
        }
        meson_txt = (models_dir / "meson.build").read_text(encoding="utf-8")
        listed = set(re.findall(r"'([^']+\.onnx(?:\.json)?)'", meson_txt))
        self.assertEqual(disk - listed, set(), "Models on disk missing from models/meson.build")
        self.assertEqual(listed - disk, set(), "Extra entries in models/meson.build not on disk")

    def test_voice_calibration_dicts_match_models(self):
        from src.window import FIXED_VOICE_PITCHES, VOICE_MODEL_SPEEDS

        onnx_ids = {p.stem for p in (REPO_ROOT / "models").glob("*.onnx")}
        self.assertEqual(onnx_ids - set(FIXED_VOICE_PITCHES), set())
        self.assertEqual(set(FIXED_VOICE_PITCHES) - onnx_ids, set())
        self.assertEqual(onnx_ids - set(VOICE_MODEL_SPEEDS), set())
        self.assertEqual(set(VOICE_MODEL_SPEEDS) - onnx_ids, set())

    def test_voice_lookup_is_case_insensitive_and_safe(self):
        from src.window import get_pitch_for_voice, get_speed_for_voice

        self.assertEqual(get_pitch_for_voice("EN_GB-ALBA-MEDIUM.ONNX"), get_pitch_for_voice("en_GB-alba-medium"))
        self.assertEqual(
            get_speed_for_voice("EN_GB-SOUTHERN_ENGLISH_FEMALE-MEDIUM.ONNX", "normal"),
            get_speed_for_voice("en_GB-southern_english_female-medium", "Normal"),
        )
        # Unknown IDs fall back cleanly to defaults
        self.assertEqual(get_pitch_for_voice("en_XX-nonexistent-medium"), 1.0)
        self.assertEqual(get_speed_for_voice("en_XX-nonexistent-medium", "Normal"), 1.0)

    def test_src_meson_build_matches_python_modules(self):
        disk_py = {p.name for p in (REPO_ROOT / "src").glob("*.py")}
        meson_txt = (REPO_ROOT / "src" / "meson.build").read_text(encoding="utf-8")
        listed_py = set(re.findall(r"['\"]([^'\"]+\.py)['\"]", meson_txt))
        self.assertEqual(disk_py - listed_py, set(), "src/*.py missing from src/meson.build")
        self.assertEqual(listed_py - disk_py, set(), "Extra .py listed in src/meson.build")

    def test_gresource_matches_src_assets(self):
        gresource_path = REPO_ROOT / "src" / "readaloud.gresource.xml"
        gresource_txt = gresource_path.read_text(encoding="utf-8")
        referenced = re.findall(r"<file[^>]*>([^<]+)</file>", gresource_txt)
        for rel in referenced:
            self.assertTrue((REPO_ROOT / "src" / rel).is_file(), f"Missing GResource file: src/{rel}")

        for subdir in ("icons", "gtk"):
            dp = REPO_ROOT / "src" / subdir
            if not dp.exists():
                continue
            for f in dp.rglob("*"):
                if f.is_file():
                    rel = f.relative_to(REPO_ROOT / "src").as_posix()
                    self.assertIn(rel, referenced, f"Asset not embedded in gresource: src/{rel}")

        for f in (REPO_ROOT / "src" / "fonts").glob("*.otf"):
            rel = f.relative_to(REPO_ROOT / "src").as_posix()
            self.assertIn(rel, referenced, f"Font not embedded in gresource: src/{rel}")

    def test_no_unused_legacy_parolu_icons(self):
        data_icons = REPO_ROOT / "data" / "icons"
        leftovers = list(data_icons.rglob("*Parolu*"))
        self.assertEqual(leftovers, [], f"Unused legacy Parolu icons found: {leftovers}")

    def test_version_parity_across_core_files(self):
        meson_txt = (REPO_ROOT / "meson.build").read_text(encoding="utf-8")
        match = re.search(r"version\s*:\s*'([^']+)'", meson_txt)
        self.assertIsNotNone(match)
        expected = match.group(1)

        patterns = [
            (REPO_ROOT / "build_linux" / "appimage_launcher.py", r'VERSION\s*=\s*"([^"]+)"'),
            (REPO_ROOT / "build_linux" / "build_deb.sh", r'VERSION="([^"]+)"'),
            (REPO_ROOT / "build_windows" / "installer.iss", r'#define\s+MyAppVersion\s+"([^"]+)"'),
            (REPO_ROOT / "build_windows" / "build_arm64_portable.py", r'VERSION\s*=\s*"([^"]+)"'),
            (REPO_ROOT / "build_macos" / "build_macos.sh", r'VERSION="([^"]+)"'),
            (REPO_ROOT / "src" / "software_updater.py", r'DEFAULT_CURRENT_VERSION\s*=\s*"([^"]+)"'),
            (REPO_ROOT / "src" / "voice_downloader.py", r'DEFAULT_VERSION\s*=\s*"([^"]+)"'),
            (REPO_ROOT / "src" / "wikipedia_importer.py", r'ReadAloud/(\d+(?:\.\d+)+)'),
            (REPO_ROOT / "build_linux" / "debian" / "control", r'^Version:\s*(\S+)'),
            (REPO_ROOT / "data" / "im.zackarious.ReadAloud.metainfo.xml.in", r'<release\s+version="([^"]+)"'),
            (REPO_ROOT / "build_windows" / "win_entrypoint.py", r'app_main\("([^"]+)"\)'),
            (REPO_ROOT / "build_linux" / "build_appimage_launcher.sh", r'VERSION="([^"]+)"'),
            (REPO_ROOT / "build_linux" / "build_appimage.sh", r'VERSION="([^"]+)"'),
            (REPO_ROOT / "build_flatpak" / "im.zackarious.ReadAloud.yaml", r'tag:\s*v(\d+\.\d+\.\d+)'),
            (REPO_ROOT / "im.zackarious.ReadAloud.yaml", r'tag:\s*v(\d+\.\d+\.\d+)'),
            (REPO_ROOT / "README.md", r'ReadAloud-(\d+\.\d+\.\d+)-Windows-Setup-x64\.exe'),
        ]
        for path, pat in patterns:
            txt = path.read_text(encoding="utf-8")
            m = re.search(pat, txt, re.M)
            self.assertIsNotNone(m, f"Version pattern not found in {path}")
            self.assertEqual(m.group(1), expected, f"Version drift in {path}: {m.group(1)} != {expected}")

    def test_ci_release_workflows_do_not_hardcode_version(self):
        for wf_name in ("build-deb.yml", "build-windows.yml", "build-appimage.yml", "build-macos.yml", "build-windows-arm64.yml"):
            txt = (REPO_ROOT / ".github" / "workflows" / wf_name).read_text(encoding="utf-8")
            self.assertIsNone(
                re.search(r"readaloud_\d+\.\d+\.\d+|ReadAloud-\d+\.\d+\.\d+", txt),
                f"Hardcoded release version found in .github/workflows/{wf_name}",
            )

    def test_pyinstaller_spec_lists_all_src_modules(self):
        spec_txt = (REPO_ROOT / "build_windows" / "ReadAloud.spec").read_text(encoding="utf-8")
        hidden = set(re.findall(r"['\"]src\.([a-zA-Z0-9_]+)['\"]", spec_txt))
        src_modules = {p.stem for p in (REPO_ROOT / "src").glob("*.py") if p.name != "__init__.py"}
        self.assertEqual(src_modules - hidden, set(), "src/*.py modules missing from ReadAloud.spec hiddenimports")

    def test_macos_launcher_uses_dynamic_version(self):
        txt = (REPO_ROOT / "build_macos" / "build_macos.sh").read_text(encoding="utf-8")
        self.assertNotRegex(txt, r"-m src\.main\s+\d+\.\d+\.\d+")

    def test_installer_iss_output_filename_uses_macro(self):
        txt = (REPO_ROOT / "build_windows" / "installer.iss").read_text(encoding="utf-8")
        self.assertIn("OutputBaseFilename=ReadAloud-{#MyAppVersion}-Windows-Setup-x64", txt)


if __name__ == "__main__":
    unittest.main()
