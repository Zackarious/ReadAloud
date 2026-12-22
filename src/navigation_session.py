# src/navigation_session.py
#
# Copyright 2025-2026 Walter Bernard / zackarious
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""Navigation & Session Continuity utilities for ReadAloud.

Provides:
1. Live word counting, speaking duration estimation, and playback clock formatting
   (percentage, elapsed time, total duration, and remaining time).
2. Character-offset-to-word-timing lookup and word-start snapping for instant
   Click-Any-Word live playback jumping and timeline scrubbing.
3. Loop playback & configurable silence gap normalization (0-600 seconds).
4. Atomic persistent workspace session & reading bookmark serialization across
   application restarts (session.json).
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
from pathlib import Path

from .paths import get_user_data_file_path

_WORD_RE = re.compile(r"\b[\w']+\b|\S+", re.UNICODE)
_ALNUM_RE = re.compile(r"\w", re.UNICODE)

MIN_LOOP_GAP_SECONDS = 0
MAX_LOOP_GAP_SECONDS = 600
DEFAULT_BASE_WPM = 155.0


def count_words(text: str | None) -> int:
    """Counts spoken prose words in *text*."""
    if not isinstance(text, str) or not text.strip():
        return 0
    count = 0
    for match in re.finditer(r"\S+", text):
        token = match.group(0)
        if _ALNUM_RE.search(token):
            count += 1
    return count


def estimate_speaking_seconds(
    word_count: int,
    speed_multiplier: float = 1.0,
    base_wpm: float = DEFAULT_BASE_WPM,
) -> float:
    """Estimates total speaking duration in seconds for *word_count* at *speed_multiplier*."""
    words = max(0, int(word_count))
    if words == 0:
        return 0.0
    safe_speed = max(0.1, float(speed_multiplier or 1.0))
    safe_wpm = max(40.0, float(base_wpm or DEFAULT_BASE_WPM))
    # Piper length_scale = 0.8 / safe_speed; normalize relative to 0.8 normal baseline
    effective_wpm = safe_wpm * (safe_speed / 0.8)
    return max(1.0, (words / effective_wpm) * 60.0)


def format_duration_clock(seconds: float | int | None) -> str:
    """Formats *seconds* as MM:SS (under 1 hour) or HH:MM:SS (1 hour+)."""
    if seconds is None or not isinstance(seconds, (int, float)) or math.isnan(seconds) or seconds < 0:
        seconds = 0.0
    total = int(round(max(0.0, float(seconds))))
    hours, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def format_idle_stats_label(
    word_count: int,
    estimated_seconds: float,
    bookmark_offset: int = 0,
    total_chars: int = 0,
) -> str:
    """Formats the idle status strip summary (word count, estimated duration, and optional bookmark %)."""
    words = max(0, int(word_count))
    word_noun = "word" if words == 1 else "words"
    if words == 0:
        return "0 words"

    parts = [f"{words:,} {word_noun}", f"~{format_duration_clock(estimated_seconds)}"]
    if bookmark_offset > 0 and total_chars > 0 and bookmark_offset < total_chars:
        pct = min(99, max(1, int(round((bookmark_offset / float(total_chars)) * 100))))
        parts.append(f"Bookmarked {pct}%")
    return " · ".join(parts)


def format_active_playback_clock(
    elapsed_seconds: float,
    total_seconds: float,
    is_paused: bool = False,
) -> str:
    """Formats active playback percentage, elapsed time, total duration, and remaining time."""
    elapsed = max(0.0, float(elapsed_seconds or 0.0))
    total = max(elapsed, float(total_seconds or 0.0))
    if total <= 0.001:
        pct = 0
        remaining = 0.0
    else:
        pct = min(100, max(0, int(round((elapsed / total) * 100.0))))
        remaining = max(0.0, total - elapsed)

    prefix = f"Paused {pct}%" if is_paused else f"{pct}%"
    return (
        f"{prefix} · {format_duration_clock(elapsed)} / {format_duration_clock(total)} "
        f"(-{format_duration_clock(remaining)})"
    )


def clamp_volume(volume: object, default: float = 1.0) -> float:
    """Clamps a volume float to [0.0, 1.0]."""
    try:
        val = float(volume)
        if math.isnan(val):
            return default
        return max(0.0, min(1.0, val))
    except (TypeError, ValueError):
        return default


def clamp_loop_gap_seconds(seconds: object, default: int = 2) -> int:
    """Clamps loop replay silence gap to [0, 600] integer seconds."""
    try:
        val = int(round(float(seconds)))
        return max(MIN_LOOP_GAP_SECONDS, min(MAX_LOOP_GAP_SECONDS, val))
    except (TypeError, ValueError):
        return default


