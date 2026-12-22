# paths.py
#
# Copyright 2025-2026 Walter Bernard / zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import sys
from pathlib import Path

try:
    from gi.repository import GLib
    HAS_GLIB = True
except ImportError:
    HAS_GLIB = False


def is_frozen() -> bool:
    """Check whether the application is running inside a PyInstaller frozen bundle."""
    return getattr(sys, "frozen", False)


def get_app_dir() -> Path:
    """
    Returns the root directory where application files are located.
    - In a frozen PyInstaller bundle: sys._MEIPASS or directory of sys.executable
    - In normal Python execution: the repository or package root
    """
    if is_frozen():
        if hasattr(sys, "_MEIPASS"):
            return Path(sys._MEIPASS)
        exe = str(sys.executable)
        if "\\" in exe:
            return Path(exe.rsplit("\\", 1)[0])
        return Path(exe).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_executable_dir() -> Path:
    """
    Returns the directory where the binary or script was launched from.
    - When frozen: directory containing ReadAloud.exe
    - When unfrozen: repository root
    """
    if is_frozen():
        exe = str(sys.executable)
        if "\\" in exe:
            return Path(exe.rsplit("\\", 1)[0])
        return Path(exe).resolve().parent
    return Path(__file__).resolve().parent.parent



def get_user_data_dir() -> Path:
    """
    Returns the user data directory for settings, custom models, and cache.
    - On Windows: %LOCALAPPDATA%/ReadAloud or GLib.get_user_data_dir()
    - On Linux: ~/.local/share/ReadAloud or GLib.get_user_data_dir()
    """
    if sys.platform != "win32" and HAS_GLIB:
        try:
            return Path(GLib.get_user_data_dir())
        except Exception:
            pass

    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return Path(local_app_data) / "ReadAloud"
        return Path.home() / "AppData" / "Local" / "ReadAloud"

    # Default POSIX fallback (XDG spec requires ignoring relative XDG_DATA_HOME values)
    xdg_data = os.environ.get("XDG_DATA_HOME")
    if xdg_data and Path(xdg_data).is_absolute():
        return Path(xdg_data) / "ReadAloud"
    return Path.home() / ".local" / "share" / "ReadAloud"


def get_app_data_dir() -> Path:
    """
    Returns an app-scoped writable data directory for ReadAloud files
    (settings.json, session.json, session_marker.json, error.log, custom models).

    - On Windows: %LOCALAPPDATA%/ReadAloud
    - Inside Flatpak: ~/.var/app/im.zackarious.ReadAloud/data (already app-scoped)
    - On native Linux / AppImage: ~/.local/share/readaloud (matches AppImage launcher)
    - On macOS: ~/Library/Application Support/ReadAloud
    """
    user_data = get_user_data_dir()
    name_low = user_data.name.lower()
    if name_low == "readaloud":
        return user_data
    # Flatpak XDG_DATA_HOME (~/.var/app/<app-id>/data) is already sandboxed per-app
    if sys.platform != "win32" and name_low == "data" and "im.zackarious.ReadAloud" in str(user_data):
        return user_data
    if sys.platform == "darwin":
        return user_data / "ReadAloud"
    return user_data / "readaloud"


def get_user_data_file_path(filename: str, for_write: bool = False) -> Path:
    """
    Resolves a per-user data file (e.g. settings.json, session.json) inside the
    app-scoped directory while falling back to alternate-cased or legacy root
    ~/.local/share/<filename> paths when reading.
    """
    app_dir = get_app_data_dir()
    primary = app_dir / filename
    if for_write:
        return primary

    candidates = [primary]
    if sys.platform != "win32":
        if app_dir.name == "readaloud":
            candidates.append(app_dir.parent / "ReadAloud" / filename)
        elif app_dir.name == "ReadAloud":
            candidates.append(app_dir.parent / "readaloud" / filename)

    legacy_root = get_user_data_dir() / filename
    if legacy_root != primary:
        candidates.append(legacy_root)

    for cand in candidates:
        try:
            if cand.is_file():
                return cand
        except OSError:
            continue
    return primary


