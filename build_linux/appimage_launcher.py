#!/usr/bin/env python3
"""appimage_launcher.py - Standalone AppImage Launcher for ReadAloud.

Detects whether multi-volume data slices (.001 and .002) are present.
If missing, prompts the user via a native GUI (GTK / Zenity / KDialog / Tkinter / CLI)
to automatically download them from GitHub Releases with unified progress reporting.
Assembles the full offline runtime into ~/.local/share/readaloud/ and executes it.
Subsequent launches execute the assembled application instantly.
"""

import os
import sys
import time
import shutil
import threading
import urllib.request
import urllib.error
import subprocess
from pathlib import Path

VERSION = "1.9.7"
REPO_URL = "https://github.com/Zackarious/ReadAloud"
RELEASE_TAG = f"v{VERSION}"
DOWNLOAD_BASE_URL = f"{REPO_URL}/releases/download/{RELEASE_TAG}"

SLICES = [
    {
        "name": f"ReadAloud-{VERSION}-linux-x86_64.AppImage.001",
        "label": "Part 1 Data Slice",
        "size_str": "~1.4 GB",
    },
    {
        "name": f"ReadAloud-{VERSION}-linux-x86_64.AppImage.002",
        "label": "Part 2 Data Slice",
        "size_str": "~1.4 GB",
    },
]


def get_appimage_dir() -> Path:
    """Return the directory containing the running AppImage or executable."""
    appimage_env = os.environ.get("APPIMAGE")
    if appimage_env and os.path.exists(appimage_env):
        return Path(appimage_env).resolve().parent
    return Path(sys.argv[0]).resolve().parent


def get_data_dir() -> Path:
    """Return $XDG_DATA_HOME/readaloud (or ~/.local/share/readaloud), creating it if necessary."""
    xdg_data = os.environ.get("XDG_DATA_HOME")
    base_dir = Path(xdg_data) if (xdg_data and Path(xdg_data).is_absolute()) else (Path.home() / ".local" / "share")
    data_dir = base_dir / "readaloud"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_assembled_path() -> Path:
    """Return the destination path for the assembled full AppImage."""
    return get_data_dir() / f"ReadAloud-{VERSION}-x86_64-full.AppImage"


def is_valid_assembled(path: Path) -> bool:
    """Verify if the assembled AppImage exists, is executable, and has valid size (> 1 GB)."""
    return path.is_file() and os.access(path, os.X_OK) and path.stat().st_size > 1_000_000_000


def find_slice(slice_name: str, appimage_dir: Path, data_dir: Path) -> Path | None:
    """Check if a slice file exists in the AppImage directory or data/downloads directory."""
    candidates = [
        appimage_dir / slice_name,
        data_dir / "downloads" / slice_name,
        data_dir / slice_name,
    ]
    for candidate in candidates:
        if candidate.is_file() and candidate.stat().st_size > 1_000_000:
            return candidate
    return None


def show_prompt_dialog(missing_slices: list[dict]) -> bool:
    """Prompt the user whether to download missing components automatically.

    Falls back in order: Zenity -> KDialog -> Tkinter -> CLI.
    """
    missing_text = "\n".join(
        f"  • {s['name']} ({s['size_str']})" for s in missing_slices
    )
    prompt_message = (
        f"ReadAloud requires the complete offline neural voice runtime (~2.8 GB total across 2 balanced parts) "
        f"to synthesize speech without an internet connection.\n\n"
        f"The following required component file(s) are missing from this folder:\n\n"
        f"{missing_text}\n\n"
        f"Would you like ReadAloud to automatically download the missing component(s) "
        f"directly from GitHub into this folder now?"
    )

    # 1. Try Zenity
    if shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        try:
            res = subprocess.run(
                [
                    "zenity",
                    "--question",
                    "--title=ReadAloud - Additional Components Required",
                    f"--text={prompt_message}",
                    "--ok-label=Download Now",
                    "--cancel-label=Cancel",
                    "--width=560",
                ],
                check=False,
            )
            return res.returncode == 0
        except Exception:
            pass

    # 2. Try KDialog
    if shutil.which("kdialog") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        try:
            res = subprocess.run(
                [
                    "kdialog",
                    "--title",
                    "ReadAloud - Additional Components Required",
                    "--yesno",
                    prompt_message,
                ],
                check=False,
            )
            return res.returncode == 0
        except Exception:
            pass

    # 3. Try Tkinter
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            ans = messagebox.askyesno(
                title="ReadAloud - Additional Components Required",
                message=prompt_message,
            )
            root.destroy()
            return bool(ans)
        except Exception:
            pass

    # 4. Fallback to CLI
    print("\n" + "=" * 70)
    print("ReadAloud - Additional Components Required")
    print("=" * 70)
    print(prompt_message)
    print("=" * 70)
    try:
        reply = input("\nDownload missing components now? [Y/n]: ").strip().lower()
        return reply in ("", "y", "yes")
    except (EOFError, KeyboardInterrupt):
        return False


