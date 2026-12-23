# software_updater.py
#
# Copyright 2026 zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""GitHub Releases software update checker and OS-specific upgrade path assistant."""

from __future__ import annotations

from dataclasses import dataclass, field
import gettext
import json
import os
import platform
import re
import shutil
import stat
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

_ = gettext.gettext

GITHUB_REPO = "Zackarious/ReadAloud"
GITHUB_RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"
GITHUB_LATEST_HTML_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
GITHUB_LATEST_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
DEFAULT_CURRENT_VERSION = "1.9.7"


@dataclass
class ReleaseAsset:
    name: str
    download_url: str
    size_bytes: int = 0


@dataclass
class ReleaseInfo:
    version: str
    tag_name: str
    title: str
    published_at: str
    html_url: str
    body: str
    assets: list[ReleaseAsset] = field(default_factory=list)


@dataclass
class UpgradePathOption:
    option_id: str
    title: str
    summary: str
    steps: list[str]
    assets: list[ReleaseAsset] = field(default_factory=list)
    cli_command: str = ""
    recommended: bool = False


@dataclass
class SystemUpgradeProfile:
    profile_id: str
    os_label: str
    arch_label: str
    install_type_label: str
    options: list[UpgradePathOption] = field(default_factory=list)


def parse_version_tuple(version_str: str) -> tuple[int, ...]:
    """Parses a version string like 'v1.8.21' or 'Version 1.8.21 - ...' into an integer tuple."""
    if not version_str:
        return (0, 0, 0)
    match = re.search(r"(\d+(?:\.\d+)+)", str(version_str))
    if not match:
        return (0, 0, 0)
    parts = [int(p) for p in match.group(1).split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def clean_version_string(version_str: str) -> str:
    """Extracts clean numeric version string like '1.8.21'."""
    match = re.search(r"(\d+(?:\.\d+)+)", str(version_str or ""))
    return match.group(1) if match else DEFAULT_CURRENT_VERSION


def is_newer_version(latest_version: str, current_version: str) -> bool:
    """Returns True strictly when latest_version > current_version."""
    return parse_version_tuple(latest_version) > parse_version_tuple(current_version)


def format_byte_size(num_bytes: int) -> str:
    """Formats a byte count into human-readable KB / MB / GB."""
    if num_bytes <= 0:
        return ""
    gb = 1024 ** 3
    mb = 1024 ** 2
    kb = 1024
    if num_bytes >= gb:
        return f"{num_bytes / gb:.2f} GB"
    if num_bytes >= mb:
        return f"{num_bytes / mb:.1f} MB"
    if num_bytes >= kb:
        return f"{num_bytes / kb:.0f} KB"
    return f"{num_bytes} B"


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def markdown_inline_to_pango_markup(text: str) -> str:
    """Converts inline GitHub Markdown (**bold**, *italic*, `code`, [label](url)) into safe Pango XML markup."""
    if not text:
        return ""

    code_tokens: list[str] = []
    link_tokens: list[str] = []

    def _stash_code(match: re.Match) -> str:
        idx = len(code_tokens)
        code_tokens.append(f"<tt>{_xml_escape(match.group(1))}</tt>")
        return f"\x00CODE{idx}\x00"

    def _stash_link(match: re.Match) -> str:
        idx = len(link_tokens)
        lbl = _xml_escape(match.group(1).strip())
        url = _xml_escape(match.group(2).strip())
        link_tokens.append(f'<a href="{url}">{lbl}</a>')
        return f"\x00LINK{idx}\x00"

    # 1. Stash inline `code` spans first so symbols inside code are never treated as Markdown
    working = re.sub(r"`([^`\n]+)`", _stash_code, text)

    # 2. Stash [label](https://...) hyperlinks
    working = re.sub(r"\[([^\[\]\n]+)\]\((https?://[^\s)]+)\)", _stash_link, working)

    # 3. XML-escape remaining prose
    working = _xml_escape(working)

    # 4. Bold+Italic (***text***), Bold (**text** or __text__), and Italic (*text*)
    working = re.sub(r"\*\*\*([^\*\n]+?)\*\*\*", r"<b><i>\1</i></b>", working)
    working = re.sub(r"\*\*([^\*\n]+?)\*\*", r"<b>\1</b>", working)
    working = re.sub(r"__([^_\n]+?)__", r"<b>\1</b>", working)
    working = re.sub(r"(?<!\*)\*([^\*\n]+?)\*(?!\*)", r"<i>\1</i>", working)

    # 5. Restore stashed hyperlinks and code spans
    for idx, tok in enumerate(link_tokens):
        working = working.replace(f"\x00LINK{idx}\x00", tok)
    for idx, tok in enumerate(code_tokens):
        working = working.replace(f"\x00CODE{idx}\x00", tok)

    if HAS_GTK:
        try:
            Pango.parse_markup(working, -1, "\x00")
        except Exception:
            return _xml_escape(text)
    return working


def get_downloads_directory() -> Path:
    """Resolves the user's Downloads directory across Linux, Windows, and macOS."""
    try:
        from gi.repository import GLib
        dl = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
        if dl and Path(dl).is_dir():
            return Path(dl)
    except Exception:
        pass
    fallback = Path.home() / "Downloads"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _normalize_arch(machine_str: str | None = None, env: dict[str, str] | None = None) -> str:
    env_map = env if env is not None else os.environ
    raw = (
        env_map.get("PROCESSOR_ARCHITEW6432")
        or env_map.get("PROCESSOR_ARCHITECTURE")
        or machine_str
        or platform.machine()
        or "x86_64"
    ).strip().lower()
    if raw in ("amd64", "x86_64", "x64"):
        return "x86_64"
    if raw in ("arm64", "aarch64"):
        return "arm64"
    return raw or "x86_64"


def _resolve_asset(
    release_assets: dict[str, ReleaseAsset],
    tag_name: str,
    expected_name: str,
) -> ReleaseAsset:
    if expected_name in release_assets:
        return release_assets[expected_name]
    # Case-insensitive fallback scan
    lower_target = expected_name.lower()
    for name, asset in release_assets.items():
        if name.lower() == lower_target:
            return asset
    return ReleaseAsset(
        name=expected_name,
        download_url=f"https://github.com/{GITHUB_REPO}/releases/download/{tag_name}/{expected_name}",
        size_bytes=0,
    )


def _resolve_numbered_assets(
    release_assets: dict[str, ReleaseAsset],
    tag_name: str,
    prefix: str,
    pattern: str,
    fallback_names: list[str],
) -> list[ReleaseAsset]:
    """Return all release assets matching pattern in numeric order, falling back when absent."""
    regex = re.compile(pattern, re.IGNORECASE)
    matches: list[tuple[int, ReleaseAsset]] = []
    for name, asset in release_assets.items():
        m = regex.match(name)
        if m:
            matches.append((int(m.group(1)), asset))
    if matches:
        matches.sort(key=lambda item: item[0])
        return [asset for _, asset in matches]
    return [_resolve_asset(release_assets, tag_name, fn) for fn in fallback_names]


def _resolve_voice_pack_assets(
    release_assets: dict[str, ReleaseAsset],
    ver: str,
) -> list[ReleaseAsset]:
    """Return optional external voice pack archives matching the release version."""
    regex = re.compile(rf"^ReadAloud-{re.escape(ver)}-voices-.*\.tar\.gz$", re.IGNORECASE)
    return sorted(
        (asset for name, asset in release_assets.items() if regex.match(name)),
        key=lambda a: a.name.lower(),
    )


def build_upgrade_profile(
    target_version: str,
    release_assets: list[ReleaseAsset] | None = None,
    sys_platform: str | None = None,
    machine: str | None = None,
    env: dict[str, str] | None = None,
    frozen: bool | None = None,
    exe_dir: Path | None = None,
    debian_version_exists: bool | None = None,
    flatpak_info_exists: bool | None = None,
) -> SystemUpgradeProfile:
    """Detects the user's OS, CPU architecture, and installation method, building tailored upgrade paths."""
    plat = sys_platform if sys_platform is not None else sys.platform
    env_map = env if env is not None else dict(os.environ)
    arch = _normalize_arch(machine, env=env_map)
    ver = clean_version_string(target_version)
    tag = f"v{ver}"

    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if exe_dir is None:
        from .paths import get_executable_dir
        exe_dir = get_executable_dir()

    asset_lookup = {a.name: a for a in (release_assets or [])}

    # =========================================================================
    # 1. Microsoft Windows
    # =========================================================================
    if plat == "win32":
        if arch == "arm64":
            arm_zips = _resolve_numbered_assets(
                asset_lookup,
                tag,
                f"ReadAloud-{ver}-windows-arm64-portable.zip.",
                rf"^ReadAloud-{re.escape(ver)}-windows-arm64-portable\.zip\.(\d+)$",
                [
                    f"ReadAloud-{ver}-windows-arm64-portable.zip.001",
                    f"ReadAloud-{ver}-windows-arm64-portable.zip.002",
                ],
            )
            win_setup = _resolve_asset(asset_lookup, tag, f"ReadAloud-{ver}-Windows-Setup-x64.exe")

            opt_arm = UpgradePathOption(
                option_id="windows_arm64_portable",
                title=_("Windows ARM64 Portable Edition (Recommended)"),
                summary=_("Native ARM64 build for Snapdragon X Elite, Microsoft Surface, and Windows on ARM."),
                steps=[
                    _("Download all split archive parts (.zip.001+) into the same folder."),
                    _("Close ReadAloud before extracting."),
                    _("Extract .zip.001 with 7-Zip, WinRAR, or Windows Explorer to replace your portable folder."),
                ],
                assets=arm_zips,
                recommended=True,
            )
            opt_x64_emu = UpgradePathOption(
                option_id="windows_x64_installer",
                title=_("Windows Setup Installer (x64 Emulation)"),
                summary=_("Full Inno Setup wizard with Desktop & Start Menu shortcuts (runs under Windows x64 emulation)."),
                steps=[
                    _("Download ReadAloud-{ver}-Windows-Setup-x64.exe.").format(ver=ver),
                    _("Run the installer; smart component detection automatically downloads the .bin data slices if needed."),
                ],
                assets=[win_setup],
                recommended=False,
            )
            return SystemUpgradeProfile(
                profile_id="windows_arm64_portable",
                os_label="Microsoft Windows",
                arch_label="ARM64",
                install_type_label=_("Windows ARM64 Portable"),
                options=[opt_arm, opt_x64_emu],
            )

        # Windows x64: check whether installed via Inno Setup (unins000.exe or Program Files) vs Portable
        exe_dir_str = str(exe_dir).lower()
        has_uninstaller = (exe_dir / "unins000.exe").is_file() or (exe_dir / "unins001.exe").is_file()
        in_programs_dir = ("program files" in exe_dir_str) or ("appdata\\local\\programs" in exe_dir_str)
        is_portable_install = bool(frozen and not has_uninstaller and not in_programs_dir)

        win_setup = _resolve_asset(asset_lookup, tag, f"ReadAloud-{ver}-Windows-Setup-x64.exe")
        win_bins = _resolve_numbered_assets(
            asset_lookup,
            tag,
            f"ReadAloud-{ver}-Windows-Setup-x64-",
            rf"^ReadAloud-{re.escape(ver)}-Windows-Setup-x64-(\d+)\.bin$",
            [
                f"ReadAloud-{ver}-Windows-Setup-x64-1.bin",
                f"ReadAloud-{ver}-Windows-Setup-x64-2.bin",
            ],
        )
        port_7zs = _resolve_numbered_assets(
            asset_lookup,
            tag,
            f"ReadAloud-{ver}-Windows-Portable-x64.7z.",
            rf"^ReadAloud-{re.escape(ver)}-Windows-Portable-x64\.7z\.(\d+)$",
            [
                f"ReadAloud-{ver}-Windows-Portable-x64.7z.001",
                f"ReadAloud-{ver}-Windows-Portable-x64.7z.002",
            ],
        )

        opt_installer = UpgradePathOption(
            option_id="windows_x64_installer",
            title=_("Windows Setup Installer (x64)"),
            summary=_(
                "Recommended wizard installer. Automatically upgrades your existing installation while preserving voice & reader settings."
            ),
            steps=[
                _("Download ReadAloud-{ver}-Windows-Setup-x64.exe (2.5 MB Setup Launcher).").format(ver=ver),
                _("Double-click the .exe; Setup automatically offers to download the .bin data slices directly into your folder (or download them manually below)."),
                _("Follow the wizard prompts to complete the in-place upgrade."),
            ],
            assets=[win_setup, *win_bins],
            recommended=not is_portable_install,
        )
        opt_portable = UpgradePathOption(
            option_id="windows_x64_portable",
            title=_("Windows Portable Edition (x64 .7z)"),
            summary=_("Self-contained portable folder requiring no administrator rights or registry changes."),
            steps=[
                _("Download all split archive parts (.7z.001+) into the same folder."),
                _("Close ReadAloud, then extract ReadAloud-{ver}-Windows-Portable-x64.7z.001 using 7-Zip or WinRAR.").format(ver=ver),
            ],
            assets=port_7zs,
            recommended=is_portable_install,
        )

        ordered = [opt_portable, opt_installer] if is_portable_install else [opt_installer, opt_portable]
        return SystemUpgradeProfile(
            profile_id="windows_x64_portable" if is_portable_install else "windows_x64_installer",
            os_label="Microsoft Windows",
            arch_label="x64 (64-bit)",
            install_type_label=_("Portable Edition") if is_portable_install else _("Setup Installer"),
            options=ordered,
        )

    # =========================================================================
    # 2. Apple macOS
    # =========================================================================
    if plat == "darwin":
        mac_zips = _resolve_numbered_assets(
            asset_lookup,
            tag,
            f"ReadAloud-{ver}-macos-universal.zip.",
            rf"^ReadAloud-{re.escape(ver)}-macos-universal\.zip\.(\d+)$",
            [
                f"ReadAloud-{ver}-macos-universal.zip.001",
                f"ReadAloud-{ver}-macos-universal.zip.002",
            ],
        )
        cmd = (
            f"cd ~/Downloads && cat ReadAloud-{ver}-macos-universal.zip.* > ReadAloud.zip "
            f"&& unzip -o ReadAloud.zip && mv -f ReadAloud.app /Applications/"
        )
        opt_mac = UpgradePathOption(
            option_id="macos_universal",
            title=_("macOS Universal Application (Apple Silicon & Intel)"),
            summary=_("Universal .app bundle supporting M1/M2/M3/M4 Apple Silicon and Intel Macs."),
            steps=[
                _("Download all split archive parts (.zip.001+) into your Downloads folder."),
                _("Extract with The Unarchiver / 7-Zip, or run the Terminal command below."),
                _("Replace ReadAloud.app in your /Applications folder."),
            ],
            assets=mac_zips,
            cli_command=cmd,
            recommended=True,
        )
        return SystemUpgradeProfile(
            profile_id="macos_universal",
            os_label="Apple macOS",
            arch_label="Universal (ARM64 + x86_64)",
            install_type_label=_("macOS App Bundle"),
            options=[opt_mac],
        )

    # =========================================================================
    # 3. Linux (AppImage, Flatpak, Debian/Ubuntu .deb, Generic Distros)
    # =========================================================================
    is_appimage = bool(env_map.get("APPIMAGE") or env_map.get("APPDIR"))
    is_flatpak = bool(
        env_map.get("FLATPAK_ID")
        or (flatpak_info_exists if flatpak_info_exists is not None else Path("/.flatpak-info").exists())
    )
    is_debian_family = (
        debian_version_exists
        if debian_version_exists is not None
        else (Path("/etc/debian_version").exists() or shutil.which("dpkg") is not None)
    )

    appimage_launcher = _resolve_asset(asset_lookup, tag, f"ReadAloud-{ver}-linux-x86_64.AppImage")
    appimage_slices = _resolve_numbered_assets(
        asset_lookup,
        tag,
        f"ReadAloud-{ver}-linux-x86_64.AppImage.",
        rf"^ReadAloud-{re.escape(ver)}-linux-x86_64\.AppImage\.(\d+)$",
        [
            f"ReadAloud-{ver}-linux-x86_64.AppImage.001",
            f"ReadAloud-{ver}-linux-x86_64.AppImage.002",
        ],
    )
    deb_pkg = _resolve_asset(asset_lookup, tag, f"readaloud_{ver}_amd64.deb")
    voice_packs = _resolve_voice_pack_assets(asset_lookup, ver)

    opt_appimage = UpgradePathOption(
        option_id="linux_appimage",
        title=_("Standalone Linux AppImage (x86_64)"),
        summary=_(
            "Universal portable Linux launcher (~1 MB). Automatically downloads and assembles voice runtime slices with Pause/Resume support."
        ),
        steps=[
            _("Download ReadAloud-{ver}-linux-x86_64.AppImage.").format(ver=ver),
            _("Make it executable (chmod +x) and launch it; the built-in setup assistant handles the rest automatically."),
        ],
        assets=[appimage_launcher, *appimage_slices],
        cli_command=f"chmod +x ~/Downloads/ReadAloud-{ver}-linux-x86_64.AppImage && ~/Downloads/ReadAloud-{ver}-linux-x86_64.AppImage",
        recommended=False,
    )

    opt_deb = UpgradePathOption(
        option_id="linux_deb",
        title=_("Debian / Ubuntu Native Package (.deb)"),
        summary=_(
            "Lightweight system-wide APT package for Ubuntu, Debian, Linux Mint, and Pop!_OS. Offline voice packs download automatically on first launch."
        ),
        steps=[
            _("Download readaloud_{ver}_amd64.deb into your Downloads folder.").format(ver=ver),
            _("Install over your current version via APT using the command below."),
            _("Launch ReadAloud and use the built-in voice downloader if prompted (or pick packs from Menu → Download Offline Voices)."),
        ],
        assets=[deb_pkg, *voice_packs],
        cli_command=f"sudo apt install ~/Downloads/readaloud_{ver}_amd64.deb",
        recommended=False,
    )

    opt_flatpak = UpgradePathOption(
        option_id="linux_flatpak",
        title=_("Flatpak Sandbox Package"),
        summary=_("Update via Flatpak CLI or your desktop Software Center."),
        steps=[
            _("Run the Flatpak update command below in your terminal, or use the standalone AppImage if upgrading directly from GitHub."),
        ],
        assets=[],
        cli_command="flatpak update im.zackarious.ReadAloud",
        recommended=False,
    )

    opt_source = UpgradePathOption(
        option_id="linux_source",
        title=_("Source / Git Repository Upgrade"),
        summary=_("Pull the latest release tag directly from GitHub and rebuild with Meson/Ninja."),
        steps=[
            _("Fetch the latest release tag and rebuild locally:"),
        ],
        assets=[],
        cli_command=f"git fetch --tags && git checkout v{ver} && meson compile -C build && sudo meson install -C build",
        recommended=False,
    )

    if is_appimage:
        opt_appimage.recommended = True
        opts = [opt_appimage]
        if is_debian_family and arch == "x86_64":
            opts.append(opt_deb)
        return SystemUpgradeProfile(
            profile_id="linux_appimage",
            os_label="Linux",
            arch_label=arch,
            install_type_label=_("Standalone AppImage"),
            options=opts,
        )

    if is_flatpak:
        opt_flatpak.recommended = True
        opts = [opt_flatpak]
        if arch == "x86_64":
            opts.append(opt_appimage)
        return SystemUpgradeProfile(
            profile_id="linux_flatpak",
            os_label="Linux",
            arch_label=arch,
            install_type_label=_("Flatpak Sandbox"),
            options=opts,
        )

    if is_debian_family and arch == "x86_64":
        opt_deb.recommended = True
        return SystemUpgradeProfile(
            profile_id="linux_deb",
            os_label="Linux (Debian / Ubuntu)",
            arch_label=arch,
            install_type_label=_("Debian/Ubuntu (.deb) or Source"),
            options=[opt_deb, opt_appimage],
        )

    if arch == "x86_64":
        opt_appimage.recommended = True
        return SystemUpgradeProfile(
            profile_id="linux_generic",
            os_label="Linux",
            arch_label=arch,
            install_type_label=_("Linux Desktop"),
            options=[opt_appimage, opt_source],
        )

    opt_source.recommended = True
    return SystemUpgradeProfile(
        profile_id="linux_arm_or_other",
        os_label="Linux",
        arch_label=arch,
        install_type_label=_("Linux ({arch})").format(arch=arch),
        options=[opt_source, opt_flatpak],
    )


def fetch_latest_github_release(
    current_version: str = DEFAULT_CURRENT_VERSION,
    timeout: float = 10.0,
    opener: Callable[..., object] | None = None,
) -> ReleaseInfo:
    """Queries GitHub Releases API for the latest published release, with HTML redirect fallback."""
    url_open = opener if opener is not None else urllib.request.urlopen
    clean_cur = clean_version_string(current_version)
    headers = {
        "User-Agent": f"ReadAloud/{clean_cur} (+https://github.com/{GITHUB_REPO})",
        "Accept": "application/vnd.github+json",
    }

    req = urllib.request.Request(GITHUB_LATEST_API_URL, headers=headers)
    try:
        with url_open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)

        tag_name = str(data.get("tag_name") or "").strip()
        if not tag_name:
            raise ValueError("GitHub API response did not include tag_name")

        ver = clean_version_string(tag_name)
        assets: list[ReleaseAsset] = []
        for item in data.get("assets") or []:
            name = str(item.get("name") or "").strip()
            dl_url = str(item.get("browser_download_url") or "").strip()
            size = int(item.get("size") or 0)
            if name and dl_url:
                assets.append(ReleaseAsset(name=name, download_url=dl_url, size_bytes=size))

        pub_raw = str(data.get("published_at") or "")
        pub_date = pub_raw[:10] if len(pub_raw) >= 10 else pub_raw
        return ReleaseInfo(
            version=ver,
            tag_name=tag_name,
            title=str(data.get("name") or f"ReadAloud {tag_name}"),
            published_at=pub_date,
            html_url=str(data.get("html_url") or f"{GITHUB_RELEASES_URL}/tag/{tag_name}"),
            body=str(data.get("body") or "").strip(),
            assets=assets,
        )
    except urllib.error.HTTPError as http_err:
        # Rate-limit fallback: resolve /releases/latest redirect tag directly
        if http_err.code not in (403, 429):
            raise

    html_req = urllib.request.Request(
        GITHUB_LATEST_HTML_URL,
        headers={"User-Agent": f"ReadAloud/{clean_cur} (+https://github.com/{GITHUB_REPO})"},
    )
    with url_open(html_req, timeout=timeout) as html_resp:
        final_url = str(getattr(html_resp, "url", "") or html_resp.geturl() or "")

    tag_match = re.search(r"/releases/tag/([^/?#]+)", final_url)
    if not tag_match:
        raise RuntimeError("Could not determine latest release tag from GitHub.")
    tag_name = tag_match.group(1)
    ver = clean_version_string(tag_name)
    return ReleaseInfo(
        version=ver,
        tag_name=tag_name,
        title=f"ReadAloud {tag_name}",
        published_at="",
        html_url=f"{GITHUB_RELEASES_URL}/tag/{tag_name}",
        body="",
        assets=[],
    )


