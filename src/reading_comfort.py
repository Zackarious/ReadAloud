# src/reading_comfort.py
#
# Copyright 2025-2026 Walter Bernard / zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Offline Accessibility & Reading Comfort utilities for ReadAloud.

Provides:
1. Cross-platform runtime registration of the bundled offline OpenDyslexic font
   (Linux Fontconfig, Windows GDI FR_PRIVATE, macOS CoreText, plus GResource
   extraction fallback) with zero internet/CDN dependency.
2. Dyslexia-friendly reading spacing presets (Standard, Relaxed, Extra Wide).
3. Low-glare paper tint palettes (System Default, Warm Cream, Classic Sepia,
   Soft Sage, Calm Sky, Warm Night) preserving high contrast with ReadAloud's
   #f6d32d word-by-word highlighter.
4. Full-Screen Focus Mode column geometry and GTK4 CSS generation.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import sys
from pathlib import Path

from .paths import get_app_dir, get_executable_dir, get_user_data_dir

DYSLEXIA_FONT_FAMILY = "OpenDyslexic"
BUNDLED_DYSLEXIA_FONTS = (
    "OpenDyslexic-Regular.otf",
    "OpenDyslexic-Bold.otf",
)

SPACING_NORMAL = "normal"
SPACING_RELAXED = "relaxed"
SPACING_WIDE = "wide"

SPACING_PRESETS: dict[str, dict[str, object]] = {
    SPACING_NORMAL: {
        "id": SPACING_NORMAL,
        "label": "Standard",
        "line_height": None,
        "letter_spacing_em": 0.0,
        "pixels_above_lines": 0,
        "pixels_below_lines": 0,
        "pixels_inside_wrap": 0,
    },
    SPACING_RELAXED: {
        "id": SPACING_RELAXED,
        "label": "Relaxed",
        "line_height": 1.75,
        "letter_spacing_em": 0.035,
        "pixels_above_lines": 4,
        "pixels_below_lines": 6,
        "pixels_inside_wrap": 6,
    },
    SPACING_WIDE: {
        "id": SPACING_WIDE,
        "label": "Wide",
        "line_height": 1.95,
        "letter_spacing_em": 0.06,
        "pixels_above_lines": 7,
        "pixels_below_lines": 10,
        "pixels_inside_wrap": 10,
    },
}

TINT_DEFAULT = "default"
TINT_CREAM = "cream"
TINT_SEPIA = "sepia"
TINT_SAGE = "sage"
TINT_SKY = "sky"
TINT_NIGHT = "night"