def show_info_dialog(title: str, message: str):
    """Show an informational notification to the user."""
    if shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        subprocess.run(["zenity", "--info", f"--title={title}", f"--text={message}", "--width=500"], check=False)
    elif shutil.which("kdialog") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        subprocess.run(["kdialog", "--title", title, "--msgbox", message], check=False)
    else:
        print(f"\n[{title}]\n{message}\n")


def show_error_dialog(title: str, message: str):
    """Show an error notification to the user."""
    if shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        subprocess.run(["zenity", "--error", f"--title={title}", f"--text={message}", "--width=500"], check=False)
    elif shutil.which("kdialog") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        subprocess.run(["kdialog", "--title", title, "--error", message], check=False)
    else:
        print(f"\n[ERROR: {title}]\n{message}\n", file=sys.stderr)


def format_bytes(num_bytes: int | float) -> str:
    """Format bytes into a human-readable string (B, KB, MB, GB)."""
    if num_bytes >= 1024 * 1024 * 1024:
        return f"{num_bytes / (1024**3):.2f} GB"
    elif num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024**2):.1f} MB"
    elif num_bytes >= 1024:
        return f"{num_bytes / 1024:.0f} KB"
    return f"{int(num_bytes)} B"


def format_speed(speed_bytes_sec: float) -> str:
    """Format speed in bytes/sec into MB/s or KB/s."""
    if speed_bytes_sec <= 0:
        return "0 KB/s"
    return f"{format_bytes(speed_bytes_sec)}/s"


def format_eta(remaining_bytes: int | float, speed_bytes_sec: float) -> str:
    """Format remaining seconds into an ETA string (e.g. '1m 25s')."""
    if speed_bytes_sec <= 0 or remaining_bytes <= 0:
        return "--"
    eta_sec = int(remaining_bytes / speed_bytes_sec)
    if eta_sec >= 3600:
        h = eta_sec // 3600
        m = (eta_sec % 3600) // 60
        return f"{h}h {m}m"
    elif eta_sec >= 60:
        m = eta_sec // 60
        s = eta_sec % 60
        return f"{m}m {s:02d}s"
    return f"{eta_sec}s"


class SpeedTracker:
    """Calculates smoothed download speed with exponential moving average."""

    def __init__(self, smoothing: float = 0.3):
        self.smoothing = smoothing
        self.last_time = time.time()
        self.last_bytes = 0
        self.current_speed = 0.0

    def update(self, current_bytes: int) -> float:
        now = time.time()
        dt = now - self.last_time
        if dt >= 0.5:
            db = current_bytes - self.last_bytes
            instant_speed = db / dt
            if self.current_speed == 0.0:
                self.current_speed = instant_speed
            else:
                self.current_speed = (
                    self.smoothing * instant_speed
                    + (1.0 - self.smoothing) * self.current_speed
                )
            self.last_time = now
            self.last_bytes = current_bytes
        return self.current_speed


