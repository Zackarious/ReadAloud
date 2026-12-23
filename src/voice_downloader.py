# voice_downloader.py
#
# Copyright 2026 zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""On-demand offline Piper voice pack downloader for lightweight installs (.deb)."""

from __future__ import annotations

from dataclasses import dataclass
import gettext
import json
import os
import pathlib
import re
import tarfile
import threading
import time
import urllib.error
import urllib.request
import zlib
from typing import Callable

from .paths import get_app_data_dir

_ = gettext.gettext

GITHUB_REPO = "Zackarious/ReadAloud"
DEFAULT_VERSION = "1.9.7"
_VOICE_PACK_RE = re.compile(
    r"^ReadAloud-(?P<version>[\d.]+)-voices-(?P<locale>[A-Za-z0-9_]+)(?:-part(?P<part>\d+))?\.tar\.gz$"
)


@dataclass
class VoicePackAsset:
    name: str
    download_url: str
    size_bytes: int
    locale: str
    part: int | None = None

    @property
    def label(self) -> str:
        locale_names = {
            "en_GB": "English (UK)",
            "en_US": "English (US)",
        }
        base = locale_names.get(self.locale, self.locale.replace("_", " "))
        if self.part is not None:
            return f"{base} — Part {self.part}"
        return base


def _format_size(num_bytes: int) -> str:
    if num_bytes <= 0:
        return "unknown size"
    if num_bytes >= 1024**3:
        return f"{num_bytes / (1024**3):.2f} GB"
    return f"{num_bytes / (1024**2):.0f} MB"


def fetch_voice_pack_assets(
    version: str = DEFAULT_VERSION,
    timeout: int = 15,
) -> list[VoicePackAsset]:
    """Query GitHub Releases for ReadAloud voice pack archives.

    Checks the exact tag v{version} first, falling back to /releases/latest.
    """
    clean_ver = re.search(r"(\d+(?:\.\d+)+)", str(version or DEFAULT_VERSION))
    ver_tag = f"v{clean_ver.group(1)}" if clean_ver else f"v{DEFAULT_VERSION}"
    urls = [
        f"https://api.github.com/repos/{GITHUB_REPO}/releases/tags/{ver_tag}",
        f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
    ]
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"ReadAloud/{DEFAULT_VERSION}",
    }
    last_error: Exception | None = None
    for url in urls:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last_error = exc
            continue
        assets = _parse_voice_pack_assets(data.get("assets", []))
        if assets:
            return assets
    if last_error is not None:
        raise last_error
    return []


def _parse_voice_pack_assets(raw_assets: list[dict]) -> list[VoicePackAsset]:
    """Filter GitHub Release asset dicts down to sorted VoicePackAsset objects."""
    parsed: list[VoicePackAsset] = []
    for item in raw_assets or []:
        name = str(item.get("name") or "")
        match = _VOICE_PACK_RE.match(name)
        if not match:
            continue
        url = str(item.get("browser_download_url") or "")
        if not url:
            continue
        part_str = match.group("part")
        parsed.append(
            VoicePackAsset(
                name=name,
                download_url=url,
                size_bytes=int(item.get("size") or 0),
                locale=match.group("locale"),
                part=int(part_str) if part_str else None,
            )
        )
    parsed.sort(key=lambda a: (a.locale, a.part or 0, a.name))
    return parsed