PAPER_TINTS: dict[str, dict[str, str | None]] = {
    TINT_DEFAULT: {
        "id": TINT_DEFAULT,
        "label": "System Default",
        "subtitle": "Matches your desktop light or dark theme",
        "bg": None,
        "fg": None,
        "selection_bg": None,
        "selection_fg": None,
        "swatch_bg": "#F6F5F4",
        "swatch_fg": "#241F31",
        "swatch_border": "#9A9996",
    },
    TINT_CREAM: {
        "id": TINT_CREAM,
        "label": "Warm Cream",
        "subtitle": "Soft ivory paper that reduces harsh white glare",
        "bg": "#FAF4E6",
        "fg": "#26221B",
        "selection_bg": "#DFCEAA",
        "selection_fg": "#181510",
        "swatch_bg": "#FAF4E6",
        "swatch_fg": "#26221B",
        "swatch_border": "#C9BC9C",
    },
    TINT_SEPIA: {
        "id": TINT_SEPIA,
        "label": "Classic Sepia",
        "subtitle": "Warm book-like parchment for long reading sessions",
        "bg": "#F1E3C9",
        "fg": "#362819",
        "selection_bg": "#D5BC93",
        "selection_fg": "#22180E",
        "swatch_bg": "#F1E3C9",
        "swatch_fg": "#362819",
        "swatch_border": "#BEA782",
    },
    TINT_SAGE: {
        "id": TINT_SAGE,
        "label": "Soft Sage",
        "subtitle": "Calming pastel green to ease visual stress",
        "bg": "#E6EFE6",
        "fg": "#1D2B20",
        "selection_bg": "#BFD6C1",
        "selection_fg": "#111B13",
        "swatch_bg": "#E6EFE6",
        "swatch_fg": "#1D2B20",
        "swatch_border": "#9FB8A1",
    },
    TINT_SKY: {
        "id": TINT_SKY,
        "label": "Calm Sky",
        "subtitle": "Gentle cool blue tint to help stabilize text lines",
        "bg": "#E7F0F8",
        "fg": "#1A2736",
        "selection_bg": "#BDD3E8",
        "selection_fg": "#0F1822",
        "swatch_bg": "#E7F0F8",
        "swatch_fg": "#1A2736",
        "swatch_border": "#9CB7D1",
    },
    TINT_NIGHT: {
        "id": TINT_NIGHT,
        "label": "Warm Night",
        "subtitle": "Low-blue-light dark charcoal with warm cream ink",
        "bg": "#1E1C19",
        "fg": "#E6DEC8",
        "selection_bg": "#4A4338",
        "selection_fg": "#FAF4E6",
        "swatch_bg": "#1E1C19",
        "swatch_fg": "#E6DEC8",
        "swatch_border": "#5C5447",
    },
}

_REGISTERED_FONT_PATHS: set[str] = set()


def normalize_spacing_mode(mode: object) -> str:
    """Normalizes a reading spacing mode identifier."""
    if isinstance(mode, str):
        cleaned = mode.strip().lower()
        if cleaned in SPACING_PRESETS:
            return cleaned
    return SPACING_NORMAL


def normalize_paper_tint(tint: object) -> str:
    """Normalizes a low-glare paper tint identifier."""
    if isinstance(tint, str):
        cleaned = tint.strip().lower()
        if cleaned in PAPER_TINTS:
            return cleaned
    return TINT_DEFAULT


def get_spacing_preset(mode: object) -> dict[str, object]:
    """Returns the spacing configuration dictionary for *mode*."""
    return SPACING_PRESETS[normalize_spacing_mode(mode)]


def get_paper_tint_preset(tint: object) -> dict[str, str | None]:
    """Returns the paper tint configuration dictionary for *tint*."""
    return PAPER_TINTS[normalize_paper_tint(tint)]


def _candidate_font_directories() -> list[Path]:
    """Returns ordered candidate directories where bundled font files may live."""
    here = Path(__file__).resolve().parent
    candidates = [
        here / "fonts",
        here.parent / "src" / "fonts",
        here.parent / "fonts",
        get_app_dir() / "fonts",
        get_app_dir() / "src" / "fonts",
        get_app_dir() / "_internal" / "fonts",
        get_executable_dir() / "fonts",
        get_executable_dir() / "_internal" / "fonts",
    ]

    if sys.platform != "win32":
        appdir = os.environ.get("APPDIR")
        if appdir:
            app_path = Path(appdir)
            candidates.extend([
                app_path / "usr" / "share" / "readaloud" / "readaloud" / "fonts",
                app_path / "usr" / "share" / "readaloud" / "fonts",
            ])
        candidates.extend([
            Path("/app/share/readaloud/readaloud/fonts"),
            Path("/app/share/readaloud/fonts"),
            Path("/usr/share/readaloud/readaloud/fonts"),
            Path("/usr/share/readaloud/fonts"),
            Path("/usr/local/share/readaloud/readaloud/fonts"),
            Path("/usr/local/share/readaloud/fonts"),
        ])

    return candidates