class AdwUnifiedSetupUI:
    """Native Libadwaita / GTK4 setup window with progress, pause/resume, and speed."""

    def __init__(self):
        import gi
        gi.require_version("Gtk", "4.0")
        gi.require_version("Adw", "1")
        from gi.repository import Gtk, Adw, Gio, GLib

        self.Gtk = Gtk
        self.Adw = Adw
        self.GLib = GLib

        self.app = Adw.Application(
            application_id="im.zackarious.ReadAloud.Setup",
            flags=Gio.ApplicationFlags.NON_UNIQUE,
        )
        self.app.connect("activate", self._on_activate)

        self.paused = False
        self.cancelled = False
        self.on_pause_cb = None
        self.on_resume_cb = None
        self.on_cancel_cb = None
        self.worker_thread = None

    def _on_activate(self, app):
        self.win = self.Adw.Window(application=app)
        self.win.set_title("ReadAloud Downloader")
        self.win.set_default_size(540, 240)
        self.win.set_resizable(False)

        box = self.Gtk.Box(orientation=self.Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(24)
        box.set_margin_bottom(24)
        box.set_margin_start(24)
        box.set_margin_end(24)

        self.title_lbl = self.Gtk.Label(label="Connecting to GitHub Releases...")
        self.title_lbl.add_css_class("title-2")
        box.append(self.title_lbl)

        self.sub_lbl = self.Gtk.Label(label="")
        self.sub_lbl.add_css_class("dim-label")
        box.append(self.sub_lbl)

        self.progress_bar = self.Gtk.ProgressBar()
        self.progress_bar.set_fraction(0.0)
        box.append(self.progress_bar)

        self.status_lbl = self.Gtk.Label(label="Initializing setup...")
        self.status_lbl.add_css_class("body")
        box.append(self.status_lbl)

        btn_box = self.Gtk.Box(orientation=self.Gtk.Orientation.HORIZONTAL, spacing=14)
        btn_box.set_halign(self.Gtk.Align.CENTER)
        btn_box.set_margin_top(8)

        self.pause_btn = self.Gtk.Button(label="Pause")
        self.pause_btn.connect("clicked", self._on_pause_clicked)
        btn_box.append(self.pause_btn)

        self.cancel_btn = self.Gtk.Button(label="Cancel")
        self.cancel_btn.connect("clicked", self._on_cancel_clicked)
        btn_box.append(self.cancel_btn)

        box.append(btn_box)
        self.win.set_content(box)
        self.win.present()

        if self.worker_thread:
            self.worker_thread.start()

    def _on_pause_clicked(self, _btn):
        if not self.paused:
            self.paused = True
            self.pause_btn.set_label("Resume")
            self.pause_btn.add_css_class("suggested-action")
            if self.on_pause_cb:
                self.on_pause_cb()
        else:
            self.paused = False
            self.pause_btn.set_label("Pause")
            self.pause_btn.remove_css_class("suggested-action")
            if self.on_resume_cb:
                self.on_resume_cb()

    def _on_cancel_clicked(self, _btn):
        self.cancelled = True
        if self.on_cancel_cb:
            self.on_cancel_cb()
        self.app.quit()

    def update_progress(self, title: str, subtitle: str, fraction: float, status_text: str, allow_pause: bool = True):
        def _apply():
            if hasattr(self, "title_lbl"):
                self.title_lbl.set_text(title)
                self.sub_lbl.set_text(subtitle)
                self.progress_bar.set_fraction(max(0.0, min(1.0, fraction)))
                if not self.paused:
                    self.status_lbl.set_text(status_text)
                self.pause_btn.set_sensitive(allow_pause)
        self.GLib.idle_add(_apply)

    def set_paused_status(self, paused_text: str):
        def _apply():
            if hasattr(self, "status_lbl"):
                self.status_lbl.set_text(paused_text)
        self.GLib.idle_add(_apply)

    def close(self):
        def _apply():
            self.app.quit()
        self.GLib.idle_add(_apply)


class TkinterUnifiedSetupUI:
    """Tkinter fallback setup window with progress, pause/resume, and speed."""

    def __init__(self):
        import tkinter as tk
        from tkinter import ttk
        self.tk = tk
        self.ttk = ttk

        self.paused = False
        self.cancelled = False
        self.on_pause_cb = None
        self.on_resume_cb = None
        self.on_cancel_cb = None
        self.worker_thread = None

    def run(self):
        self.root = self.tk.Tk()
        self.root.title("ReadAloud Downloader")
        self.root.geometry("540x240")
        self.root.resizable(False, False)

        frame = self.ttk.Frame(self.root, padding=20)
        frame.pack(fill=self.tk.BOTH, expand=True)

        self.title_lbl = self.ttk.Label(frame, text="Connecting to GitHub Releases...", font=("", 13, "bold"))
        self.title_lbl.pack(pady=(0, 2))

        self.sub_lbl = self.ttk.Label(frame, text="", foreground="gray")
        self.sub_lbl.pack(pady=(0, 10))

        self.progress_bar = self.ttk.Progressbar(frame, mode="determinate", maximum=1000)
        self.progress_bar.pack(fill=self.tk.X, pady=(0, 10))

        self.status_lbl = self.ttk.Label(frame, text="Initializing setup...")
        self.status_lbl.pack(pady=(0, 15))

        btn_box = self.ttk.Frame(frame)
        btn_box.pack()

        self.pause_btn = self.ttk.Button(btn_box, text="Pause", command=self._on_pause_clicked)
        self.pause_btn.pack(side=self.tk.LEFT, padx=8)

        self.cancel_btn = self.ttk.Button(btn_box, text="Cancel", command=self._on_cancel_clicked)
        self.cancel_btn.pack(side=self.tk.LEFT, padx=8)

        if self.worker_thread:
            self.worker_thread.start()

        self.root.mainloop()

    def _on_pause_clicked(self):
        if not self.paused:
            self.paused = True
            self.pause_btn.config(text="Resume")
            if self.on_pause_cb:
                self.on_pause_cb()
        else:
            self.paused = False
            self.pause_btn.config(text="Pause")
            if self.on_resume_cb:
                self.on_resume_cb()

    def _on_cancel_clicked(self):
        self.cancelled = True
        if self.on_cancel_cb:
            self.on_cancel_cb()
        self.root.destroy()

    def update_progress(self, title: str, subtitle: str, fraction: float, status_text: str, allow_pause: bool = True):
        def _apply():
            if hasattr(self, "root") and self.root.winfo_exists():
                self.title_lbl.config(text=title)
                self.sub_lbl.config(text=subtitle)
                self.progress_bar["value"] = int(max(0.0, min(1.0, fraction)) * 1000)
                if not self.paused:
                    self.status_lbl.config(text=status_text)
                self.pause_btn.config(state="normal" if allow_pause else "disabled")
        if hasattr(self, "root") and self.root.winfo_exists():
            self.root.after(0, _apply)

    def set_paused_status(self, paused_text: str):
        def _apply():
            if hasattr(self, "root") and self.root.winfo_exists():
                self.status_lbl.config(text=paused_text)
        if hasattr(self, "root") and self.root.winfo_exists():
            self.root.after(0, _apply)

    def close(self):
        def _apply():
            if hasattr(self, "root") and self.root.winfo_exists():
                self.root.destroy()
        if hasattr(self, "root") and self.root.winfo_exists():
            self.root.after(0, _apply)


class SetupController:
    """Coordinates multi-part download and assembly across UI backends."""

    def __init__(self, ui, missing_slices, found_slices, dl_dir, assembled_path):
        self.ui = ui
        self.missing_slices = missing_slices
        self.found_slices = found_slices
        self.dl_dir = dl_dir
        self.assembled_path = assembled_path

        self.paused = False
        self.cancelled = False
        self.pause_event = threading.Event()
        self.pause_event.set()
        self.success = False

        ui.on_pause_cb = self.pause
        ui.on_resume_cb = self.resume
        ui.on_cancel_cb = self.cancel

    def pause(self):
        self.paused = True
        self.pause_event.clear()

    def resume(self):
        self.paused = False
        self.pause_event.set()

    def cancel(self):
        self.cancelled = True
        self.paused = False
        self.pause_event.set()

    def run_worker(self):
        total_parts = len(SLICES)
        for s in self.missing_slices:
            if self.cancelled:
                self.ui.close()
                return

            dest = self.dl_dir / s["name"]
            url = f"{DOWNLOAD_BASE_URL}/{s['name']}"
            suffix = s["name"].rsplit(".", 1)[-1]
            part_num = int(suffix) if suffix.isdigit() else 1

            ok = self.download_slice(url, dest, s["label"], part_num, total_parts)
            if not ok or self.cancelled:
                self.ui.close()
                return
            self.found_slices[s["name"]] = dest

        if self.cancelled:
            self.ui.close()
            return

        # Slices ready, now assemble in numeric order
        slices = [self.found_slices[s["name"]] for s in SLICES]
        ok = self.assemble(slices, self.assembled_path)
        if ok and not self.cancelled:
            self.success = True
            create_desktop_entry(self.assembled_path)

        self.ui.close()

    def download_slice(self, url: str, dest_path: Path, label: str, part_num: int, total_parts: int) -> bool:
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = dest_path.parent / f"{dest_path.name}.tmp"
        title = f"Downloading {label} ({part_num} of {total_parts})"
        subtitle = dest_path.name

        speed_tracker = SpeedTracker()
        max_retries = 5
        consecutive_errors = 0
        range_retries = 0

        while not self.cancelled:
            if self.paused:
                self.pause_event.wait()
                if self.cancelled:
                    return False

            existing_bytes = temp_path.stat().st_size if temp_path.exists() else 0
            headers = {"User-Agent": f"ReadAloud-Launcher/{VERSION} (Linux x86_64; automated-downloader)"}
            if existing_bytes > 0:
                headers["Range"] = f"bytes={existing_bytes}-"

            req = urllib.request.Request(url, headers=headers)

            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    is_partial = (resp.status == 206)
                    if existing_bytes > 0 and not is_partial:
                        existing_bytes = 0
                        mode = "wb"
                    else:
                        mode = "ab" if existing_bytes > 0 else "wb"

                    content_range = resp.headers.get("Content-Range")
                    if content_range and "/" in content_range:
                        try:
                            total_size = int(content_range.split("/")[-1])
                        except ValueError:
                            total_size = 0
                    else:
                        cl = int(resp.headers.get("Content-Length", 0))
                        total_size = existing_bytes + cl if cl > 0 else 0

                    downloaded = existing_bytes
                    block_size = 1024 * 1024

                    with open(temp_path, mode) as f_out:
                        while not self.cancelled:
                            if self.paused:
                                self.ui.set_paused_status(
                                    f"Paused at {format_bytes(downloaded)} / {format_bytes(total_size)} "
                                    f"({(downloaded/total_size)*100:.1f}%)" if total_size > 0 else "Paused"
                                )
                                break

                            chunk = resp.read(block_size)
                            if not chunk:
                                if total_size > 0 and downloaded < total_size:
                                    break
                                temp_path.replace(dest_path)
                                return True

                            f_out.write(chunk)
                            downloaded += len(chunk)

                            fraction = (downloaded / total_size) if total_size > 0 else 0.0
                            speed = speed_tracker.update(downloaded)
                            rem = total_size - downloaded if total_size > 0 else 0
                            speed_str = format_speed(speed)
                            eta_str = format_eta(rem, speed)

                            status_str = (
                                f"{format_bytes(downloaded)} / {format_bytes(total_size)} "
                                f"({fraction * 100:.1f}%) • {speed_str} • ETA: {eta_str}"
                            )
                            self.ui.update_progress(title, subtitle, fraction, status_str)
                            consecutive_errors = 0
                            range_retries = 0

            except urllib.error.HTTPError as e:
                if e.code == 416:
                    if temp_path.exists():
                        try:
                            temp_path.unlink()
                        except Exception:
                            pass
                    existing_bytes = 0
                    range_retries += 1
                    if range_retries > 2:
                        show_error_dialog(
                            "Download Failed",
                            f"Failed to download {dest_path.name}:\nRepeated HTTP 416 Range errors.\n\n"
                            f"Please manually download from:\n{url}",
                        )
                        return False
                    continue
                show_error_dialog(
                    "Download Failed",
                    f"Failed to download {dest_path.name}:\nHTTP Error {e.code}: {e.reason}\n\n"
                    f"Please check your internet connection or manually download from:\n{url}",
                )
                return False
            except Exception as e:
                if self.cancelled:
                    return False
                if self.paused:
                    continue
                consecutive_errors += 1
                if consecutive_errors >= max_retries:
                    show_error_dialog(
                        "Download Failed",
                        f"Failed to download {dest_path.name} after {max_retries} attempts:\n{e}\n\n"
                        f"Please check your internet connection or manually download from:\n{url}",
                    )
                    return False
                time.sleep(2)

        return False

    def assemble(self, slices, dest_path: Path, *extra) -> bool:
        if isinstance(slices, (list, tuple)):
            slice_paths = [Path(p) for p in slices]
            out_path = Path(dest_path)
        else:
            # Backwards-compatible (slice1, slice2, dest_path) signature
            slice_paths = [Path(slices), Path(dest_path)]
            out_path = Path(extra[0])
        out_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = out_path.parent / f"{out_path.name}.assembling"
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass

        title = "Assembling Application Runtime"
        subtitle = "Combining multi-part data slices for first-time launch..."
        self.ui.update_progress(title, subtitle, 0.0, "Preparing runtime assembly...", allow_pause=False)

        total_bytes = sum(s.stat().st_size for s in slice_paths)
        copied_bytes = 0
        block_size = 16 * 1024 * 1024

        try:
            with open(temp_path, "wb") as f_out:
                for s_path in slice_paths:
                    with open(s_path, "rb") as f_in:
                        while True:
                            if self.cancelled:
                                return False
                            buf = f_in.read(block_size)
                            if not buf:
                                break
                            f_out.write(buf)
                            copied_bytes += len(buf)
                            fraction = (copied_bytes / total_bytes) if total_bytes > 0 else 0.0
                            status_str = f"Combined {format_bytes(copied_bytes)} of {format_bytes(total_bytes)} ({fraction * 100:.0f}%)"
                            self.ui.update_progress(title, subtitle, fraction, status_str, allow_pause=False)

            os.chmod(temp_path, 0o755)
            temp_path.replace(out_path)
            return True
        except Exception as e:
            show_error_dialog("Assembly Failed", f"Failed to assemble AppImage: {e}")
            return False


def run_unified_setup(missing_slices: list[dict], found_slices: dict[str, Path], dl_dir: Path, assembled_path: Path) -> bool:
    """Launch unified graphical or CLI setup with download progress, pause/resume, and assembly."""
    has_display = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))

    if has_display:
        # 1. Try Libadwaita / GTK4
        try:
            import gi
            gi.require_version("Gtk", "4.0")
            gi.require_version("Adw", "1")
            ui = AdwUnifiedSetupUI()
            ctrl = SetupController(ui, missing_slices, found_slices, dl_dir, assembled_path)
            ui.worker_thread = threading.Thread(target=ctrl.run_worker, daemon=True)
            ui.app.run(None)
            return ctrl.success
        except Exception:
            pass

        # 2. Try Tkinter
        try:
            import tkinter
            ui = TkinterUnifiedSetupUI()
            ctrl = SetupController(ui, missing_slices, found_slices, dl_dir, assembled_path)
            ui.worker_thread = threading.Thread(target=ctrl.run_worker, daemon=True)
            ui.run()
            return ctrl.success
        except Exception:
            pass

    # 3. CLI Fallback
    for s in missing_slices:
        dest = dl_dir / s["name"]
        url = f"{DOWNLOAD_BASE_URL}/{s['name']}"
        ok = download_file_with_progress(url, dest, s["label"])
        if not ok:
            return False
        found_slices[s["name"]] = dest

    slice1 = found_slices[SLICES[0]["name"]]
    slice2 = found_slices[SLICES[1]["name"]]
    return assemble_slices(slice1, slice2, assembled_path)


