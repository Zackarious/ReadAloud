"""Unit tests for Option C voice pack builder and on-demand voice downloader."""

import io
import pathlib
import sys
import tarfile
import tempfile
import threading
import unittest
from unittest.mock import patch

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(REPO_ROOT / "build_linux") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "build_linux"))

import build_voice_packs
from src import voice_downloader


class TestBuildVoicePacks(unittest.TestCase):
    def test_partition_balanced_splits_oversized_locale(self):
        items = [
            (700, [pathlib.Path("a.onnx")]),
            (600, [pathlib.Path("b.onnx")]),
            (500, [pathlib.Path("c.onnx")]),
            (400, [pathlib.Path("d.onnx")]),
        ]
        bins = build_voice_packs.partition_balanced(items, max_pack_bytes=1200)
        self.assertEqual(len(bins), 2)
        flat = [p[0].name for b in bins for p in b]
        self.assertEqual(sorted(flat), ["a.onnx", "b.onnx", "c.onnx", "d.onnx"])

    def test_build_voice_packs_creates_grouped_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            models_dir = tmp_path / "models"
            out_dir = tmp_path / "dist"
            models_dir.mkdir()
            (models_dir / "en_GB-alba-medium.onnx").write_bytes(b"A" * 100)
            (models_dir / "en_GB-alba-medium.onnx.json").write_text("{}", encoding="utf-8")
            (models_dir / "en_US-amy-medium.onnx").write_bytes(b"B" * 200)
            (models_dir / "en_US-amy-medium.onnx.json").write_text("{}", encoding="utf-8")
            (models_dir / "en_US-joe-medium.onnx").write_bytes(b"C" * 200)
            (models_dir / "en_US-joe-medium.onnx.json").write_text("{}", encoding="utf-8")

            created = build_voice_packs.build_voice_packs(
                models_dir, out_dir, version="1.9.7", max_pack_bytes=250
            )
            names = sorted(p.name for p in created)
            self.assertEqual(
                names,
                [
                    "ReadAloud-1.9.7-voices-en_GB.tar.gz",
                    "ReadAloud-1.9.7-voices-en_US-part1.tar.gz",
                    "ReadAloud-1.9.7-voices-en_US-part2.tar.gz",
                ],
            )

    def test_build_voice_packs_rejects_missing_sidecar_and_empty_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            empty_dir = tmp_path / "empty"
            out_dir = tmp_path / "dist"
            empty_dir.mkdir()
            with self.assertRaises(ValueError):
                build_voice_packs.build_voice_packs(empty_dir, out_dir, version="1.9.7")

            (empty_dir / "en_GB-orphan-medium.onnx").write_bytes(b"X" * 10)
            with self.assertRaises(ValueError):
                build_voice_packs.build_voice_packs(empty_dir, out_dir, version="1.9.7")