def _extract_fonts_from_gresource() -> list[Path]:
    """Fallback that materializes bundled fonts from Gio.Resource into user cache."""
    extracted: list[Path] = []
    try:
        from gi.repository import Gio
    except Exception:
        return extracted

    target_dir = get_user_data_dir() / "fonts"
    for fname in BUNDLED_DYSLEXIA_FONTS:
        res_path = f"/im/zackarious/ReadAloud/fonts/{fname}"
        dest = target_dir / fname
        if dest.is_file() and dest.stat().st_size > 1024:
            extracted.append(dest)
            continue
        try:
            gbytes = Gio.resources_lookup_data(res_path, Gio.ResourceLookupFlags.NONE)
            raw = gbytes.get_data()
            if raw:
                target_dir.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
                extracted.append(dest)
        except Exception:
            continue
    return extracted


def get_bundled_font_paths() -> list[Path]:
    """Locates the bundled OpenDyslexic OTF files on disk or via GResource fallback."""
    found: dict[str, Path] = {}
    for directory in _candidate_font_directories():
        if not directory.is_dir():
            continue
        for fname in BUNDLED_DYSLEXIA_FONTS:
            if fname not in found:
                candidate = directory / fname
                if candidate.is_file():
                    found[fname] = candidate
        if len(found) == len(BUNDLED_DYSLEXIA_FONTS):
            break

    if len(found) < len(BUNDLED_DYSLEXIA_FONTS):
        for extracted in _extract_fonts_from_gresource():
            if extracted.name not in found:
                found[extracted.name] = extracted

    return [found[fname] for fname in BUNDLED_DYSLEXIA_FONTS if fname in found]


def _register_font_fontconfig(font_paths: list[Path]) -> bool:
    """Registers font files with libfontconfig for the current process."""
    lib_candidates = []
    found_lib = ctypes.util.find_library("fontconfig")
    if found_lib:
        lib_candidates.append(found_lib)
    if sys.platform == "win32":
        lib_candidates.extend(["libfontconfig-1.dll", "fontconfig.dll"])
    elif sys.platform == "darwin":
        lib_candidates.extend(["libfontconfig.1.dylib", "/opt/homebrew/lib/libfontconfig.1.dylib"])
    else:
        lib_candidates.extend(["libfontconfig.so.1", "libfontconfig.so"])

    fc = None
    for lib_name in lib_candidates:
        try:
            fc = ctypes.CDLL(lib_name)
            break
        except Exception:
            continue

    if fc is None or not hasattr(fc, "FcConfigAppFontAddFile"):
        return False

    try:
        fc.FcConfigGetCurrent.argtypes = []
        fc.FcConfigGetCurrent.restype = ctypes.c_void_p
        fc.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        fc.FcConfigAppFontAddFile.restype = ctypes.c_int

        config = fc.FcConfigGetCurrent()
        ok = False
        for path in font_paths:
            encoded = os.fsencode(str(path))
            if fc.FcConfigAppFontAddFile(config, encoded) != 0:
                ok = True
        return ok
    except Exception:
        return False


def _register_font_windows_gdi(font_paths: list[Path]) -> bool:
    """Registers font files privately for the current Windows process via GDI."""
    if sys.platform != "win32" or not hasattr(ctypes, "windll"):
        return False
    try:
        gdi32 = ctypes.windll.gdi32
        add_font = gdi32.AddFontResourceExW
        add_font.argtypes = [ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_void_p]
        add_font.restype = ctypes.c_int
        FR_PRIVATE = 0x10
        ok = False
        for path in font_paths:
            if add_font(str(path), FR_PRIVATE, None) > 0:
                ok = True
        return ok
    except Exception:
        return False