def download_file_with_progress(url: str, dest_path: Path, label: str) -> bool:
    """Download a file with visual progress reporting (Zenity or CLI fallback)."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = dest_path.parent / f"{dest_path.name}.tmp"

    headers = {"User-Agent": f"ReadAloud-Launcher/{VERSION} (Linux x86_64; automated-downloader)"}
    req = urllib.request.Request(url, headers=headers)

    use_zenity = bool(shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")))
    zenity_proc = None

    if use_zenity:
        try:
            zenity_proc = subprocess.Popen(
                [
                    "zenity",
                    "--progress",
                    f"--title=ReadAloud Downloader - {label}",
                    f"--text=Connecting to GitHub Release v{VERSION}...\n({dest_path.name})",
                    "--percentage=0",
                    "--width=500",
                ],
                stdin=subprocess.PIPE,
                text=True,
            )
        except Exception:
            zenity_proc = None

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            total_size = int(response.headers.get("content-length", 0))
            downloaded = 0
            block_size = 1024 * 1024  # 1 MB blocks
            speed_tracker = SpeedTracker()

            with open(temp_path, "wb") as f_out:
                while True:
                    if zenity_proc:
                        poll_status = zenity_proc.poll()
                        if poll_status is not None:
                            if poll_status != 0:
                                raise KeyboardInterrupt("Download cancelled by user.")
                            zenity_proc = None

                    chunk = response.read(block_size)
                    if not chunk:
                        break
                    f_out.write(chunk)
                    downloaded += len(chunk)

                    if total_size > 0:
                        pct = min(100, int((downloaded / total_size) * 100))
                        speed = speed_tracker.update(downloaded)
                        speed_str = format_speed(speed)
                        rem = total_size - downloaded
                        eta_str = format_eta(rem, speed)
                        status_str = f"Downloading {label}...\n{format_bytes(downloaded)} of {format_bytes(total_size)} ({pct}%) • {speed_str} • ETA: {eta_str}"

                        if zenity_proc and zenity_proc.stdin:
                            try:
                                for line in status_str.split("\n"):
                                    zenity_proc.stdin.write(f"# {line}\n")
                                zenity_proc.stdin.write(f"{pct}\n")
                                zenity_proc.stdin.flush()
                            except (BrokenPipeError, OSError):
                                if zenity_proc.poll() is not None and zenity_proc.returncode != 0:
                                    raise KeyboardInterrupt("Download cancelled by user.")
                                zenity_proc = None
                        else:
                            print(f"\r[{label}] {status_str.replace(chr(10), ' - ')}", end="", flush=True)

        if zenity_proc:
            if zenity_proc.stdin:
                try:
                    zenity_proc.stdin.write("100\n")
                    zenity_proc.stdin.close()
                except Exception:
                    pass
            try:
                zenity_proc.wait(timeout=2)
            except Exception:
                pass
            zenity_proc = None

        if not use_zenity:
            print()

        # Atomic rename upon completion
        temp_path.replace(dest_path)
        return True

    except KeyboardInterrupt:
        if zenity_proc:
            try:
                zenity_proc.kill()
            except Exception:
                pass
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass
        show_info_dialog("ReadAloud Downloader", f"Download of {dest_path.name} was cancelled.")
        return False

    except Exception as e:
        if zenity_proc:
            try:
                zenity_proc.kill()
            except Exception:
                pass
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass
        show_error_dialog(
            "Download Failed",
            f"Failed to download {dest_path.name}:\n{e}\n\n"
            f"Please check your internet connection or manually download from:\n{url}",
        )
        return False


def assemble_slices(slice1: Path, slice2: Path, dest_path: Path) -> bool:
    """Concatenate slice 1 and slice 2 into the target AppImage."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = dest_path.parent / f"{dest_path.name}.assembling"
    if temp_path.exists():
        try:
            temp_path.unlink()
        except Exception:
            pass

    use_zenity = bool(shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")))
    zenity_proc = None

    if use_zenity:
        try:
            zenity_proc = subprocess.Popen(
                [
                    "zenity",
                    "--progress",
                    "--title=ReadAloud - Assembling Runtime",
                    "--text=Combining multi-part data slices for first-time launch...",
                    "--pulsate",
                    "--auto-close",
                    "--width=500",
                ],
                stdin=subprocess.PIPE,
                text=True,
            )
        except Exception:
            zenity_proc = None

    try:
        block_size = 16 * 1024 * 1024  # 16 MB chunks

        with open(temp_path, "wb") as f_out:
            for s_path in (slice1, slice2):
                with open(s_path, "rb") as f_in:
                    while True:
                        if zenity_proc:
                            poll_status = zenity_proc.poll()
                            if poll_status is not None:
                                if poll_status != 0:
                                    raise KeyboardInterrupt("Assembly cancelled by user.")
                                zenity_proc = None

                        buf = f_in.read(block_size)
                        if not buf:
                            break
                        f_out.write(buf)

        if zenity_proc:
            if zenity_proc.stdin:
                try:
                    zenity_proc.stdin.close()
                except Exception:
                    pass
            try:
                zenity_proc.wait(timeout=2)
            except Exception:
                pass
            zenity_proc = None

        # Make executable
        os.chmod(temp_path, 0o755)
        temp_path.replace(dest_path)
        return True

    except KeyboardInterrupt:
        if zenity_proc:
            try:
                zenity_proc.kill()
            except Exception:
                pass
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass
        show_info_dialog("ReadAloud Assembly", "Assembly of runtime was cancelled.")
        return False

    except Exception as e:
        if zenity_proc:
            try:
                zenity_proc.kill()
            except Exception:
                pass
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass
        show_error_dialog("Assembly Failed", f"Failed to assemble AppImage: {e}")
        return False


def get_runtime_hooks_dir() -> Path:
    """Return ~/.local/share/readaloud/runtime_hooks, creating it and sitecustomize.py."""
    runtime_hooks_dir = get_data_dir() / "runtime_hooks"
    runtime_hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_file = runtime_hooks_dir / "sitecustomize.py"

    hook_code = '''# Auto-generated runtime compatibility hook for ReadAloud AppImage
import os
import sys
import site

# 1. Resolve relocatable AppImage resource bundle
try:
    from gi.repository import Gio
    _orig_load = Gio.Resource.load

    def _patched_load(path):
        if not os.path.exists(path):
            appdir = os.environ.get("APPDIR")
            if appdir:
                alt = os.path.join(appdir, "usr", "share", "readaloud", os.path.basename(path))
                if os.path.exists(alt):
                    return _orig_load(alt)
        return _orig_load(path)

    Gio.Resource.load = _patched_load
except Exception:
    pass

# 2. Prioritize host system site-packages and dist-packages over bundled C-extensions
# (Only applies to legacy non-self-contained AppImages running under host Python;
# self-contained AppImages set PYTHONHOME inside $APPDIR and run their own bundled Python 3.12)
_appdir = os.environ.get("APPDIR", "")
_is_self_contained = bool(_appdir and sys.prefix.startswith(_appdir))
if not _is_self_contained and sys.version_info[:2] != (3, 12):
    host_dirs = []
    try:
        user_site = site.getusersitepackages()
        if os.path.isdir(user_site):
            host_dirs.append(user_site)
    except Exception:
        pass

    try:
        for sp in getattr(site, "getsitepackages", lambda: [])():
            if os.path.isdir(sp) and sp not in host_dirs:
                host_dirs.append(sp)
    except Exception:
        pass

    for p in list(sys.path):
        if ("/dist-packages" in p or "/site-packages" in p) and "readaloud/venv" not in p:
            if os.path.isdir(p) and p not in host_dirs:
                host_dirs.append(p)

    for p in reversed(host_dirs):
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
else:
    # Even on Python 3.12, elevate user site-packages if user installed onnxruntime-gpu (CUDA)
    try:
        user_site = site.getusersitepackages()
        cuda_so = os.path.join(user_site, "onnxruntime", "capi", "libonnxruntime_providers_cuda.so")
        if os.path.isfile(cuda_so):
            if user_site in sys.path:
                sys.path.remove(user_site)
            sys.path.insert(0, user_site)
    except Exception:
        pass
'''
    try:
        hook_file.write_text(hook_code, encoding="utf-8")
    except Exception:
        pass
    return runtime_hooks_dir


def ensure_host_runtime_compatibility():
    """If host Python ABI differs from bundled CPython 3.12, ensure required native C-extensions like onnxruntime are present."""
    if sys.version_info[:2] != (3, 12):
        try:
            import onnxruntime  # noqa: F401
        except ImportError:
            try:
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "pip",
                        "install",
                        "--user",
                        "--break-system-packages",
                        "onnxruntime",
                    ],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                pass