def get_model_search_paths() -> list[Path]:
    """
    Returns ordered list of candidate search directories for Piper ONNX voice models.
    Supports Windows portable layout (models/ next to .exe), Windows user data,
    PyInstaller bundled models, Linux AppImage/Flatpak paths (both casings),
    macOS Application Support, and user home directories.
    """
    paths = []
    seen = set()

    def add_path(p: Path | None):
        if p is None:
            return
        try:
            p_resolved = p.resolve() if p.exists() else p
        except OSError:
            p_resolved = p
        p_str = str(p_resolved)
        if p_str not in seen:
            seen.add(p_str)
            paths.append(p_resolved)

    # 1. Models folder directly next to the executable (Windows portable / onedir mode)
    add_path(get_executable_dir() / "models")

    # 2. Bundled models inside PyInstaller internal directory
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        add_path(Path(sys._MEIPASS) / "models")

    # 3. User data directory models (e.g. %LOCALAPPDATA%/models, ~/.local/share/readaloud/models,
    #    or legacy capitalized ~/.local/share/ReadAloud/models on case-sensitive Linux filesystems)
    user_data = get_user_data_dir()
    add_path(user_data / "models")
    if user_data.name.lower() != "readaloud":
        add_path(user_data / "readaloud" / "models")
        add_path(user_data / "ReadAloud" / "models")
    elif sys.platform != "win32":
        alt_name = "ReadAloud" if user_data.name == "readaloud" else "readaloud"
        add_path(user_data.parent / alt_name / "models")

    # 4. Source tree models (development mode)
    repo_root = Path(__file__).resolve().parent.parent
    add_path(repo_root / "models")

    # 5. User home directory models (both lowercase and capitalized casings)
    add_path(Path.home() / "readaloud" / "models")
    add_path(Path.home() / "ReadAloud" / "models")

    # 6. macOS Application Support directories
    if sys.platform == "darwin":
        mac_support = Path.home() / "Library" / "Application Support"
        add_path(mac_support / "ReadAloud" / "models")
        add_path(mac_support / "readaloud" / "models")

    # 7. Linux / Debian / Flatpak system directories (safe no-op on Windows)
    if sys.platform != "win32":
        appdir = os.environ.get("APPDIR")
        if appdir:
            add_path(Path(appdir) / "usr" / "share" / "readaloud" / "models")
        add_path(Path("/usr/share/readaloud/models"))
        add_path(Path("/usr/local/share/readaloud/models"))
        add_path(Path("/app/share/readaloud/models"))
        flatpak_data = Path.home() / ".var" / "app" / "im.zackarious.ReadAloud" / "data"
        add_path(flatpak_data / "models")
        add_path(flatpak_data / "readaloud" / "models")
        add_path(flatpak_data / "ReadAloud" / "models")

    return paths


def get_resource_bundle_path() -> Path | None:
    """
    Locates the compiled readaloud.gresource bundle.
    """
    candidates = []

    # Inside AppImage bundle
    appdir = os.environ.get("APPDIR")
    if appdir:
        candidates.append(Path(appdir) / "usr" / "share" / "readaloud" / "readaloud.gresource")

    candidates.extend([
        # Inside PyInstaller bundle
        get_app_dir() / "readaloud.gresource",
        get_executable_dir() / "readaloud.gresource",
        get_app_dir() / "src" / "readaloud.gresource",
        get_executable_dir() / "_internal" / "readaloud.gresource",
        # Source tree build directories
        Path(__file__).resolve().parent.parent / "build" / "src" / "readaloud.gresource",
        Path(__file__).resolve().parent.parent / "build-dir" / "readaloud.gresource",
        Path(__file__).resolve().parent.parent / "src" / "readaloud.gresource",
        # Flatpak / system install paths
        Path("/app/share/readaloud/readaloud.gresource"),
        Path("/usr/share/readaloud/readaloud.gresource"),
        Path("/usr/local/share/readaloud/readaloud.gresource"),
    ])

    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def get_espeak_data_dir() -> Path | None:
    """
    Locates the espeak-ng-data phoneme table directory required by Piper phonemization.
    Prevents silent native C exit(1) when loading Piper models.
    """
    # 1. Environment variable override
    for env_var in ("ESPEAK_DATA_PATH", "ESPEAK_DATA_DIR"):
        env_val = os.environ.get(env_var)
        if env_val:
            p = Path(env_val)
            try:
                if p.is_dir() and (p / "phontab").is_file():
                    return p
                # In case env_val points to parent directory containing espeak-ng-data
                if (p / "espeak-ng-data" / "phontab").is_file():
                    return p / "espeak-ng-data"
            except OSError:
                continue

    candidates = []

    if is_frozen():
        candidates.extend([
            get_app_dir() / "piper" / "espeak-ng-data",
            get_app_dir() / "_internal" / "piper" / "espeak-ng-data",
            get_executable_dir() / "_internal" / "piper" / "espeak-ng-data",
            get_executable_dir() / "piper" / "espeak-ng-data",
            get_app_dir() / "espeak-ng-data",
            get_app_dir() / "_internal" / "espeak-ng-data",
            get_executable_dir() / "espeak-ng-data",
            get_executable_dir() / "_internal" / "espeak-ng-data",
        ])

    # Development mode: inspect piper package location
    try:
        import piper
        piper_pkg_dir = Path(piper.__file__).resolve().parent
        candidates.extend([
            piper_pkg_dir / "espeak-ng-data",
            piper_pkg_dir.parent / "piper" / "espeak-ng-data",
            piper_pkg_dir.parent / "espeak-ng-data",
        ])
    except Exception:
        pass

    # Standard system or local directories
    candidates.extend([
        Path.home() / ".local" / "share" / "espeak-ng-data",
        Path("/usr/share/espeak-ng-data"),
        Path("/usr/lib/x86_64-linux-gnu/espeak-ng-data"),
        Path("/usr/lib/espeak-ng-data"),
        Path("/app/share/espeak-ng-data"),
    ])

    seen = set()
    for c in candidates:
        c_str = str(c)
        if c_str in seen:
            continue
        seen.add(c_str)
        try:
            if c.is_dir() and (c / "phontab").is_file():
                return c
        except OSError:
            continue

    return None