def _register_font_macos_coretext(font_paths: list[Path]) -> bool:
    """Registers font files for the current macOS process via CoreText."""
    if sys.platform != "darwin":
        return False
    try:
        cf = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        ct = ctypes.CDLL("/System/Library/Frameworks/CoreText.framework/CoreText")

        cf.CFURLCreateFromFileSystemRepresentation.argtypes = [
            ctypes.c_void_p,
            ctypes.c_char_p,
            ctypes.c_long,
            ctypes.c_bool,
        ]
        cf.CFURLCreateFromFileSystemRepresentation.restype = ctypes.c_void_p
        cf.CFRelease.argtypes = [ctypes.c_void_p]
        cf.CFRelease.restype = None

        ct.CTFontManagerRegisterFontsForURL.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_void_p,
        ]
        ct.CTFontManagerRegisterFontsForURL.restype = ctypes.c_bool

        kCTFontManagerScopeProcess = 1
        ok = False
        for path in font_paths:
            raw = os.fsencode(str(path))
            url = cf.CFURLCreateFromFileSystemRepresentation(None, raw, len(raw), False)
            if url:
                try:
                    if ct.CTFontManagerRegisterFontsForURL(url, kCTFontManagerScopeProcess, None):
                        ok = True
                finally:
                    cf.CFRelease(url)
        return ok
    except Exception:
        return False


def _notify_pango_font_map_changed() -> None:
    """Notifies PangoCairo that application fonts were registered."""
    try:
        import gi
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import PangoCairo
        font_map = PangoCairo.FontMap.get_default()
        if font_map is not None and hasattr(font_map, "config_changed"):
            font_map.config_changed()
    except Exception:
        pass


def register_bundled_fonts(force: bool = False) -> bool:
    """Registers bundled offline OpenDyslexic fonts with the host font subsystem."""
    font_paths = get_bundled_font_paths()
    if not font_paths:
        return False

    pending = [
        p for p in font_paths
        if force or str(p) not in _REGISTERED_FONT_PATHS
    ]
    if not pending:
        return True

    registered = False
    if sys.platform == "win32":
        if _register_font_windows_gdi(pending):
            registered = True
    elif sys.platform == "darwin":
        if _register_font_macos_coretext(pending):
            registered = True

    if _register_font_fontconfig(pending):
        registered = True

    if registered:
        for p in pending:
            _REGISTERED_FONT_PATHS.add(str(p))
        _notify_pango_font_map_changed()

    return registered


def is_dyslexia_font_available() -> bool:
    """Returns True if OpenDyslexic is registered and visible to Pango."""
    register_bundled_fonts()
    try:
        import gi
        gi.require_version("PangoCairo", "1.0")
        from gi.repository import PangoCairo
        font_map = PangoCairo.FontMap.get_default()
        if font_map is not None:
            for fam in font_map.list_families():
                if DYSLEXIA_FONT_FAMILY.lower() in fam.get_name().lower():
                    return True
    except Exception:
        pass
    return len(get_bundled_font_paths()) > 0