def create_desktop_entry(assembled_path: Path):
    """Register desktop entry in ~/.local/share/applications for system menu integration."""
    try:
        runtime_hooks = get_runtime_hooks_dir()
        apps_dir = Path.home() / ".local" / "share" / "applications"
        apps_dir.mkdir(parents=True, exist_ok=True)
        desktop_file = apps_dir / "im.zackarious.ReadAloud.desktop"

        content = f"""[Desktop Entry]
Name=ReadAloud
GenericName=Text-to-Speech Reader
Comment=An elegant, private, offline Text-to-Speech reader
Exec=env PYTHONPATH="{runtime_hooks}:$PYTHONPATH" "{assembled_path}" %U
Icon=im.zackarious.ReadAloud
Terminal=false
Type=Application
Categories=Utility;AudioVideo;Audio;Accessibility;
MimeType=text/plain;text/markdown;application/pdf;application/epub+zip;
StartupNotify=true
"""
        desktop_file.write_text(content, encoding="utf-8")
    except Exception:
        pass


def launch_assembled(assembled_path: Path):
    """Launch the assembled AppImage with relocatable runtime hooks configured."""
    ensure_host_runtime_compatibility()
    runtime_hooks = get_runtime_hooks_dir()
    create_desktop_entry(assembled_path)

    existing_pypath = os.environ.get("PYTHONPATH", "")
    os.environ["PYTHONPATH"] = (
        f"{runtime_hooks}:{existing_pypath}"
        if existing_pypath
        else str(runtime_hooks)
    )

    os.execv(str(assembled_path), [str(assembled_path)] + sys.argv[1:])


