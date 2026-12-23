import io
import json
import os
import stat
import tempfile
import threading
import unittest
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import MagicMock, patch

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
from gi.repository import Adw, Gio, Gtk

_res_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "readaloud.gresource"))
if os.path.exists(_res_path):
    try:
        Gio.Resource.load(_res_path)._register()
    except Exception:
        pass

from src.main import ReadAloudApplication
from src.software_updater import (
    ReleaseAsset,
    ReleaseInfo,
    SoftwareUpdateDialog,
    build_formatted_release_notes_widget,
    build_upgrade_profile,
    clean_version_string,
    create_app_icon_image,
    download_release_asset,
    fetch_latest_github_release,
    format_byte_size,
    is_newer_version,
    markdown_inline_to_pango_markup,
    parse_version_tuple,
)


class _FakeHttpResponse:
    def __init__(self, body: bytes, url: str = "", headers: dict | None = None):
        self._buf = io.BytesIO(body)
        self.url = url
        self.headers = headers or {}

    def read(self, n: int = -1) -> bytes:
        return self._buf.read(n)

    def geturl(self) -> str:
        return self.url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestSoftwareUpdater(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Adw.init()

    def test_version_parsing_and_comparison(self):
        self.assertEqual(parse_version_tuple("v1.9.7"), (1, 9, 7))
        self.assertEqual(parse_version_tuple("Version 1.9.7 - (23 December 2026)"), (1, 9, 7))
        self.assertEqual(clean_version_string("v1.9.7"), "1.9.7")

        self.assertTrue(is_newer_version("1.9.7", "1.9.6"))
        self.assertTrue(is_newer_version("1.9.8", "1.9.7"))
        self.assertTrue(is_newer_version("v2.0.0", "1.9.7"))
        self.assertFalse(is_newer_version("1.9.7", "1.9.7"))
        self.assertFalse(is_newer_version("1.9.6", "1.9.7"))

    def test_format_byte_size(self):
        self.assertEqual(format_byte_size(0), "")
        self.assertEqual(format_byte_size(512), "512 B")
        self.assertEqual(format_byte_size(2048), "2 KB")
        self.assertEqual(format_byte_size(5 * 1024 * 1024), "5.0 MB")
        self.assertEqual(format_byte_size(2 * 1024 ** 3), "2.00 GB")

    def test_windows_x64_installer_vs_portable_upgrade_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe_dir = Path(tmp)
            # 1. Portable x64 (frozen, no unins000.exe)
            prof_port = build_upgrade_profile(
                "1.8.22",
                sys_platform="win32",
                machine="AMD64",
                env={},
                frozen=True,
                exe_dir=exe_dir,
            )
            self.assertEqual(prof_port.profile_id, "windows_x64_portable")
            self.assertTrue(prof_port.options[0].recommended)
            self.assertEqual(prof_port.options[0].option_id, "windows_x64_portable")
            self.assertIn("ReadAloud-1.8.22-Windows-Portable-x64.7z.001", prof_port.options[0].assets[0].name)

            # 2. Installed Setup x64 (unins000.exe present)
            (exe_dir / "unins000.exe").write_bytes(b"MZ")
            prof_inst = build_upgrade_profile(
                "1.8.22",
                sys_platform="win32",
                machine="AMD64",
                env={},
                frozen=True,
                exe_dir=exe_dir,
            )
            self.assertEqual(prof_inst.profile_id, "windows_x64_installer")
            self.assertTrue(prof_inst.options[0].recommended)
            self.assertEqual(prof_inst.options[0].option_id, "windows_x64_installer")
            self.assertEqual(prof_inst.options[0].assets[0].name, "ReadAloud-1.8.22-Windows-Setup-x64.exe")

    def test_updater_discovers_extra_slices_and_deb_voice_packs(self):
        assets = [
            ReleaseAsset("ReadAloud-1.9.7-linux-x86_64.AppImage", "https://x/launcher", 100),
            ReleaseAsset("ReadAloud-1.9.7-linux-x86_64.AppImage.001", "https://x/s1", 100),
            ReleaseAsset("ReadAloud-1.9.7-linux-x86_64.AppImage.002", "https://x/s2", 100),
            ReleaseAsset("ReadAloud-1.9.7-linux-x86_64.AppImage.003", "https://x/s3", 100),
            ReleaseAsset("readaloud_1.9.7_amd64.deb", "https://x/deb", 100),
            ReleaseAsset("ReadAloud-1.9.7-voices-en_GB.tar.gz", "https://x/gb", 100),
            ReleaseAsset("ReadAloud-1.9.7-voices-en_US-part1.tar.gz", "https://x/us1", 100),
        ]
        prof = build_upgrade_profile(
            "1.9.7",
            release_assets=assets,
            sys_platform="linux",
            machine="x86_64",
            env={},
            debian_version_exists=True,
            flatpak_info_exists=False,
        )
        by_id = {opt.option_id: opt for opt in prof.options}
        appimage_names = [a.name for a in by_id["linux_appimage"].assets]
        self.assertIn("ReadAloud-1.9.7-linux-x86_64.AppImage.003", appimage_names)
        deb_names = [a.name for a in by_id["linux_deb"].assets]
        self.assertEqual(
            deb_names,
            [
                "readaloud_1.9.7_amd64.deb",
                "ReadAloud-1.9.7-voices-en_GB.tar.gz",
                "ReadAloud-1.9.7-voices-en_US-part1.tar.gz",
            ],
        )

    def test_download_release_asset_sanitizes_filename(self):
        import io
        from src.software_updater import download_release_asset

        class _Resp:
            def __init__(self):
                self._bio = io.BytesIO(b"abc")
                self.headers = {"Content-Length": "3"}
            def read(self, n=-1):
                return self._bio.read(n)
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "dl"
            asset = ReleaseAsset("../../evil.deb", "https://example.invalid/evil.deb", 3)
            with patch("urllib.request.urlopen", return_value=_Resp()):
                out = download_release_asset(asset, dest_dir=dest)
            self.assertEqual(out.parent, dest)
            self.assertEqual(out.name, "evil.deb")
            self.assertFalse((Path(tmp).parent / "evil.deb").exists())

    def test_windows_arm64_upgrade_path(self):
        prof = build_upgrade_profile(
            "1.8.22",
            sys_platform="win32",
            machine="ARM64",
            env={"PROCESSOR_ARCHITECTURE": "ARM64"},
            frozen=True,
            exe_dir=Path("/tmp"),
        )
        self.assertEqual(prof.profile_id, "windows_arm64_portable")
        self.assertTrue(prof.options[0].recommended)
        self.assertEqual(prof.options[0].assets[0].name, "ReadAloud-1.8.22-windows-arm64-portable.zip.001")

    def test_linux_appimage_deb_flatpak_and_generic_upgrade_paths(self):
        # 1. AppImage
        prof_appimg = build_upgrade_profile(
            "1.8.22",
            sys_platform="linux",
            machine="x86_64",
            env={"APPIMAGE": "/home/user/ReadAloud.AppImage"},
            debian_version_exists=True,
            flatpak_info_exists=False,
        )
        self.assertEqual(prof_appimg.profile_id, "linux_appimage")
        self.assertEqual(prof_appimg.options[0].option_id, "linux_appimage")
        self.assertIn("chmod +x", prof_appimg.options[0].cli_command)

        # 2. Debian / Ubuntu (.deb)
        prof_deb = build_upgrade_profile(
            "1.8.22",
            sys_platform="linux",
            machine="x86_64",
            env={},
            debian_version_exists=True,
            flatpak_info_exists=False,
        )
        self.assertEqual(prof_deb.profile_id, "linux_deb")
        self.assertEqual(prof_deb.options[0].option_id, "linux_deb")
        self.assertEqual(prof_deb.options[0].assets[0].name, "readaloud_1.8.22_amd64.deb")
        self.assertIn("sudo apt install", prof_deb.options[0].cli_command)
        self.assertEqual(prof_deb.options[1].option_id, "linux_appimage")

        # 3. Flatpak
        prof_fp = build_upgrade_profile(
            "1.8.22",
            sys_platform="linux",
            machine="x86_64",
            env={"FLATPAK_ID": "im.zackarious.ReadAloud"},
            debian_version_exists=False,
            flatpak_info_exists=True,
        )
        self.assertEqual(prof_fp.profile_id, "linux_flatpak")
        self.assertEqual(prof_fp.options[0].cli_command, "flatpak update im.zackarious.ReadAloud")

        # 4. Generic x86_64 Linux (e.g. Fedora / Arch)
        prof_gen = build_upgrade_profile(
            "1.8.22",
            sys_platform="linux",
            machine="x86_64",
            env={},
            debian_version_exists=False,
            flatpak_info_exists=False,
        )
        self.assertEqual(prof_gen.profile_id, "linux_generic")
        self.assertEqual(prof_gen.options[0].option_id, "linux_appimage")

    def test_macos_universal_upgrade_path(self):
        prof = build_upgrade_profile(
            "1.8.22",
            sys_platform="darwin",
            machine="arm64",
            env={},
        )
        self.assertEqual(prof.profile_id, "macos_universal")
        self.assertEqual(prof.options[0].assets[0].name, "ReadAloud-1.8.22-macos-universal.zip.001")
        self.assertIn("/Applications/", prof.options[0].cli_command)

    def test_fetch_latest_github_release_api_and_ratelimit_fallback(self):
        payload = {
            "tag_name": "v1.8.22",
            "name": "ReadAloud v1.8.22",
            "published_at": "2026-12-03T10:00:00Z",
            "html_url": "https://github.com/Zackarious/ReadAloud/releases/tag/v1.8.22",
            "body": "### Added\n* Faster synthesis",
            "assets": [
                {
                    "name": "ReadAloud-1.8.22-linux-x86_64.AppImage",
                    "browser_download_url": "https://github.com/Zackarious/ReadAloud/releases/download/v1.8.22/ReadAloud-1.8.22-linux-x86_64.AppImage",
                    "size": 1002000,
                }
            ],
        }
        rel = fetch_latest_github_release(
            current_version="1.9.7",
            opener=lambda _req, timeout=10.0: _FakeHttpResponse(json.dumps(payload).encode("utf-8")),
        )
        self.assertEqual(rel.version, "1.8.22")
        self.assertEqual(rel.published_at, "2026-12-03")
        self.assertEqual(len(rel.assets), 1)
        self.assertEqual(rel.assets[0].size_bytes, 1002000)

        # Simulate GitHub API 403 rate limit -> HTML redirect fallback
        calls = [0]

        def rate_limited_opener(req, timeout=10.0):
            calls[0] += 1
            if calls[0] == 1:
                raise urllib.error.HTTPError(req.full_url, 403, "Rate limit exceeded", {}, None)
            return _FakeHttpResponse(
                b"<html></html>",
                url="https://github.com/Zackarious/ReadAloud/releases/tag/v1.9.2",
            )

        rel_fb = fetch_latest_github_release(current_version="1.9.7", opener=rate_limited_opener)
        self.assertEqual(rel_fb.version, "1.9.2")
        self.assertEqual(rel_fb.tag_name, "v1.9.2")

    def test_download_release_asset_sets_executable_on_appimage(self):
        asset = ReleaseAsset(
            name="ReadAloud-1.8.22-linux-x86_64.AppImage",
            download_url="https://example.invalid/ReadAloud.AppImage",
            size_bytes=12,
        )
        progress_events = []
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch(
                "urllib.request.urlopen",
                return_value=_FakeHttpResponse(b"appimage-bin", headers={"Content-Length": "12"}),
            ):
                saved = download_release_asset(
                    asset,
                    dest_dir=Path(tmpdir),
                    on_progress=lambda d, t, s: progress_events.append((d, t)),
                )
            self.assertTrue(saved.is_file())
            self.assertEqual(saved.read_bytes(), b"appimage-bin")
            self.assertGreater(len(progress_events), 0)
            if os.name != "nt":
                self.assertTrue(bool(saved.stat().st_mode & stat.S_IXUSR))

    def test_software_update_dialog_and_menu_integration(self):
        app = ReadAloudApplication()
        self.assertIsNotNone(app.lookup_action("check-updates"))

        # Verify menu XML includes app.check-updates
        ui_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src", "window.ui"))
        root = ET.parse(ui_path).getroot()
        actions = [el.text for el in root.findall(".//menu[@id='primary_menu']//attribute[@name='action']")]
        self.assertIn("app.check-updates", actions)

        # Verify dialog renders both up-to-date and update-available states cleanly
        dlg = SoftwareUpdateDialog(current_version="1.9.7")
        try:
            rel_same = ReleaseInfo(
                version="1.9.7",
                tag_name="v1.9.7",
                title="ReadAloud v1.9.7",
                published_at="2026-12-23",
                html_url="https://github.com/Zackarious/ReadAloud/releases/tag/v1.9.7",
                body="Current release notes",
                assets=[],
            )
            dlg._render_release_result(rel_same)
            self.assertIsNotNone(dlg.body_box.get_first_child())

            rel_newer = ReleaseInfo(
                version="1.9.2",
                tag_name="v1.9.2",
                title="ReadAloud v1.9.2",
                published_at="2026-12-10",
                html_url="https://github.com/Zackarious/ReadAloud/releases/tag/v1.9.2",
                body="New release notes",
                assets=[],
            )
            dlg._render_release_result(rel_newer)
            self.assertIsNotNone(dlg.body_box.get_first_child())
        finally:
            dlg.close()

    def test_app_icon_uses_embedded_paintable_never_missing_icon(self):
        img = create_app_icon_image(72)
        self.assertIsInstance(img, Gtk.Image)
        self.assertEqual(img.get_storage_type(), Gtk.ImageType.PAINTABLE)
        paintable = img.get_paintable()
        self.assertIsNotNone(paintable)
        self.assertGreater(paintable.get_intrinsic_width(), 0)

    def test_markdown_release_notes_formatting_eliminates_raw_stars_and_hashes(self):
        sample_md = (
            "Version 1.8.21 introduces an in-process native Libadwaita setup.\n\n"
            "### 🗑️ Features and Fixes Removed\n"
            "* **Zenity External Subprocess CLI Downloader**: Removed invocation in `build_linux/appimage_launcher.py`.\n"
            "  * *Reason*: Unhandled stdin close events caused fatal `BrokenPipeError: [Errno 32]` crashes with `*wildcards*` and `<tags>`.\n"
        )
        inline = markdown_inline_to_pango_markup(
            "**Zenity Downloader**: *Reason* in `a*b <c>`"
        )
        self.assertIn("<b>Zenity Downloader</b>", inline)
        self.assertIn("<i>Reason</i>", inline)
        self.assertIn("<tt>a*b &lt;c&gt;</tt>", inline)
        self.assertNotIn("**", inline)

        widget = build_formatted_release_notes_widget(sample_md)
        visible_texts = []

        def _collect_labels(w):
            if isinstance(w, Gtk.Label):
                visible_texts.append(w.get_text())
            child = w.get_first_child()
            while child is not None:
                _collect_labels(child)
                child = child.get_next_sibling()

        _collect_labels(widget)
        joined = "\n".join(visible_texts)
        self.assertNotIn("###", joined)
        self.assertNotIn("**Zenity", joined)
        self.assertNotIn("*Reason*", joined)
        self.assertIn("🗑️ Features and Fixes Removed", joined)
        self.assertIn("Zenity External Subprocess CLI Downloader:", joined)
        self.assertIn("Reason:", joined)
        self.assertIn("•", visible_texts)
        self.assertIn("◦", visible_texts)


if __name__ == "__main__":
    unittest.main()