def download_release_asset(
    asset: ReleaseAsset,
    dest_dir: Path | None = None,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[int, int, float], None] | None = None,
    timeout: float = 20.0,
) -> Path:
    """Downloads a ReleaseAsset into dest_dir with live speed progress and atomic .part rename."""
    target_dir = dest_dir if dest_dir is not None else get_downloads_directory()
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(str(asset.name).replace("\\", "/")).name
    if not safe_name or safe_name in (".", ".."):
        raise ValueError(f"Invalid release asset filename: {asset.name!r}")
    final_path = target_dir / safe_name
    part_path = target_dir / f"{safe_name}.part"

    req = urllib.request.Request(
        asset.download_url,
        headers={"User-Agent": f"ReadAloud-Updater (+https://github.com/{GITHUB_REPO})"},
    )
    t_start = time.monotonic()
    downloaded = 0

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            total = int(resp.headers.get("Content-Length") or asset.size_bytes or 0)
            with open(part_path, "wb") as out_f:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise InterruptedError("Download cancelled by user")
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if on_progress is not None:
                        elapsed = max(0.001, time.monotonic() - t_start)
                        bps = downloaded / elapsed
                        on_progress(downloaded, total, bps)

        os.replace(part_path, final_path)
        if final_path.name.lower().endswith(".appimage") and sys.platform != "win32":
            try:
                cur_mode = final_path.stat().st_mode
                final_path.chmod(cur_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            except Exception:
                pass
        return final_path
    except Exception:
        if part_path.exists():
            try:
                part_path.unlink()
            except Exception:
                pass
        raise


# =============================================================================
# GTK4 / Libadwaita Software Update Window
# =============================================================================

try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
    HAS_GTK = True
except Exception:
    HAS_GTK = False


if HAS_GTK:
    def create_app_icon_image(pixel_size: int = 72) -> Gtk.Image:
        """Creates a crisp ReadAloud application icon widget backed by bundled GResource/SVG files."""
        # 1. Try GResource embedded vector SVG first (works in Flatpak, AppImage, Windows, and dev mode)
        try:
            tex = Gdk.Texture.new_from_resource("/im/zackarious/ReadAloud/images/im.zackarious.ReadAloud.svg")
            img = Gtk.Image.new_from_paintable(tex)
            img.set_pixel_size(pixel_size)
            img.set_halign(Gtk.Align.CENTER)
            return img
        except Exception:
            pass

        # 2. Try local and system SVG file paths
        repo_root = Path(__file__).resolve().parent.parent
        svg_candidates = [
            Path(__file__).resolve().parent / "icons" / "im.zackarious.ReadAloud.svg",
            repo_root / "data" / "icons" / "hicolor" / "scalable" / "apps" / "im.zackarious.ReadAloud.svg",
            Path("/app/share/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg"),
            Path("/usr/share/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg"),
        ]
        appdir = os.environ.get("APPDIR")
        if appdir:
            svg_candidates.insert(0, Path(appdir) / "usr/share/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg")

        for svg_path in svg_candidates:
            if svg_path.is_file():
                try:
                    tex = Gdk.Texture.new_from_filename(str(svg_path))
                    img = Gtk.Image.new_from_paintable(tex)
                    img.set_pixel_size(pixel_size)
                    img.set_halign(Gtk.Align.CENTER)
                    return img
                except Exception:
                    continue

        # 3. Fallback to display IconTheme if registered
        img = Gtk.Image.new_from_icon_name("im.zackarious.ReadAloud")
        img.set_pixel_size(pixel_size)
        img.set_halign(Gtk.Align.CENTER)
        return img


    def build_formatted_release_notes_widget(markdown_body: str) -> Gtk.Box:
        """Renders GitHub Release Markdown notes into native formatted GTK4 headings, bullets, and Pango markup."""
        container = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        container.set_margin_top(16)
        container.set_margin_bottom(16)
        container.set_margin_start(16)
        container.set_margin_end(16)

        lines = (markdown_body or "").replace("\r\n", "\n").split("\n")
        in_code_block = False
        code_lines: list[str] = []
        para_lines: list[str] = []
        pending_bullet: tuple[int, str, list[str]] | None = None  # (indent, marker, text_parts)

        def _make_markup_label(raw_text: str) -> Gtk.Label:
            lbl = Gtk.Label()
            lbl.set_wrap(True)
            lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            lbl.set_halign(Gtk.Align.START)
            lbl.set_xalign(0.0)
            lbl.set_hexpand(True)
            lbl.set_selectable(True)
            lbl.set_markup(markdown_inline_to_pango_markup(raw_text))
            return lbl

        def _flush_paragraph():
            if not para_lines:
                return
            joined = " ".join(p.strip() for p in para_lines if p.strip())
            para_lines.clear()
            if joined:
                container.append(_make_markup_label(joined))

        def _flush_bullet():
            nonlocal pending_bullet
            if pending_bullet is None:
                return
            indent, marker, parts = pending_bullet
            pending_bullet = None
            joined = " ".join(p.strip() for p in parts if p.strip())
            if not joined:
                return

            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            row.set_halign(Gtk.Align.FILL)
            if indent >= 2:
                row.set_margin_start(20)

            bullet_glyph = marker if marker.endswith(".") else ("◦" if indent >= 2 else "•")
            b_lbl = Gtk.Label(label=bullet_glyph)
            b_lbl.set_valign(Gtk.Align.START)
            b_lbl.add_css_class("dim-label")
            row.append(b_lbl)

            row.append(_make_markup_label(joined))
            container.append(row)

        for line in lines:
            stripped = line.strip()

            # Fenced code block toggle
            if stripped.startswith("```"):
                _flush_bullet()
                _flush_paragraph()
                if in_code_block:
                    in_code_block = False
                    if code_lines:
                        code_lbl = Gtk.Label(label="\n".join(code_lines))
                        code_lbl.add_css_class("monospace")
                        code_lbl.set_wrap(True)
                        code_lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
                        code_lbl.set_halign(Gtk.Align.START)
                        code_lbl.set_xalign(0.0)
                        code_lbl.set_selectable(True)
                        code_lbl.set_margin_start(8)
                        code_lbl.set_margin_top(4)
                        code_lbl.set_margin_bottom(4)
                        container.append(code_lbl)
                        code_lines.clear()
                else:
                    in_code_block = True
                    code_lines.clear()
                continue

            if in_code_block:
                code_lines.append(line)
                continue

            # Blank line
            if not stripped:
                _flush_bullet()
                _flush_paragraph()
                continue

            # Horizontal rule (---, ***, ___)
            if re.match(r"^(?:-\s*){3,}$|^(?:\*\s*){3,}$|^(?:_\s*){3,}$", stripped):
                _flush_bullet()
                _flush_paragraph()
                sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
                sep.set_margin_top(4)
                sep.set_margin_bottom(4)
                container.append(sep)
                continue

            # Markdown Heading (#, ##, ###, ####)
            heading_m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            if heading_m:
                _flush_bullet()
                _flush_paragraph()
                level = len(heading_m.group(1))
                h_text = heading_m.group(2).strip()
                h_lbl = Gtk.Label()
                h_lbl.set_wrap(True)
                h_lbl.set_halign(Gtk.Align.START)
                h_lbl.set_xalign(0.0)
                h_lbl.set_margin_top(8)
                h_lbl.add_css_class("title-3" if level <= 2 else "heading")
                h_lbl.set_markup(markdown_inline_to_pango_markup(h_text))
                container.append(h_lbl)
                continue

            # Unordered or ordered list item (* item, - item, 1. item)
            bullet_m = re.match(r"^(\s*)([*\-+]|\d+\.)\s+(.*)$", line)
            if bullet_m:
                _flush_bullet()
                _flush_paragraph()
                indent_len = len(bullet_m.group(1).expandtabs(2))
                marker_str = bullet_m.group(2)
                item_body = bullet_m.group(3).strip()
                pending_bullet = (indent_len, marker_str, [item_body])
                continue

            # Continuation line of an active bullet vs normal paragraph
            if pending_bullet is not None:
                pending_bullet[2].append(stripped)
            else:
                para_lines.append(stripped)

        _flush_bullet()
        _flush_paragraph()
        if code_lines:
            code_lbl = Gtk.Label(label="\n".join(code_lines))
            code_lbl.add_css_class("monospace")
            code_lbl.set_halign(Gtk.Align.START)
            code_lbl.set_xalign(0.0)
            container.append(code_lbl)

        return container


    class SoftwareUpdateDialog(Adw.Window):
        """Native Libadwaita Software Update window displaying OS-tailored upgrade paths."""

        def __init__(self, current_version: str = DEFAULT_CURRENT_VERSION, transient_for=None):
            super().__init__(
                title=_("Software Update"),
                default_width=620,
                default_height=620,
                modal=True,
            )
            if transient_for is not None:
                self.set_transient_for(transient_for)

            self.current_version = clean_version_string(current_version)
            self._cancel_download = threading.Event()
            self._closed = False
            self._latest_release: ReleaseInfo | None = None

            self.connect("close-request", self._on_close_request)

            esc_ctrl = Gtk.EventControllerKey()
            esc_ctrl.connect("key-pressed", self._on_key_pressed)
            self.add_controller(esc_ctrl)

            root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            self.set_content(root_box)

            header = Adw.HeaderBar()
            self.refresh_btn = Gtk.Button.new_from_icon_name("view-refresh-symbolic")
            self.refresh_btn.set_tooltip_text(_("Check Again"))
            self.refresh_btn.connect("clicked", lambda *_: self.start_update_check())
            header.pack_start(self.refresh_btn)
            root_box.append(header)

            self.toast_overlay = Adw.ToastOverlay()
            self.toast_overlay.set_vexpand(True)
            self.toast_overlay.set_hexpand(True)
            root_box.append(self.toast_overlay)

            scroll = Gtk.ScrolledWindow()
            scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroll.set_vexpand(True)
            self.toast_overlay.set_child(scroll)

            clamp = Adw.Clamp(maximum_size=560, tightening_threshold=460)
            scroll.set_child(clamp)

            self.body_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
            self.body_box.set_margin_top(20)
            self.body_box.set_margin_bottom(24)
            self.body_box.set_margin_start(20)
            self.body_box.set_margin_end(20)
            clamp.set_child(self.body_box)

            # Start checking automatically when opened unless under unit tests without live request
            if "unittest" not in sys.modules and "pytest" not in sys.modules:
                self.start_update_check()
            else:
                self._render_idle_or_checking(checking=False)

        def _on_key_pressed(self, _ctrl, keyval, _keycode, _state):
            if keyval == Gdk.KEY_Escape:
                self.close()
                return True
            return False

        def _on_close_request(self, *_args):
            self._closed = True
            self._cancel_download.set()
            return False

        def _clear_body(self):
            child = self.body_box.get_first_child()
            while child is not None:
                nxt = child.get_next_sibling()
                self.body_box.remove(child)
                child = nxt

        def _show_toast(self, message: str):
            toast = Adw.Toast.new(message)
            toast.set_timeout(3)
            self.toast_overlay.add_toast(toast)

        def _render_idle_or_checking(self, checking: bool = True):
            self._clear_body()
            self.refresh_btn.set_sensitive(not checking)

            status_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            status_box.set_valign(Gtk.Align.CENTER)
            status_box.set_halign(Gtk.Align.CENTER)
            status_box.set_margin_top(48)
            status_box.set_margin_bottom(48)

            if checking:
                spinner = Gtk.Spinner()
                spinner.set_size_request(42, 42)
                spinner.start()
                status_box.append(spinner)
                lbl = Gtk.Label(label=_("Checking GitHub Releases for updates…"))
                lbl.add_css_class("title-3")
                status_box.append(lbl)
                sub = Gtk.Label(label=_("Installed version: v{ver}").format(ver=self.current_version))
                sub.add_css_class("dim-label")
                status_box.append(sub)
            else:
                btn = Gtk.Button(label=_("Check for Updates"))
                btn.add_css_class("suggested-action")
                btn.add_css_class("pill")
                btn.connect("clicked", lambda *_: self.start_update_check())
                status_box.append(btn)

            self.body_box.append(status_box)

        def start_update_check(self):
            self._render_idle_or_checking(checking=True)

            def _worker():
                try:
                    rel = fetch_latest_github_release(current_version=self.current_version)
                    GLib.idle_add(self._on_release_fetched, rel, None)
                except Exception as exc:
                    GLib.idle_add(self._on_release_fetched, None, str(exc))

            threading.Thread(target=_worker, daemon=True).start()

        def _on_release_fetched(self, release: ReleaseInfo | None, error_msg: str | None):
            if self._closed:
                return False
            self.refresh_btn.set_sensitive(True)
            if error_msg or release is None:
                self._render_error_state(error_msg or _("Unknown network error"))
            else:
                self._latest_release = release
                self._render_release_result(release)
            return False

        def _render_error_state(self, error_msg: str):
            self._clear_body()
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            card.add_css_class("card")
            card.set_margin_top(12)

            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            inner.set_margin_top(20)
            inner.set_margin_bottom(20)
            inner.set_margin_start(20)
            inner.set_margin_end(20)
            card.append(inner)

            disp = Gdk.Display.get_default()
            icon_theme = Gtk.IconTheme.get_for_display(disp) if disp else None
            if icon_theme and icon_theme.has_icon("network-offline-symbolic"):
                icon = Gtk.Image.new_from_icon_name("network-offline-symbolic")
                icon.set_pixel_size(48)
                icon.add_css_class("dim-label")
            else:
                icon = create_app_icon_image(64)
            inner.append(icon)

            heading = Gtk.Label(label=_("Unable to Check for Updates"))
            heading.add_css_class("title-3")
            inner.append(heading)

            detail = Gtk.Label(
                label=_("Could not reach GitHub Releases ({err}). Please check your internet connection.").format(
                    err=error_msg
                )
            )
            detail.set_wrap(True)
            detail.set_justify(Gtk.Justification.CENTER)
            detail.add_css_class("dim-label")
            inner.append(detail)

            btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            btn_row.set_halign(Gtk.Align.CENTER)
            btn_row.set_margin_top(6)

            retry_btn = Gtk.Button(label=_("Try Again"))
            retry_btn.add_css_class("suggested-action")
            retry_btn.add_css_class("pill")
            retry_btn.connect("clicked", lambda *_: self.start_update_check())
            btn_row.append(retry_btn)

            web_btn = Gtk.Button(label=_("Open GitHub Releases"))
            web_btn.add_css_class("pill")
            web_btn.connect("clicked", lambda *_: Gio.AppInfo.launch_default_for_uri(GITHUB_LATEST_HTML_URL, None))
            btn_row.append(web_btn)

            inner.append(btn_row)
            self.body_box.append(card)

        def _render_release_result(self, release: ReleaseInfo):
            self._clear_body()
            update_available = is_newer_version(release.version, self.current_version)
            profile = build_upgrade_profile(release.version, release_assets=release.assets)

            # 1. Hero Status Card
            hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            hero.add_css_class("card")

            hero_in = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            hero_in.set_margin_top(18)
            hero_in.set_margin_bottom(18)
            hero_in.set_margin_start(18)
            hero_in.set_margin_end(18)
            hero.append(hero_in)

            app_icon = create_app_icon_image(72)
            hero_in.append(app_icon)

            if update_available:
                headline_txt = _("Update Available: ReadAloud v{ver}").format(ver=release.version)
                sub_txt = _("Installed: v{cur}  →  Latest: v{lat}").format(
                    cur=self.current_version,
                    lat=release.version,
                )
                if release.published_at:
                    sub_txt += f"  ({release.published_at})"
            else:
                headline_txt = _("ReadAloud is Up to Date")
                sub_txt = _("You are running the latest version (v{cur}).").format(cur=self.current_version)

            headline = Gtk.Label(label=headline_txt)
            headline.add_css_class("title-2")
            headline.set_wrap(True)
            headline.set_justify(Gtk.Justification.CENTER)
            hero_in.append(headline)

            sub_lbl = Gtk.Label(label=sub_txt)
            sub_lbl.add_css_class("dim-label")
            sub_lbl.set_wrap(True)
            sub_lbl.set_justify(Gtk.Justification.CENTER)
            hero_in.append(sub_lbl)

            sys_badge = Gtk.Label(
                label=_("Detected System: {os} ({arch}) • {kind}").format(
                    os=profile.os_label,
                    arch=profile.arch_label,
                    kind=profile.install_type_label,
                )
            )
            sys_badge.add_css_class("caption")
            sys_badge.add_css_class("dim-label")
            hero_in.append(sys_badge)

            rel_link_btn = Gtk.Button(label=_("View Release Page on GitHub"))
            rel_link_btn.add_css_class("flat")
            rel_link_btn.set_halign(Gtk.Align.CENTER)
            rel_link_btn.connect("clicked", lambda *_: Gio.AppInfo.launch_default_for_uri(release.html_url, None))
            hero_in.append(rel_link_btn)

            self.body_box.append(hero)

            # 2. OS-Specific Upgrade Path Cards
            sec_heading = Gtk.Label(
                label=_("Upgrade Options for {os}").format(os=profile.os_label)
                if update_available
                else _("Upgrade Path for {os} (Reference)").format(os=profile.os_label)
            )
            sec_heading.add_css_class("title-4")
            sec_heading.set_halign(Gtk.Align.START)
            self.body_box.append(sec_heading)

            for opt in profile.options:
                self.body_box.append(self._build_option_card(opt, update_available=update_available))

            # 3. Release Notes Card (when present)
            if release.body:
                notes_group = Adw.PreferencesGroup(
                    title=_("What's New in v{ver}").format(ver=release.version)
                )
                notes_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
                notes_card.add_css_class("card")
                notes_card.append(build_formatted_release_notes_widget(release.body))
                notes_group.add(notes_card)
                self.body_box.append(notes_group)

        def _build_option_card(self, opt: UpgradePathOption, update_available: bool) -> Gtk.Widget:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            card.add_css_class("card")

            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            box.set_margin_top(16)
            box.set_margin_bottom(16)
            box.set_margin_start(16)
            box.set_margin_end(16)
            card.append(box)

            title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            t_lbl = Gtk.Label(label=opt.title)
            t_lbl.add_css_class("heading")
            t_lbl.set_halign(Gtk.Align.START)
            t_lbl.set_hexpand(True)
            t_lbl.set_wrap(True)
            t_lbl.set_xalign(0.0)
            title_row.append(t_lbl)

            if opt.recommended:
                rec_pill = Gtk.Label(label=_("Recommended"))
                rec_pill.add_css_class("caption")
                rec_pill.add_css_class("accent")
                title_row.append(rec_pill)

            box.append(title_row)

            sum_lbl = Gtk.Label(label=opt.summary)
            sum_lbl.add_css_class("dim-label")
            sum_lbl.set_wrap(True)
            sum_lbl.set_halign(Gtk.Align.START)
            sum_lbl.set_xalign(0.0)
            box.append(sum_lbl)

            # Numbered steps
            steps_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            for idx, step_text in enumerate(opt.steps, start=1):
                s_lbl = Gtk.Label(label=f"{idx}. {step_text}")
                s_lbl.set_wrap(True)
                s_lbl.set_halign(Gtk.Align.START)
                s_lbl.set_xalign(0.0)
                steps_box.append(s_lbl)
            box.append(steps_box)

            # Copyable CLI command box (if applicable)
            if opt.cli_command:
                cmd_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                cmd_entry = Gtk.Entry()
                cmd_entry.set_editable(False)
                cmd_entry.set_text(opt.cli_command)
                cmd_entry.set_hexpand(True)
                cmd_entry.add_css_class("monospace")
                cmd_row.append(cmd_entry)

                copy_btn = Gtk.Button.new_from_icon_name("edit-copy-symbolic")
                copy_btn.set_tooltip_text(_("Copy Upgrade Command"))

                def _copy_cmd(_b, text=opt.cli_command):
                    disp = Gdk.Display.get_default()
                    if disp:
                        disp.get_clipboard().set(text)
                        self._show_toast(_("Command copied to clipboard"))

                copy_btn.connect("clicked", _copy_cmd)
                cmd_row.append(copy_btn)
                box.append(cmd_row)

            # Downloadable Assets & Progress Area
            if opt.assets:
                dl_status_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                dl_progress = Gtk.ProgressBar()
                dl_progress.set_visible(False)
                dl_status_lbl = Gtk.Label(label="")
                dl_status_lbl.add_css_class("caption")
                dl_status_lbl.add_css_class("dim-label")
                dl_status_lbl.set_halign(Gtk.Align.START)
                dl_status_lbl.set_visible(False)
                dl_status_box.append(dl_progress)
                dl_status_box.append(dl_status_lbl)

                primary_asset = opt.assets[0]
                btn_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                btn_bar.set_margin_top(4)

                size_suffix = f" ({format_byte_size(primary_asset.size_bytes)})" if primary_asset.size_bytes > 0 else ""
                dl_btn = Gtk.Button(label=_("Download {name}{size}").format(name=primary_asset.name, size=size_suffix))
                if opt.recommended and update_available:
                    dl_btn.add_css_class("suggested-action")
                dl_btn.connect(
                    "clicked",
                    lambda b, a=primary_asset, pb=dl_progress, sl=dl_status_lbl: self._start_in_app_download(b, a, pb, sl),
                )
                btn_bar.append(dl_btn)

                browser_btn = Gtk.Button.new_from_icon_name("adw-external-link-symbolic")
                browser_btn.set_tooltip_text(_("Download in Web Browser"))
                browser_btn.connect(
                    "clicked",
                    lambda _b, u=primary_asset.download_url: Gio.AppInfo.launch_default_for_uri(u, None),
                )
                btn_bar.append(browser_btn)
                box.append(btn_bar)

                # Additional split/data slice links (e.g. .001/.002 or -1.bin/-2.bin)
                if len(opt.assets) > 1:
                    extra_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                    for extra in opt.assets[1:]:
                        ex_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                        sz_txt = f" ({format_byte_size(extra.size_bytes)})" if extra.size_bytes > 0 else ""
                        ex_lbl = Gtk.Label(label=f"• {extra.name}{sz_txt}")
                        ex_lbl.add_css_class("caption")
                        ex_lbl.add_css_class("dim-label")
                        ex_lbl.set_halign(Gtk.Align.START)
                        ex_lbl.set_hexpand(True)
                        ex_lbl.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
                        ex_row.append(ex_lbl)

                        ex_btn = Gtk.Button(label=_("Browser Download"))
                        ex_btn.add_css_class("flat")
                        ex_btn.connect(
                            "clicked",
                            lambda _b, u=extra.download_url: Gio.AppInfo.launch_default_for_uri(u, None),
                        )
                        ex_row.append(ex_btn)
                        extra_box.append(ex_row)
                    box.append(extra_box)

                box.append(dl_status_box)

            return card

        def _start_in_app_download(
            self,
            button: Gtk.Button,
            asset: ReleaseAsset,
            progress_bar: Gtk.ProgressBar,
            status_label: Gtk.Label,
        ):
            if getattr(button, "_downloaded_folder_uri", None):
                Gio.AppInfo.launch_default_for_uri(button._downloaded_folder_uri, None)
                return

            self._cancel_download.clear()
            button.set_sensitive(False)
            progress_bar.set_fraction(0.0)
            progress_bar.set_visible(True)
            status_label.set_text(_("Starting download…"))
            status_label.set_visible(True)

            last_ui_update = [0.0]

            def _on_prog(done: int, total: int, bps: float):
                now = time.monotonic()
                if now - last_ui_update[0] < 0.1 and (total <= 0 or done < total):
                    return
                last_ui_update[0] = now
                frac = min(1.0, done / float(total)) if total > 0 else 0.0
                speed_str = f"{format_byte_size(int(bps))}/s" if bps > 0 else ""
                if total > 0:
                    txt = f"{format_byte_size(done)} / {format_byte_size(total)} ({int(frac * 100)}%)  •  {speed_str}"
                else:
                    txt = f"{format_byte_size(done)}  •  {speed_str}"
                GLib.idle_add(self._update_dl_widgets, progress_bar, status_label, frac, txt)

            def _worker():
                try:
                    saved_path = download_release_asset(
                        asset,
                        cancel_event=self._cancel_download,
                        on_progress=_on_prog,
                    )
                    GLib.idle_add(self._on_download_finished, button, progress_bar, status_label, saved_path, None)
                except Exception as exc:
                    GLib.idle_add(self._on_download_finished, button, progress_bar, status_label, None, str(exc))

            threading.Thread(target=_worker, daemon=True).start()

        def _update_dl_widgets(self, pb: Gtk.ProgressBar, lbl: Gtk.Label, frac: float, txt: str):
            if not self._closed:
                pb.set_fraction(frac)
                lbl.set_text(txt)
            return False

        def _on_download_finished(
            self,
            button: Gtk.Button,
            pb: Gtk.ProgressBar,
            lbl: Gtk.Label,
            saved_path: Path | None,
            err: str | None,
        ):
            if self._closed:
                return False
            button.set_sensitive(True)
            if err or saved_path is None:
                pb.set_visible(False)
                lbl.set_text(_("Download failed: {err}").format(err=err))
            else:
                pb.set_fraction(1.0)
                lbl.set_text(_("Saved to {path}").format(path=str(saved_path)))
                self._show_toast(_("Downloaded {name} to Downloads").format(name=saved_path.name))
                button._downloaded_folder_uri = saved_path.parent.as_uri()
                button.set_label(_("Open Downloads Folder"))
            return False