def compute_focus_horizontal_margin(
    window_width: int,
    max_column_width: int = 860,
    min_margin: int = 28,
) -> int:
    """Computes symmetric horizontal margins for a centered Focus Mode book column."""
    if window_width <= 0:
        return max(min_margin, 48)
    extra = window_width - max_column_width
    if extra <= min_margin * 2:
        return min_margin
    return max(min_margin, extra // 2)


def build_reading_comfort_css(
    zoom_percent: int = 130,
    dyslexia_font: bool = False,
    spacing_mode: str = SPACING_NORMAL,
    paper_tint: str = TINT_DEFAULT,
    focus_mode: bool = False,
) -> str:
    """Builds GTK4-valid CSS applying text zoom, OpenDyslexic typography, spacing, and low-glare paper tints."""
    clamped_zoom = max(70, min(int(zoom_percent), 1000))
    norm_spacing = normalize_spacing_mode(spacing_mode)
    norm_tint = normalize_paper_tint(paper_tint)

    spacing = SPACING_PRESETS[norm_spacing]
    tint = PAPER_TINTS[norm_tint]

    text_props = [f"font-size: {clamped_zoom}%;"]
    if dyslexia_font:
        text_props.append(f'font-family: "{DYSLEXIA_FONT_FAMILY}", "Comic Sans MS", sans-serif;')

    line_height = spacing.get("line_height")
    if line_height is not None:
        text_props.append(f"line-height: {line_height};")

    letter_spacing = float(spacing.get("letter_spacing_em") or 0.0)
    if letter_spacing > 0:
        text_props.append(f"letter-spacing: {letter_spacing:.3f}em;")

    props_joined = " ".join(text_props)
    rules = [
        f".zoomable-text text, .zoomable-text {{ {props_joined} }}",
        f'.dyslexia-font-active .zoomable-text text, .dyslexia-font-active .zoomable-text {{ font-family: "{DYSLEXIA_FONT_FAMILY}", "Comic Sans MS", sans-serif; }}',
        ".spacing-relaxed .zoomable-text text, .spacing-relaxed .zoomable-text { line-height: 1.75; letter-spacing: 0.035em; }",
        ".spacing-wide .zoomable-text text, .spacing-wide .zoomable-text { line-height: 1.95; letter-spacing: 0.060em; }",
    ]

    # Include rules for all non-default paper tints scoped by .paper-tint-<id> class so switching tints is instant
    for t_id, t_meta in PAPER_TINTS.items():
        bg = t_meta.get("bg")
        fg = t_meta.get("fg")
        sel_bg = t_meta.get("selection_bg")
        sel_fg = t_meta.get("selection_fg")
        if not (bg and fg):
            continue
        tint_cls = f"paper-tint-{t_id}"
        rules.append(
            f"""
            .{tint_cls} .reading-surface,
            .{tint_cls} .reading-surface tabview,
            .{tint_cls} .reading-surface scrolledwindow,
            .{tint_cls} .reading-surface textview.zoomable-text,
            .{tint_cls} .reading-surface textview.zoomable-text text,
            .{tint_cls} textview.zoomable-text,
            .{tint_cls} textview.view.zoomable-text,
            .{tint_cls} textview.zoomable-text > text,
            .{tint_cls} textview.zoomable-text text,
            .reading-surface.{tint_cls},
            .reading-surface.{tint_cls} tabview,
            .reading-surface.{tint_cls} scrolledwindow,
            .reading-surface.{tint_cls} textview.zoomable-text,
            .reading-surface.{tint_cls} textview.zoomable-text text {{
                background-color: {bg};
                background-image: none;
                color: {fg};
                caret-color: {fg};
            }}
            .{tint_cls} .reading-surface .drag-drop-card,
            .reading-surface.{tint_cls} .drag-drop-card {{
                background-color: alpha({bg}, 0.94);
                color: {fg};
                border-color: alpha({fg}, 0.30);
            }}
            .{tint_cls} .reading-surface .drag-drop-desc,
            .{tint_cls} .reading-surface .drag-drop-card label,
            .reading-surface.{tint_cls} .drag-drop-desc,
            .reading-surface.{tint_cls} .drag-drop-card label {{
                color: {fg};
            }}
            .{tint_cls} .reading-surface .drop-formats-bubble,
            .reading-surface.{tint_cls} .drop-formats-bubble {{
                background-color: alpha({fg}, 0.05);
                border-color: alpha({fg}, 0.18);
            }}
            .{tint_cls} .reading-surface .drop-format-chip,
            .reading-surface.{tint_cls} .drop-format-chip {{
                background-color: alpha({fg}, 0.08);
                border-color: alpha({fg}, 0.18);
                color: {fg};
            }}
            window.focus-mode-active.{tint_cls} .focus-bottom-area {{
                background-color: {bg};
                color: {fg};
                border-top: 1px solid alpha({fg}, 0.12);
            }}
            """
        )
        if sel_bg and sel_fg:
            rules.append(
                f"""
                .{tint_cls} textview.zoomable-text text selection,
                .{tint_cls} textview.zoomable-text:focus text selection {{
                    background-color: {sel_bg};
                    color: {sel_fg};
                }}
                """
            )

    return "\n".join(rules)