def safe_extract_voice_archive(
    archive_path: pathlib.Path,
    dest_dir: pathlib.Path,
) -> list[pathlib.Path]:
    """Safely extract only flat .onnx and .onnx.json voice files into dest_dir.

    Blocks path traversal (zip-slip/tar-slip), symlinks, and non-voice entries.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[pathlib.Path] = []
    resolved_dest = dest_dir.resolve()

    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            member_name = pathlib.PurePosixPath(member.name.replace("\\", "/")).name
            if not member_name or member_name in (".", ".."):
                continue
            lower_name = member_name.lower()
            if not (lower_name.endswith(".onnx") or lower_name.endswith(".onnx.json")):
                continue
            target = (resolved_dest / member_name).resolve()
            if target.parent != resolved_dest:
                continue
            src_fh = tf.extractfile(member)
            if src_fh is None:
                continue
            tmp_target = resolved_dest / f".{member_name}.tmp"
            try:
                with src_fh, tmp_target.open("wb") as out_fh:
                    while True:
                        chunk = src_fh.read(1024 * 1024)
                        if not chunk:
                            break
                        out_fh.write(chunk)
                os.replace(tmp_target, target)
                extracted.append(target)
            finally:
                if tmp_target.exists():
                    try:
                        tmp_target.unlink()
                    except OSError:
                        pass
    return extracted


def download_and_install_packs(
    packs: list[VoicePackAsset],
    dest_dir: pathlib.Path | None = None,
    progress_cb: Callable[[str, float, str], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> list[pathlib.Path]:
    """Download each VoicePackAsset to a temp file and safely extract into dest_dir."""
    models_dir = dest_dir if dest_dir is not None else (get_app_data_dir() / "models")
    models_dir.mkdir(parents=True, exist_ok=True)
    dl_dir = models_dir / ".downloads"
    dl_dir.mkdir(parents=True, exist_ok=True)

    installed: list[pathlib.Path] = []
    total_all = sum(max(0, p.size_bytes) for p in packs) or 1
    completed_bytes = 0

    try:
        for idx, pack in enumerate(packs, start=1):
            if cancel_event and cancel_event.is_set():
                break
            tmp_archive = dl_dir / f"{pack.name}.tmp"
            resume_pos = tmp_archive.stat().st_size if tmp_archive.exists() else 0
            headers = {"User-Agent": f"ReadAloud/{DEFAULT_VERSION}"}
            if resume_pos > 0:
                headers["Range"] = f"bytes={resume_pos}-"

            req = urllib.request.Request(pack.download_url, headers=headers)
            start_time = time.monotonic()
            downloaded_this_session = 0
            skip_download = False

            try:
                resp_ctx = urllib.request.urlopen(req, timeout=30)
            except urllib.error.HTTPError as http_err:
                if http_err.code == 416 and resume_pos > 0:
                    if pack.size_bytes > 0 and resume_pos == pack.size_bytes:
                        skip_download = True
                        pack_done = resume_pos
                        resp_ctx = None
                    else:
                        # Stale/oversized partial file: discard and retry once cleanly without Range
                        tmp_archive.unlink(missing_ok=True)
                        resume_pos = 0
                        retry_req = urllib.request.Request(
                            pack.download_url,
                            headers={"User-Agent": f"ReadAloud/{DEFAULT_VERSION}"},
                        )
                        resp_ctx = urllib.request.urlopen(retry_req, timeout=30)
                else:
                    raise

            if not skip_download and resp_ctx is not None:
                with resp_ctx as resp:
                    status = getattr(resp, "status", 200)
                    if status == 206 and resume_pos > 0:
                        mode = "ab"
                        pack_done = resume_pos
                    else:
                        mode = "wb"
                        resume_pos = 0
                        pack_done = 0

                    with tmp_archive.open(mode) as out:
                        while True:
                            if cancel_event and cancel_event.is_set():
                                return installed
                            chunk = resp.read(512 * 1024)
                            if not chunk:
                                break
                            out.write(chunk)
                            pack_done += len(chunk)
                            downloaded_this_session += len(chunk)
                            elapsed = max(0.001, time.monotonic() - start_time)
                            speed_mbs = (downloaded_this_session / (1024 * 1024)) / elapsed
                            overall_frac = min(0.95, (completed_bytes + pack_done) / total_all)
                            if progress_cb:
                                progress_cb(
                                    f"Downloading {pack.label} ({idx}/{len(packs)})…",
                                    overall_frac,
                                    f"{_format_size(pack_done)} / {_format_size(pack.size_bytes)} • {speed_mbs:.1f} MB/s",
                                )

            if cancel_event and cancel_event.is_set():
                return installed

            if progress_cb:
                progress_cb(
                    f"Installing {pack.label} ({idx}/{len(packs)})…",
                    min(0.98, (completed_bytes + max(pack.size_bytes, pack_done)) / total_all),
                    "Extracting voice models…",
                )
            try:
                installed.extend(safe_extract_voice_archive(tmp_archive, models_dir))
            except (tarfile.TarError, EOFError, zlib.error, OSError) as exc:
                try:
                    tmp_archive.unlink(missing_ok=True)
                except OSError:
                    pass
                raise RuntimeError(
                    f"Voice pack '{pack.name}' was corrupted or incomplete and has been cleared. "
                    f"Please try downloading again. ({exc})"
                ) from exc
            completed_bytes += max(pack.size_bytes, pack_done)
            try:
                tmp_archive.unlink(missing_ok=True)
            except OSError:
                pass
    finally:
        # Remove empty staging dir when done
        try:
            if dl_dir.exists() and not any(dl_dir.iterdir()):
                dl_dir.rmdir()
        except OSError:
            pass

    if progress_cb and not (cancel_event and cancel_event.is_set()):
        progress_cb("Offline voices installed!", 1.0, f"Installed {len(installed) // 2} voice(s).")
    return installed


def create_voice_downloader_dialog(
    version: str = DEFAULT_VERSION,
    transient_for=None,
    on_complete: Callable[[], None] | None = None,
    first_run: bool = False,
):
    """Build and return an Adw.Window for downloading offline voice packs."""
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib, Gtk

    win = Adw.Window()
    win.set_title(_("Download Offline Voices"))
    win.set_default_size(480, 400)
    win.set_modal(True)
    if transient_for is not None:
        win.set_transient_for(transient_for)

    toolbar = Adw.ToolbarView()
    header = Adw.HeaderBar()
    toolbar.add_top_bar(header)

    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    content.set_margin_top(20)
    content.set_margin_bottom(20)
    content.set_margin_start(22)
    content.set_margin_end(22)

    title_lbl = Gtk.Label(
        label=_("Download Offline Voices") if not first_run else _("Welcome — Get Your Voices")
    )
    title_lbl.add_css_class("title-2")
    title_lbl.set_xalign(0)
    content.append(title_lbl)

    desc_lbl = Gtk.Label(
        label=_(
            "ReadAloud needs offline voice packs to read text aloud without an internet "
            "connection. Choose the packs you want to download below."
        )
    )
    desc_lbl.set_wrap(True)
    desc_lbl.set_xalign(0)
    desc_lbl.add_css_class("dim-label")
    content.append(desc_lbl)

    list_box = Gtk.ListBox()
    list_box.set_selection_mode(Gtk.SelectionMode.NONE)
    list_box.add_css_class("boxed-list")
    scrolled = Gtk.ScrolledWindow()
    scrolled.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scrolled.set_min_content_height(130)
    scrolled.set_vexpand(True)
    scrolled.set_child(list_box)
    content.append(scrolled)

    status_lbl = Gtk.Label(label=_("Checking available voice packs…"))
    status_lbl.set_xalign(0)
    status_lbl.set_wrap(True)
    content.append(status_lbl)

    progress_bar = Gtk.ProgressBar()
    progress_bar.set_show_text(True)
    progress_bar.set_visible(False)
    content.append(progress_bar)

    detail_lbl = Gtk.Label(label="")
    detail_lbl.set_xalign(0)
    detail_lbl.add_css_class("caption")
    detail_lbl.add_css_class("dim-label")
    detail_lbl.set_visible(False)
    content.append(detail_lbl)

    btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    btn_box.set_halign(Gtk.Align.END)

    cancel_btn = Gtk.Button(label=_("Close"))
    dl_btn = Gtk.Button(label=_("Download Selected"))
    dl_btn.add_css_class("suggested-action")
    dl_btn.set_sensitive(False)
    btn_box.append(cancel_btn)
    btn_box.append(dl_btn)
    content.append(btn_box)

    toolbar.set_content(content)
    win.set_content(toolbar)

    state: dict = {
        "checks": [],
        "cancel_event": threading.Event(),
        "downloading": False,
    }

    def _on_close_click(_btn):
        if state["downloading"]:
            state["cancel_event"].set()
            cancel_btn.set_sensitive(False)
            status_lbl.set_text(_("Cancelling download…"))
        else:
            win.close()

    cancel_btn.connect("clicked", _on_close_click)
    win.connect("close-request", lambda *_: state["cancel_event"].set() or False)

    def _populate_packs(assets: list[VoicePackAsset] | None, err: str | None):
        if err:
            status_lbl.set_text(_("Could not fetch voice packs: ") + err)
            return False
        if not assets:
            status_lbl.set_text(_("No downloadable voice packs were found for this release."))
            return False
        for pack in assets:
            row = Adw.ActionRow()
            row.set_title(pack.label)
            row.set_subtitle(_format_size(pack.size_bytes))
            chk = Gtk.CheckButton()
            chk.set_active(True)
            chk.set_valign(Gtk.Align.CENTER)
            row.add_prefix(chk)
            row.set_activatable_widget(chk)
            list_box.append(row)
            state["checks"].append((chk, pack))
        total_bytes = sum(p.size_bytes for p in assets)
        status_lbl.set_text(
            _("Found {n} voice pack(s) ({size} total).").format(
                n=len(assets), size=_format_size(total_bytes)
            )
        )
        dl_btn.set_sensitive(True)
        return False

    def _load_worker():
        try:
            assets = fetch_voice_pack_assets(version=version)
            GLib.idle_add(_populate_packs, assets, None)
        except Exception as exc:
            GLib.idle_add(_populate_packs, None, str(exc))

    threading.Thread(target=_load_worker, daemon=True).start()

    def _on_download_click(_btn):
        selected = [pack for chk, pack in state["checks"] if chk.get_active()]
        if not selected:
            status_lbl.set_text(_("Please select at least one voice pack."))
            return
        state["downloading"] = True
        state["cancel_event"] = threading.Event()
        dl_btn.set_sensitive(False)
        cancel_btn.set_label(_("Cancel"))
        progress_bar.set_visible(True)
        detail_lbl.set_visible(True)
        for chk, _pack in state["checks"]:
            chk.set_sensitive(False)

        def _prog_cb(msg: str, frac: float, detail: str):
            GLib.idle_add(lambda: (
                status_lbl.set_text(msg),
                progress_bar.set_fraction(frac),
                detail_lbl.set_text(detail),
                False,
            )[-1])

        def _finish(err: str | None, count: int):
            state["downloading"] = False
            cancel_btn.set_sensitive(True)
            cancel_btn.set_label(_("Close"))
            if state["cancel_event"].is_set():
                status_lbl.set_text(_("Download cancelled. Partial data kept for resume."))
                dl_btn.set_sensitive(True)
                for chk, _pack in state["checks"]:
                    chk.set_sensitive(True)
                return False
            if err:
                status_lbl.set_text(_("Download failed: ") + err)
                dl_btn.set_sensitive(True)
                for chk, _pack in state["checks"]:
                    chk.set_sensitive(True)
                return False
            progress_bar.set_fraction(1.0)
            status_lbl.set_text(_("Ready! Installed {n} voice model(s).").format(n=count))
            if on_complete is not None:
                try:
                    on_complete()
                except Exception:
                    pass
            return False

        def _dl_worker():
            try:
                files = download_and_install_packs(
                    selected,
                    progress_cb=_prog_cb,
                    cancel_event=state["cancel_event"],
                )
                onnx_count = sum(1 for p in files if p.name.lower().endswith(".onnx"))
                GLib.idle_add(_finish, None, onnx_count)
            except Exception as exc:
                GLib.idle_add(_finish, str(exc), 0)

        threading.Thread(target=_dl_worker, daemon=True).start()

    dl_btn.connect("clicked", _on_download_click)
    return win