def main():
    appimage_dir = get_appimage_dir()
    data_dir = get_data_dir()
    assembled_path = get_assembled_path()

    # 1. Check if assembled AppImage already exists
    if is_valid_assembled(assembled_path):
        launch_assembled(assembled_path)

    # Check if an assembled full AppImage is placed next to this launcher
    adjacent_assembled = appimage_dir / f"ReadAloud-{VERSION}-x86_64-full.AppImage"
    if is_valid_assembled(adjacent_assembled):
        launch_assembled(adjacent_assembled)

    # 2. Check for slices
    found_slices = {}
    missing_slices = []

    for s in SLICES:
        p = find_slice(s["name"], appimage_dir, data_dir)
        if p:
            found_slices[s["name"]] = p
        else:
            missing_slices.append(s)

    # 3. If slices are missing, prompt user to download them
    if missing_slices:
        confirmed = show_prompt_dialog(missing_slices)
        if not confirmed:
            show_info_dialog(
                "ReadAloud Setup Notice",
                f"ReadAloud cannot proceed without all required component files.\n\n"
                f"You can manually download the missing files from:\n"
                f"{REPO_URL}/releases/tag/{RELEASE_TAG}\n\n"
                f"Place them in the same folder as this AppImage before running it again.",
            )
            sys.exit(0)

        # Determine download directory: prefer appimage_dir if writable, otherwise data_dir/downloads
        dl_dir = appimage_dir
        try:
            test_file = dl_dir / ".write_test"
            test_file.touch()
            test_file.unlink()
        except (PermissionError, OSError):
            dl_dir = data_dir / "downloads"
            dl_dir.mkdir(parents=True, exist_ok=True)

        success = run_unified_setup(missing_slices, found_slices, dl_dir, assembled_path)
        if not success:
            sys.exit(1)

        # Launch the assembled application
        launch_assembled(assembled_path)

    # 4. If all slices are found but not assembled yet
    slice1_path = found_slices[SLICES[0]["name"]]
    slice2_path = found_slices[SLICES[1]["name"]]

    success = assemble_slices(slice1_path, slice2_path, assembled_path)
    if not success:
        sys.exit(1)

    launch_assembled(assembled_path)


if __name__ == "__main__":
    main()