class TestVoiceDownloader(unittest.TestCase):
    def test_parse_voice_pack_assets_filters_and_sorts(self):
        raw = [
            {"name": "readaloud_1.9.7_amd64.deb", "browser_download_url": "https://x/deb", "size": 10},
            {"name": "ReadAloud-1.9.7-voices-en_US-part2.tar.gz", "browser_download_url": "https://x/us2", "size": 200},
            {"name": "ReadAloud-1.9.7-voices-en_GB.tar.gz", "browser_download_url": "https://x/gb", "size": 100},
            {"name": "ReadAloud-1.9.7-voices-en_US-part1.tar.gz", "browser_download_url": "https://x/us1", "size": 190},
        ]
        parsed = voice_downloader._parse_voice_pack_assets(raw)
        self.assertEqual(
            [p.name for p in parsed],
            [
                "ReadAloud-1.9.7-voices-en_GB.tar.gz",
                "ReadAloud-1.9.7-voices-en_US-part1.tar.gz",
                "ReadAloud-1.9.7-voices-en_US-part2.tar.gz",
            ],
        )
        self.assertEqual(parsed[0].label, "English (UK)")
        self.assertEqual(parsed[1].label, "English (US) — Part 1")

    def test_safe_extract_blocks_traversal_and_non_voice_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            archive = tmp_path / "voices.tar.gz"
            dest = tmp_path / "models"

            with tarfile.open(archive, "w:gz") as tf:
                good = b"onnx-data"
                info = tarfile.TarInfo(name="../../evil/en_GB-test-medium.onnx")
                info.size = len(good)
                tf.addfile(info, io.BytesIO(good))

                bad_ext = b"#!/bin/sh"
                info2 = tarfile.TarInfo(name="pwn.sh")
                info2.size = len(bad_ext)
                tf.addfile(info2, io.BytesIO(bad_ext))

                meta = b"{}"
                info3 = tarfile.TarInfo(name="subdir/en_GB-test-medium.onnx.json")
                info3.size = len(meta)
                tf.addfile(info3, io.BytesIO(meta))

                link = tarfile.TarInfo(name="link.onnx")
                link.type = tarfile.SYMTYPE
                link.linkname = "/etc/passwd"
                tf.addfile(link)

            extracted = voice_downloader.safe_extract_voice_archive(archive, dest)
            self.assertEqual(
                sorted(p.name for p in extracted),
                ["en_GB-test-medium.onnx", "en_GB-test-medium.onnx.json"],
            )
            self.assertFalse((dest / "pwn.sh").exists())
            self.assertFalse((dest / "link.onnx").exists())
            self.assertFalse((tmp_path / "evil").exists())

    def test_download_and_install_packs_streams_and_extracts(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            dest = tmp_path / "models"

            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tf:
                payload = b"hello-onnx"
                info = tarfile.TarInfo(name="en_GB-alba-medium.onnx")
                info.size = len(payload)
                tf.addfile(info, io.BytesIO(payload))
                meta = b'{"audio": {"sample_rate": 22050}}'
                info_j = tarfile.TarInfo(name="en_GB-alba-medium.onnx.json")
                info_j.size = len(meta)
                tf.addfile(info_j, io.BytesIO(meta))
            archive_bytes = buf.getvalue()

            class _FakeResp:
                status = 200
                def __init__(self, data):
                    self._bio = io.BytesIO(data)
                def read(self, n=-1):
                    return self._bio.read(n)
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    return False

            pack = voice_downloader.VoicePackAsset(
                name="ReadAloud-1.9.7-voices-en_GB.tar.gz",
                download_url="https://example.invalid/voices.tar.gz",
                size_bytes=len(archive_bytes),
                locale="en_GB",
            )
            events = []
            with patch("urllib.request.urlopen", return_value=_FakeResp(archive_bytes)):
                installed = voice_downloader.download_and_install_packs(
                    [pack],
                    dest_dir=dest,
                    progress_cb=lambda m, f, d: events.append((m, f, d)),
                    cancel_event=threading.Event(),
                )
            self.assertEqual(
                sorted(p.name for p in installed),
                ["en_GB-alba-medium.onnx", "en_GB-alba-medium.onnx.json"],
            )
            self.assertTrue((dest / "en_GB-alba-medium.onnx").is_file())
            self.assertTrue(any(f == 1.0 for _, f, _ in events))

    def test_download_recovers_from_http_416_stale_partial(self):
        import urllib.error

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            dest = tmp_path / "models"
            dl_dir = dest / ".downloads"
            dl_dir.mkdir(parents=True)

            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tf:
                payload = b"fresh-onnx"
                info = tarfile.TarInfo(name="en_GB-alba-medium.onnx")
                info.size = len(payload)
                tf.addfile(info, io.BytesIO(payload))
            archive_bytes = buf.getvalue()

            pack = voice_downloader.VoicePackAsset(
                name="ReadAloud-1.9.7-voices-en_GB.tar.gz",
                download_url="https://example.invalid/voices.tar.gz",
                size_bytes=len(archive_bytes),
                locale="en_GB",
            )
            # Oversized stale partial triggers 416 -> delete & retry cleanly without Range
            (dl_dir / f"{pack.name}.tmp").write_bytes(b"X" * (len(archive_bytes) + 50))

            class _FakeResp:
                status = 200
                def __init__(self, data):
                    self._bio = io.BytesIO(data)
                def read(self, n=-1):
                    return self._bio.read(n)
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    return False

            calls = []
            def _fake_urlopen(req, timeout=30):
                calls.append(req.get_header("Range"))
                if len(calls) == 1:
                    raise urllib.error.HTTPError(req.full_url, 416, "Range Not Satisfiable", {}, None)
                return _FakeResp(archive_bytes)

            with patch("urllib.request.urlopen", side_effect=_fake_urlopen):
                installed = voice_downloader.download_and_install_packs(
                    [pack],
                    dest_dir=dest,
                    cancel_event=threading.Event(),
                )
            self.assertEqual(len(calls), 2)
            self.assertIsNotNone(calls[0])
            self.assertIsNone(calls[1])
            self.assertEqual([p.name for p in installed], ["en_GB-alba-medium.onnx"])

    def test_corrupt_archive_is_deleted_on_extraction_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = pathlib.Path(tmp)
            dest = tmp_path / "models"
            bad_bytes = b"not-a-valid-gzip-tarball"
            pack = voice_downloader.VoicePackAsset(
                name="ReadAloud-1.9.7-voices-en_GB.tar.gz",
                download_url="https://example.invalid/bad.tar.gz",
                size_bytes=len(bad_bytes),
                locale="en_GB",
            )

            class _FakeResp:
                status = 200
                def __init__(self, data):
                    self._bio = io.BytesIO(data)
                def read(self, n=-1):
                    return self._bio.read(n)
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    return False

            with patch("urllib.request.urlopen", return_value=_FakeResp(bad_bytes)):
                with self.assertRaises(RuntimeError):
                    voice_downloader.download_and_install_packs(
                        [pack], dest_dir=dest, cancel_event=threading.Event()
                    )
            self.assertFalse((dest / ".downloads" / f"{pack.name}.tmp").exists())


if __name__ == "__main__":
    unittest.main()