def snap_buffer_offset_to_word_start(text: str, char_offset: int) -> int:
    """Snaps an arbitrary character index inside *text* to the beginning of the clicked or next word."""
    if not text:
        return 0
    n = len(text)
    idx = max(0, min(int(char_offset), n))
    if idx >= n:
        idx = n - 1

    # If clicked on whitespace, advance to the start of the next word on or after idx
    if text[idx].isspace():
        forward = idx
        while forward < n and text[forward].isspace():
            forward += 1
        if forward < n:
            return forward
        # Only trailing whitespace left: snap backward to the last word
        backward = idx - 1
        while backward >= 0 and text[backward].isspace():
            backward -= 1
        if backward < 0:
            return 0
        idx = backward

    # Walk backward to word boundary (whitespace)
    while idx > 0 and not text[idx - 1].isspace():
        idx -= 1
    return idx


def find_word_timing_at_char_offset(
    word_timings: list[dict] | None,
    char_offset: int,
) -> dict | None:
    """Finds the synthesized word timing entry covering or immediately following *char_offset*.

    Returns None if *char_offset* lies before the Reader's first word or beyond its last
    currently synthesized word (indicating the caller should re-stream from *char_offset*).
    """
    if not word_timings:
        return None

    first_start = int(word_timings[0].get("start_char", 0))
    last_end = int(word_timings[-1].get("end_char", 0))
    target = int(char_offset)

    if target < first_start or target >= last_end:
        return None

    # Binary search for word span containing or immediately following target
    low = 0
    high = len(word_timings) - 1
    candidate = None
    while low <= high:
        mid = (low + high) // 2
        w = word_timings[mid]
        w_start = int(w.get("start_char", 0))
        w_end = int(w.get("end_char", 0))
        if w_start <= target < w_end:
            return w
        if w_start > target:
            candidate = w
            high = mid - 1
        else:
            low = mid + 1

    return candidate


def get_default_session_path(for_write: bool = False) -> Path:
    """Returns the default user workspace session file path (session.json)."""
    return get_user_data_file_path("session.json", for_write=for_write)


def save_workspace_session(
    tabs_data: list[dict],
    active_tab_index: int = 0,
    session_path: Path | str | None = None,
) -> bool:
    """Atomically persists open tabs and each tab's reading bookmark offset to session.json."""
    dest = Path(session_path) if session_path is not None else get_default_session_path(for_write=True)
    normalized_tabs = []
    for item in tabs_data or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "Untitled Document")
        text = str(item.get("text") or "")
        file_path = item.get("file_path")
        file_path_str = str(file_path) if file_path else None
        max_offset = len(text)
        raw_offset = item.get("bookmark_offset", 0)
        try:
            bookmark_offset = max(0, min(int(raw_offset or 0), max_offset))
        except (TypeError, ValueError):
            bookmark_offset = 0

        normalized_tabs.append({
            "title": title,
            "text": text,
            "file_path": file_path_str,
            "bookmark_offset": bookmark_offset,
        })

    if not normalized_tabs:
        normalized_tabs.append({
            "title": "Untitled Document",
            "text": "",
            "file_path": None,
            "bookmark_offset": 0,
        })

    clamped_active = max(0, min(int(active_tab_index or 0), len(normalized_tabs) - 1))
    payload = {
        "version": 1,
        "active_tab_index": clamped_active,
        "tabs": normalized_tabs,
    }

    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".session_", suffix=".json", dir=str(dest.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
            os.replace(tmp_name, dest)
        except Exception:
            if os.path.exists(tmp_name):
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
            raise
        return True
    except Exception:
        return False


def load_workspace_session(session_path: Path | str | None = None) -> dict | None:
    """Loads and validates a previously saved workspace session from session.json."""
    src = Path(session_path) if session_path is not None else get_default_session_path(for_write=False)
    if not src.is_file():
        return None
    try:
        raw = json.loads(src.read_text(encoding="utf-8"))
    except Exception:
        return None

    if not isinstance(raw, dict):
        return None
    tabs = raw.get("tabs")
    if not isinstance(tabs, list) or not tabs:
        return None

    valid_tabs = []
    for item in tabs:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "Untitled Document")
        text = str(item.get("text") or "")
        file_path = item.get("file_path")
        file_path_str = str(file_path) if isinstance(file_path, str) and file_path else None
        try:
            bookmark_offset = max(0, min(int(item.get("bookmark_offset", 0) or 0), len(text)))
        except (TypeError, ValueError):
            bookmark_offset = 0
        valid_tabs.append({
            "title": title,
            "text": text,
            "file_path": file_path_str,
            "bookmark_offset": bookmark_offset,
        })

    if not valid_tabs:
        return None

    try:
        active_idx = max(0, min(int(raw.get("active_tab_index", 0) or 0), len(valid_tabs) - 1))
    except (TypeError, ValueError):
        active_idx = 0

    return {
        "version": int(raw.get("version", 1) or 1),
        "active_tab_index": active_idx,
        "tabs": valid_tabs,
    }
