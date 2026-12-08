# ReadAloud

<p align="center">
  <img src="data/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg" alt="ReadAloud Logo" width="128" height="128"/>
</p>

<p align="center">
  <strong>An elegant, private, offline Text-to-Speech reader for Windows and Linux (GNOME, KDE Plasma & more).</strong>
</p>

<p align="center">
  <a href="https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-Windows-Setup-x64.exe"><img src="data/badges/download-windows.svg" alt="Download for Windows (.exe)" height="56"/></a>
  <a href="https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-linux-x86_64.AppImage"><img src="data/badges/download-appimage.svg" alt="Download for Linux (.AppImage)" height="56"/></a>
  <img src="data/badges/download-flathub.png" alt="Download on Flathub (Coming Soon)" height="56"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.9.1-blue.svg" alt="Version 1.9.1"/>
  <img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg" alt="GPL-3.0 License"/>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux-0078D6.svg" alt="Platform: Windows & Linux"/>
  <img src="https://img.shields.io/badge/Desktop-GNOME%20%7C%20KDE%20Plasma%20%7C%20Windows-green.svg" alt="Desktop: GNOME, KDE Plasma & Windows"/>
  <img src="https://img.shields.io/badge/GTK-4-green.svg" alt="GTK 4"/>
  <img src="https://img.shields.io/badge/Libadwaita-1.0-purple.svg" alt="Libadwaita"/>
  <img src="https://img.shields.io/badge/Engine-Piper%20TTS-orange.svg" alt="Piper TTS"/>
</p>

---

**ReadAloud** is a modern, privacy-focused, cross-platform text-to-speech desktop application crafted with GTK4 and Libadwaita. Built for both **Microsoft Windows (10/11)** and **Linux** (including **GNOME**, **KDE Plasma**, Cinnamon, MATE, and XFCE), ReadAloud delivers a native, responsive experience across operating systems and desktop environments. Powered by the high-performance Piper neural speech engine with progressive sentence streaming and optional multi-core CPU & GPU hardware acceleration, ReadAloud transforms your written text into rich, natural-sounding audio across diverse voices, accents, pitches, and speeds—complete with synchronized word highlighting, intelligent sentence segmentation, seamless playback controls, preset demos, and voice-optimized audio export.

Unlike conventional cloud-based voice assistants and commercial speech tools, ReadAloud is completely offline. Every syllable is synthesized locally on your own machine using efficient on-device neural models. ReadAloud requires zero internet connection, contains no telemetry, and transmits no data to external servers or third parties. Your personal documents, confidential manuscripts, private notes, and generated recordings remain entirely private, secure, and under your absolute personal control at all times.

ReadAloud is proud to be free and open-source software, licensed under the GNU General Public License v3.0. There are no subscriptions, no recurring fees, no locked paywalls, and no artificial daily usage limits. Transparent by design, the entire source code is openly audited and maintained by the community on GitHub at [https://github.com/Zackarious/ReadAloud](https://github.com/Zackarious/ReadAloud). Whether you are proofreading drafts, studying long articles, creating audio notes, or enhancing accessibility on Windows or Linux, ReadAloud offers an ethical, dependable, and always-accessible speech companion that forever puts your personal privacy and freedom first.

<p align="center">
  <a href="https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-Windows-Setup-x64.exe"><strong>📥 Download ReadAloud for Windows (ReadAloud-1.9.1-Windows-Setup-x64.exe)</strong></a>
</p>

---

## 📸 Screenshots & Feature Walkthrough

### Main Application Functions

#### 1. Document Importer & Dropzone
<p align="center">
  <img src="data/screenshots/01-drag-drop-importer.png" alt="Drag and Drop Document Importer" width="560"/>
</p>

Getting started with ReadAloud is as simple as dragging and dropping your reading material right into the main window. Whether you want to listen to a favorite e-book, a PDF document, or a simple text note, you can drop it straight into the app and start listening immediately—no digging through folders or complicated menus required.

If you love listening to longer reads, ReadAloud keeps everything neatly organized for you. When you open an e-book or a multi-chapter document, the app automatically splits each chapter into its own tab. This makes it effortless to jump between chapters, keep your place, and move through even the longest books without losing track.

To make sure your listening experience sounds as natural as possible, ReadAloud quietly cleans up your text behind the scenes. When automatic tag removal is enabled, it filters out distracting formatting symbols—including round `()` and square `[]` brackets, Markdown pipes `|`, hashes `#`, stars `*`, bullet or divider hyphens `-`, and angle brackets `>` and `<`—on import, paste, and live typing so you only hear smooth, clear speech rather than awkward interruptions.

The interface is designed to feel right at home on any computer. With familiar window buttons, quick-access controls at the top, and an easy way to adjust the text size with a single click, ReadAloud stays out of your way so you can sit back, relax, and enjoy your reading.

---

#### 2. Synchronized Speech Playback & Word Highlighting
<p align="center">
  <img src="data/screenshots/05-active-playback-word-highlighting.png" alt="Active Speech Playback and Real-Time Word Highlighting" width="560"/>
</p>

Following along with your reading is effortless thanks to ReadAloud's real-time word highlighting. As the app speaks, each word lights up in a bright, easy-to-see yellow, and the page smoothly scrolls on its own to keep your place right in view. Whether you are studying, proofreading, or simply enjoying a good story, your eyes and ears stay perfectly in sync.

The playback controls are designed to match this clean, focused look. Your main buttons—Open, Play, Pause, and Stop—share the same signature yellow accent, making them instantly recognizable and easy to find whenever you want to pause for a break or jump back into your text.

Behind the scenes, ReadAloud works hard to make sure the narration flows naturally. It automatically smooths out awkward line breaks from multi-column PDFs and reconnects words split across lines. It is also smart enough to recognize common abbreviations like "Dr." or "Mr." as well as numbers, so you won't hear unnatural pauses in the middle of a sentence.

Even long articles and dense documents are comfortable to read along with. ReadAloud automatically adds generous, clean spacing between paragraphs, giving your eyes plenty of breathing room and making it easy to follow the text from start to finish.

---

#### 3. Progressive Streaming Playback & Real-Time Generation HUD
<p align="center">
  <img src="data/screenshots/07-speech-generation-countdown-hud.png" alt="Real-Time Speech Generation Countdown HUD" width="560"/>
</p>

Interactive reading starts almost instantaneously—ReadAloud synthesizes the opening sentence first and begins speaking right away (typically in under half a second) while preparing the rest of your document smoothly in the background. When exporting full audio files (or preparing heavy voice models on slower hardware), a clean, see-through status display appears on screen with a live percentage and a simple countdown in seconds, so you always know how soon the task will finish.

Alongside the countdown, a smooth loading spinner and progress bar give you clear visual confirmation that the app is actively working on your document without getting in the way.

If you change your mind or select the wrong passage, you are always in control. Click the Cancel button at any time to stop generation immediately and return straight to your text.

---

#### 4. High-Fidelity Neural Voice Library & Model Selector
<p align="center">
  <img src="data/screenshots/08-neural-voice-library-selector.png" alt="Neural Voice Selection Menu" width="560"/>
</p>

Finding a voice you actually enjoy listening to makes all the difference. ReadAloud comes with a handpicked collection of natural-sounding voices across different genders and speaking styles, so whether you want a calm narrator for a novel or a crisp, clear voice for your study notes, it is easy to find the right fit.

Each voice in the menu is clearly labeled so you can choose what matters most to you in the moment. Pick a faster option when you want your audio ready almost instantly, a higher-quality voice for the richest, most lifelike sound, or a balanced middle option that gives you the best of both worlds.

Best of all, you can switch narrators on the fly whenever you feel like a change. Once you land on a favorite, ReadAloud automatically remembers your choice, so your preferred voice is always ready to go the next time you open the app.

---

#### 5. Multi-Language & Regional Accent Selector
<p align="center">
  <img src="data/screenshots/09-language-accent-selector.png" alt="Language and Regional Accent Selector" width="560"/>
</p>

Everyone has their own preference for how a narrator should sound. ReadAloud lets you easily switch between British English and American English accents, so you can listen to your documents in the voice style that feels most natural and familiar to you.

When you pick a regional accent, the app automatically adjusts pronunciation, rhythm, and emphasis to match. The result is smooth, authentic narration that sounds right at home—no matter what you are reading.

---

#### 6. Calibrated Speech Speed Controls
<p align="center">
  <img src="data/screenshots/10-speech-speed-selector.png" alt="Calibrated Speech Speed Controls" width="560"/>
</p>

Listen at whatever pace suits your day. Whether you want to slow things down to carefully absorb study material or speed through a long article to save time, ReadAloud gives you five simple speed options to choose from: Slower, Slow, Normal, Fast, and Super Fast.

Even when you turn the speed up or down, the narrator's voice stays clear and lifelike. ReadAloud keeps the natural tone of the voice intact across every setting, so you never have to deal with distorted, robotic, or "chipmunk" audio.

---

#### 7. Multi-Tab Document Reading & Thematic Highlighting
<p align="center">
  <img src="data/screenshots/11-multi-tab-audio-playback.png" alt="Multi-Tab Reading and Alternate Voice Playback" width="560"/>
</p>

Reading more than one thing at a time is effortless with built-in tab support. You can keep several documents, online articles, or book chapters open side by side, making it easy to jump between different topics without ever losing your place.

Combined with clear, high-contrast word highlighting, staying focused on dense or detailed writing becomes much easier. By letting you see and hear each word together in a clean, distraction-free space, ReadAloud helps you stay engaged and get more out of complex reads.

---

### Wikipedia Importer Features

#### 1. Live Autocomplete Search with Instant Previews
<p align="center">
  <img src="data/screenshots/03-wikipedia-live-search.png" alt="Live Autocomplete Wikipedia Search" width="560"/>
</p>

*As the user types into the search field, real-time Wikipedia suggestions appear with thumbnail previews and summaries, helping users immediately identify and import the exact topic they want to read.*

- **Official REST API Autocomplete**: Real-time debounced search backed by Wikipedia's official REST Search API, returning exact matches as you type.
- **Rich Visual Cards**: Displays article thumbnail previews, bold headings, and descriptive captions matching Wikipedia's website design.
- **In-Memory Thumbnail Caching**: Thread-safe in-memory image caching eliminates redundant network requests and ensures instant, flicker-free re-querying.
- **Keyboard-First Navigation**: Smoothly navigate down into suggestion cards with `Down Arrow`, hit `Enter` to import, or press `Escape` to dismiss.

---

#### 2. Wikipedia Top 25 Trending Topics Right Pane
<p align="center">
  <img src="data/screenshots/06-wikipedia-trending-topics.png" alt="Wikipedia Top 25 Trending Topics Right Pane" width="560"/>
</p>

*The expandable right pane displays the week's Top 25 Trending Wikipedia articles with ranking badges, thumbnail previews, view counts, and single-click import buttons, giving users immediate access to popular world knowledge without having to search.*

- **Curated Trending Discoveries**: Live scrapes Wikipedia's official weekly Top 25 Report (`Wikipedia:Top_25_Report`) complete with rank badges (`#1`, `#2`, ..., `#25`).
- **Rich Thumbnail Previews**: Displays high-quality thumbnail preview images and weekly view counters for each trending topic.
- **One-Click Instant Import**: Click the dedicated "Import" button on any trending row or click any row to instantly populate the search field.
- **In-Memory Caching & Live Refresh**: Caches report data in memory for instant re-opening while offering a manual refresh button (`view-refresh-symbolic`) to fetch the latest report.

---

## ✨ Features

- 🖥️ **Cross-Platform & Multi-Desktop**: Native experience on **Microsoft Windows (10/11)**, **Linux** (**GNOME**, **KDE Plasma**, Cinnamon, MATE, XFCE), and **macOS** with adaptive dark/light system theme matching.
- 🔒 **100% Offline & Private**: Text synthesis is performed entirely on your machine using local ONNX neural models—zero cloud servers or telemetry.
- ⚡ **Instant Progressive Streaming & Voice Session Cache**: Begins speaking immediately after the first sentence is synthesized (~0.2–0.9s Time-to-First-Audio) while synthesizing remaining sentences in the background, paired with an LRU voice session cache and background startup pre-warming so neural models stay hot in memory.
- 🚀 **Multi-Core CPU & GPU Hardware Acceleration**: Adaptive multi-core CPU inference pipeline plus dedicated GPU acceleration (`Auto`, `GPU`, `CPU Only`) via DirectX 12 DirectML on Windows and NVIDIA CUDA on Linux, guarded by a warmup self-test with automatic CPU fallback.
- 🗣️ **Bundled Neural Voices**: Includes 35 natural-sounding voices across English and multilingual accents with multiple voice actors, qualities (`low`, `medium`, `high`), and styles.
- 📄 **Intelligent Sentence Segmentation**: Smoothly un-breaks PDF and multi-column line breaks, stitches hyphenated words, and safeguards abbreviations and numerical values from premature pauses.
- 🧹 **Automatic Tag & Symbol Cleansing**: Automatically strips round `()` and square `[]` brackets, Markdown tables/pipes `|`, hashes `#`, stars `*`, bullet/divider hyphens `-`, and angle brackets `>` and `<` across document imports, pastes, and live typing.
- ⭐ **Preset Voice Demos ("Run Demo")**: Instant 1-click test presets showcasing diverse neural voices, speeds, and pitches with overwrite warning protection.
- ⏳ **Smart Generation HUD & Export Countdown**: Interactive reading dismisses the overlay as soon as Sentence 1 begins streaming, while full-file audio exports display a translucent HUD with a progress bar, live percentage, and estimated seconds-remaining countdown.
- 🎯 **Real-Time Word Highlighting**: Synchronized word-by-word visual highlight that smoothly tracks speech progression and automatically keeps text in view, plus an optional floating listener bubble.
- ⏯️ **Complete Playback & Seek Controls**: Dedicated Play, Pause, Resume, ±15-second Rewind/Forward skip, and Stop controls with instant seeking across streaming and cached audio.
- 📍 **Read from Cursor or Selection**: Start listening from your current cursor location or selected text passage without needing to start from the beginning.
- 💾 **Multi-Format Audio Export**:
  - **MP3 (Voice-Optimized 64 kbps)**: Delivers crystal clear spoken-word audio with ~95% reduced file size.
  - **MP3 (128 kbps, 192 kbps, 256 kbps, 320 kbps)**: For standard to broadcast-grade fidelity.
  - **WAV**: Uncompressed 16-bit PCM audio.
  - **OGG Vorbis**: Open standard compressed audio.
  - **FLAC**: Lossless studio-grade compression.
- 🎚️ **5 Calibrated Speech Speeds**: Choose between `Slower`, `Slow`, `Normal`, `Fast`, and `Super Fast` speeds—custom-calibrated across all 35 neural voice models with pitch preservation and keyboard shortcut navigation (`Ctrl + Up` / `Ctrl + Down`).
- 🔍 **Dynamic Text Zoom**: Scale editor font from 70% to 1000% via the circular tab-bar zoom capsule, shortcuts (`Ctrl +`, `Ctrl -`, `Ctrl 0`), or `Ctrl` + Mouse Wheel.
- 🔄 **OS-Aware Software Update Checker**: Built-in `Check for Updates…` dialog in the primary menu and About window that detects your OS, CPU architecture, and package format (Windows Setup vs. Portable, Windows ARM64, Linux AppImage, Debian `.deb`, Flatpak, or macOS Universal) with copyable CLI commands, formatted release notes, and in-app downloads.
- 📜 **In-App Change Logs & Crash Diagnostics**: Browse structured version history and inspect local error logs directly within the application.

### 🆕 What's New in Version 1.9.1 (8 December 2026)

Version **1.9.1** hardens universal Linux AppImage portability across rolling and modern distributions (including Ultramarine Linux and Fedora running Python 3.15, Debian 13, and Arch Linux) and refines GitHub documentation layout:

- **Removed (and Why)**:
  - *Host-Symlinked AppImage Virtual Environment (`python3 -m venv`)*: Removed the symlinked `usr/lib/readaloud/venv/bin/python3 -> /usr/bin/python3` virtual environment setup and host-Python `PYTHONPATH` fallback in `build_linux/build_appimage.sh`, because invoking host Python 3.13–3.15 against bundled CPython 3.12 C-extensions caused `ModuleNotFoundError: No module named 'numpy._core._multiarray_umath'` when `python3-numpy` or `pip` was absent on the host.
  - *Unguarded `.deb` Virtualenv `sys.path` Scan & Wildcard `pip*` Cleanup Glob*: Removed unconditional `/usr/lib/readaloud/venv` scanning across mismatched Python versions in `src/readaloud.in` and replaced the broad `pip*` cleanup glob in `build_linux/build_appimage.sh` so `piper` is never inadvertently stripped.
  - *Oversized `700px` Walkthrough Screenshots*: Replaced full-width `width="700"` screenshot tags in `README.md` because oversized images consumed excessive vertical space.
- **Added (and Why)**:
  - *Self-Contained CPython 3.12 Runtime & PyGObject Bundle in AppImage*: Bundled the standalone `python3.12` binary, `libpython3.12`, standard library (`lib-dynload`), PyGObject (`gi`), PyCairo (`cairo`), and complete wheel set (`piper-tts`, `onnxruntime`, `numpy`, `sounddevice`, `pypdf`, `beautifulsoup4`, `requests`, `Pillow`, `pathvalidate`) inside `AppDir` with `PYTHONHOME` and `PYTHONNOUSERSITE=1` isolation so the AppImage runs identically regardless of host Python version.
  - *Cross-Distro Fallback SONAMEs (`usr/lib/fallback`), `lib64` GI Typelibs & SSL Cert Auto-Discovery*: Bundled `libssl.so.3`, `libcrypto.so.3`, `libbz2.so.1.0`, `libcrypt.so.1`, `libmp3lame.so.0`, and `libportaudio.so.2` at the end of `LD_LIBRARY_PATH` alongside `/usr/lib64/girepository-1.0` typelib and `SSL_CERT_FILE` discovery so OpenSSL 4 / `lib64` distros (Ultramarine/Fedora) work out-of-the-box without overriding host GTK4/Wayland/Mesa drivers.
  - *Self-Contained Runtime Guard in `appimage_launcher.py`*: Added `_is_self_contained` detection in `sitecustomize.py` so legacy host-package hooks never inject host Python 3.13–3.15 paths into self-contained AppImages.
- **Updated & Visual Changes (and Why)**:
  - *GStreamer 1.26+ `Gst.init([])` Audio Pipeline Fix*: Replaced `Gst.init(None)` with `Gst.init([])` in `src/audio_backend.py` and `src/reader.py` because newer GStreamer 1.26+ GI typelibs on Fedora/Ultramarine reject `None` without `gi.overrides.Gst`, ensuring PipeWire/PulseAudio playback initializes reliably inside AppImages.
  - *20% Compact Walkthrough Screenshots & `.DirIcon` Enforcement*: Scaled all 9 walkthrough screenshots in `README.md` down by 20% (`width="700"` → `width="560"`) for balanced readability, normalized `chmod -R a+rX` permissions across `AppDir`, and enforced top-level `256×256` `.DirIcon` integration.

### 🆕 What's New in Version 1.9 — Major New Release (3 December 2026)

Version **1.9** is a major new release focused on near-instant playback responsiveness, multi-core and GPU hardware acceleration, seamless software updates, and cleaner text preprocessing:

- **Removed (and Why)**:
  - *Full-Document Blocking Wait Before Interactive Playback*: Removed the synchronous wait that held back audio until every sentence in a document finished synthesizing, because long articles caused 10–38 second startup delays; replaced with progressive sentence streaming.
  - *Redundant Per-Playback Model Reloads & Shared Config Mutation*: Removed unconditional `PiperVoice.load()` disk re-reads on every Play click and shared `sample_rate` mutation, because re-reading 60–120 MB ONNX models added unnecessary latency and risked pitch bleed; replaced with `VoiceSessionCache`.
  - *CPU-Only Windows ONNX Runtime Pin & Obsolete Documentation*: Replaced CPU-only `onnxruntime` on Windows with `onnxruntime-directml` so DirectX 12 GPUs can accelerate synthesis, removed outdated 3-speed and legacy `.json` Flatpak manifest references in `README.md`, and removed raw unformatted Markdown `Gtk.TextView` release notes and missing `emblem-ok-symbolic` icon lookups in the updater.
- **Added (and Why)**:
  - *Progressive Audio Streaming (`StreamingPCMBuffer` & `play_stream`)*: Cuts Time-to-First-Audio by 26×–40× (~213–355 ms on `low`/`medium` voices, ~944 ms on `high` voices) while retaining word highlighting and ±15s seeking.
  - *LRU Voice Session Cache & Startup Pre-Warming*: Keeps up to 2 active ONNX voice sessions warm in memory so even the first Play click responds immediately.
  - *Adaptive Multi-Core CPU & GPU Acceleration (`src/acceleration.py`)*: Parallelizes multi-sentence CPU synthesis (up to 1.94× faster) and enables GPU acceleration (DirectML on Windows, CUDA on Linux) with a 3-phoneme self-test and automatic CPU fallback.
  - *OS-Aware GitHub Software Update Checker (`src/software_updater.py`)*: Detects the user's exact OS and install format to present tailored upgrade paths, copyable commands, and direct downloads.
  - *Automatic `-`, `>`, and `<` Cleansing*: Strips bullet dashes, dividers, blockquote arrows, and angle brackets automatically when `Automatically Remove All Tags` is active while spacing hyphenated words cleanly for natural speech.
- **Updated & Visual Changes (and Why)**:
  - *Software Update Dialog Polish*: Embedded the vector application icon in GResource (`create_app_icon_image`) and added a native Pango Markdown renderer (`build_formatted_release_notes_widget`) so update dialogs never show broken icons or raw `**` / `###` syntax.
  - *Instant Playback UI Transition & Primary Menu Controls*: Dismisses the generation overlay as soon as Sentence 1 streams, and adds `Hardware Acceleration` (`Auto`, `GPU`, `CPU Only`) and `Check for Updates…` to the primary menu.

### 🎙️ Voice Quality Levels & Multi-Speaker Models

#### Quality
Voices are trained at one of 4 "quality" levels:
- **`x_low`** — 16Khz audio, 5-7M params
- **`low`** — 16Khz audio, 15-20M params
- **`medium`** — 22.05Khz audio, 15-20M params
- **`high`** — 22.05Khz audio, 28-32M params

#### Multi-Speaker
Some voices contain multiple speakers, which captures the style of multiple people within a single model.
Multi-speaker models can quickly switch between different speakers, but the quality of an individual speaker may be less than a single speaker model.

---

## ⌨️ Keyboard Shortcuts

| Action | Shortcut |
| :--- | :--- |
| **Play / Pause** | `Ctrl + P` / `Space` / `F5` |
| **Stop Playback** | `Escape` |
| **Save Audio to File** | `Ctrl + E` |
| **Increase Speed (+0.1)** | `Ctrl + Up` |
| **Decrease Speed (-0.1)** | `Ctrl + Down` |
| **Open Text File** | `Ctrl + O` |
| **Save Text to File** | `Ctrl + S` |
| **New Document Tab** | `Ctrl + T` |
| **Close Active Tab** | `Ctrl + W` |
| **Zoom In** | `Ctrl + +` / `Ctrl + =` / `Ctrl + Scroll Up` |
| **Zoom Out** | `Ctrl + -` / `Ctrl + Scroll Down` |
| **Reset Zoom (100%)** | `Ctrl + 0` |
| **Keyboard Shortcuts Help** | `Ctrl + ?` |
| **Quit Application** | `Ctrl + Q` |

---

## 💻 System & Software Requirements

ReadAloud runs fully offline using on-device Piper neural speech models and ONNX Runtime. Below are the hardware and operating system requirements:

### Minimum Requirements (Basic / Normal Voice Playback)
*Suitable for real-time speech playback with `medium`, `low`, and `x_low` voice models.*

| Component | Minimum Specification |
| :--- | :--- |
| **Processor** | 1.6 GHz or faster, 2-core processor (x86-64, ARM64, or Apple Silicon with SSE4.2 / NEON) |
| **Operating System** | • **Windows**: Windows 11, Windows Server 2025, or Windows Server 2022 *(Note: Microsoft official consumer support for Windows 10 ended in October 2025, though ReadAloud continues to run with MSVC 2022 runtime)*<br/>• **Linux**: Ubuntu 22.04 LTS+, Debian 12+, Fedora 38+, Arch Linux with GTK 4.6+ & Libadwaita 1.0+<br/>• **macOS**: macOS 12 (Monterey) or later |
| **Memory (RAM)** | 4 GB RAM (or 2 GB minimum available system memory) |
| **Hard Disk Space** | 4 GB of available storage space for application executable, GTK4 runtime, and pre-bundled 35 offline neural voice models |
| **Display** | 1280 × 768 minimum screen resolution |
| **Graphics Card & Drivers** | DirectX 11 / OpenGL 3.3 capable GPU (Intel HD Graphics 4000+, AMD Radeon R5/HD 7000+, NVIDIA GeForce 400 series or newer with standard WDDM 1.2+ drivers; Mesa llvmpipe software rasterizer supported as fallback) |
| **Audio Output** | Standard audio output device, sound card, or headphone jack (DirectSound / WASAPI on Windows, PulseAudio / PipeWire / ALSA on Linux, CoreAudio on macOS) |

### Recommended Requirements (High-Quality Voices & Batch Synthesis)
*Recommended for high-fidelity `high` quality voice models (28–32M parameters), instant book chapter audio rendering, and fast multi-tab playback.*

| Component | Recommended Specification |
| :--- | :--- |
| **Processor** | 2.5 GHz or faster quad-core (4 cores / 8 threads) or higher (Intel Core i5/i7 8th Gen+, AMD Ryzen 3000+, Snapdragon X Elite, Apple Silicon M1/M2/M3/M4) with AVX2 / FMA instruction support |
| **Operating System** | • **Windows**: Windows 11 64-bit (23H2 or newer), Windows Server 2025<br/>• **Linux**: Ubuntu 24.04 LTS+, Fedora 40+<br/>• **macOS**: macOS 14 (Sonoma) or newer |
| **Memory (RAM)** | 8 GB RAM or higher for rapid multi-tab processing and uncompressed high-fidelity audio buffers |
| **Hard Disk Space** | 8 GB of available space on a solid-state drive (NVMe SSD recommended for instant model loading and audio WAV/MP3 rendering) |
| **Display** | 1920 × 1080 (Full HD) or higher resolution with 100% or 125% DPI scaling |
| **Graphics Card & Drivers** | Dedicated or modern integrated GPU with Direct3D 12 / Vulkan / Metal support:<br/>• **NVIDIA**: GeForce GTX 1050 / RTX 2060 or newer (GeForce Game Ready / Studio Driver 535.xx or later)<br/>• **AMD**: Radeon RX 5000 / 6000 series or newer (AMD Software: Adrenalin Edition 23.x or later)<br/>• **Intel**: Intel Iris Xe Graphics, Arc A-Series, or UHD 630+ (Intel Graphics Driver 31.0.101.4000 or newer)<br/>• **Apple**: Apple Silicon Integrated GPU (M1, M2, M3, M4 with Metal 3) |
| **Audio Output** | 24-bit / 48kHz or 96kHz low-latency stereo output device or USB DAC |

---

## 📦 Installation & Downloads

Official releases are published on the **[GitHub Releases Page](https://github.com/Zackarious/ReadAloud/releases/latest)**.

> [!NOTE]
> **Multi-Volume Split File Downloads**:
> Because ReadAloud pre-bundles 35 offline neural voice models and full runtime engines (~2.4 GB uncompressed), large packages are split into 1800 MB volumes (`.001`, `.002`) to strictly adhere to GitHub's 2.0 GiB release asset ceiling. Download all numbered parts into the same folder before opening or extracting.

### 🪟 Microsoft Windows (10 / 11 / Server)

- 💽 **Windows Setup Installer (x64)**: Download all 3 setup files into the same folder, then double-click the `.exe` to run the setup wizard:
  - [`ReadAloud-1.9.1-Windows-Setup-x64.exe`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-Windows-Setup-x64.exe) (Setup Launcher, 2.5 MB)
  - [`ReadAloud-1.9.1-Windows-Setup-x64-1.bin`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-Windows-Setup-x64-1.bin) (Part 1 Data Slice, 1.8 GB)
  - [`ReadAloud-1.9.1-Windows-Setup-x64-2.bin`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-Windows-Setup-x64-2.bin) (Part 2 Data Slice, 706 MB)
  - Full Inno Setup installer with desktop and Start Menu integration.
  - **Smart Component Detection & Auto-Download**: If either `ReadAloud-1.9.1-Windows-Setup-x64-1.bin` or `ReadAloud-1.9.1-Windows-Setup-x64-2.bin` is missing, Setup automatically detects the missing file(s) before file extraction begins, prompts for confirmation, and automatically downloads them directly from GitHub into your setup folder.
  - Pre-bundles all 35 neural voices, DirectX 12 DirectML GPU-capable ONNX Runtime, GTK4/Libadwaita runtimes, and MSVC 2022 libraries.
  - Supports silent enterprise installation: `ReadAloud-1.9.1-Windows-Setup-x64.exe /VERYSILENT /SUPPRESSMSGBOXES`
- 💼 **Windows Portable Edition (x64)**: Download [`ReadAloud-1.9.1-Windows-Portable-x64.7z.001`](https://github.com/Zackarious/ReadAloud/releases/latest) and [`ReadAloud-1.9.1-Windows-Portable-x64.7z.002`](https://github.com/Zackarious/ReadAloud/releases/latest) into the same folder, then extract with 7-Zip or WinRAR.
- ⚡ **Windows Portable Edition (ARM64)**: Download [`ReadAloud-1.9.1-windows-arm64-portable.zip.001`](https://github.com/Zackarious/ReadAloud/releases/latest) and [`ReadAloud-1.9.1-windows-arm64-portable.zip.002`](https://github.com/Zackarious/ReadAloud/releases/latest) into the same folder, then extract with 7-Zip, WinRAR, or Windows Explorer.
  - Native ARM64 build for Microsoft Surface Pro, Snapdragon X Elite, and Windows on ARM devices.

---

### 🐧 Linux (GNOME, KDE Plasma, XFCE & All Environments)

ReadAloud is fully supported across all Linux distributions and desktop environments.

#### Native Debian / Ubuntu Package (`.deb`)
Download the official `.deb` package from the **[Releases Page](https://github.com/Zackarious/ReadAloud/releases/latest)**:
```bash
# Install via APT (automatically resolves system dependencies)
sudo apt update
sudo apt install ./readaloud_1.9.1_amd64.deb

# Launch ReadAloud
readaloud
```

#### Standalone Linux AppImage (`.AppImage`)
Download the standalone AppImage launcher directly:
- [`ReadAloud-1.9.1-linux-x86_64.AppImage`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-linux-x86_64.AppImage) (Standalone Launcher, ~1 MB)

Launch directly:
```bash
# Make executable and launch
chmod +x ReadAloud-1.9.1-linux-x86_64.AppImage
./ReadAloud-1.9.1-linux-x86_64.AppImage
```

- **Self-Contained Cross-Distro Python 3.12 Runtime**: The assembled AppImage bundles its own isolated CPython 3.12 interpreter, standard library, PyGObject/Cairo bindings, `lib64` GObject Introspection typelib discovery, and fallback SONAME libraries (`libssl.so.3`, `libbz2.so.1.0`, `libcrypt.so.1`), running out-of-the-box on Ubuntu, Debian, Fedora, Ultramarine Linux (Python 3.15), Arch Linux, openSUSE, and Linux Mint with zero dependency on host Python versions or `pip`.
- **Native Libadwaita Setup & Auto-Download**: If either data slice (`ReadAloud-1.9.1-linux-x86_64.AppImage.001` or `ReadAloud-1.9.1-linux-x86_64.AppImage.002`) is missing, ReadAloud automatically detects missing components on launch and displays a unified native Libadwaita setup window featuring real-time download speed (MB/s), time-remaining estimates (ETA), interactive Pause / Resume controls with HTTP Range resumption, and automatic assembly into a high-performance offline runtime.
- **Manual Download (Alternative)**: Download both data slices into the same folder alongside the AppImage before running:
  - [`ReadAloud-1.9.1-linux-x86_64.AppImage.001`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-linux-x86_64.AppImage.001) (Part 1 Data Slice, 1.8 GB)
  - [`ReadAloud-1.9.1-linux-x86_64.AppImage.002`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.1/ReadAloud-1.9.1-linux-x86_64.AppImage.002) (Part 2 Data Slice, 560 MB)

---

### 🍏 Apple macOS (Apple Silicon & Intel)

#### Standalone macOS Universal Application (`.zip`)
Download the multi-volume macOS Universal split files from the **[Releases Page](https://github.com/Zackarious/ReadAloud/releases/latest)**:
- [`ReadAloud-1.9.1-macos-universal.zip.001`](https://github.com/Zackarious/ReadAloud/releases/latest)
- [`ReadAloud-1.9.1-macos-universal.zip.002`](https://github.com/Zackarious/ReadAloud/releases/latest)

Extract and run:
```bash
# Extract multi-volume zip using 7-Zip, The Unarchiver, or Terminal:
7z x ReadAloud-1.9.1-macos-universal.zip.001
# Or in Terminal:
cat ReadAloud-1.9.1-macos-universal.zip.* > ReadAloud.zip && unzip ReadAloud.zip

# Move ReadAloud.app to Applications
mv ReadAloud.app /Applications/
```

#### From Flathub (Coming Soon)

Flathub publication is currently pending submission and review. Once published, ReadAloud will be available directly via:

```bash
# Install ReadAloud (once published)
flatpak install flathub im.zackarious.ReadAloud

# Run ReadAloud
flatpak run im.zackarious.ReadAloud
```

### Building Flatpak Locally

To build and test the Flatpak package locally:

```bash
# Clone the repository
git clone https://github.com/zackarious/ReadAloud.git
cd ReadAloud

# Build and install locally
flatpak-builder --user --install --force-clean _flatpak_build im.zackarious.ReadAloud.yaml

# Run local build
flatpak run im.zackarious.ReadAloud
```

### Building from Source (Native Meson)

#### System Requirements & Dependencies

- **Python**: `>= 3.10`
- **GTK 4**: `gtk4 >= 4.12`
- **Libadwaita**: `libadwaita-1 >= 1.4`
- **GStreamer**: `gstreamer-1.0`, `gstreamer-plugins-base`, `gstreamer-plugins-good`, `gstreamer-plugins-ugly` (for MP3)
- **Meson**: `>= 1.0`
- **Ninja**: `>= 1.10`
- **Piper TTS**: `piper-tts`, `onnxruntime`

#### Build and Install

```bash
# Setup build directory
meson setup build --prefix=/usr/local

# Compile resources and translations
ninja -C build

# Run automated validation tests
ninja -C build test

# Install onto your system
sudo ninja -C build install
```

---

## 🧪 Automated Testing & Quality Assurance Suite

### Purpose of Testing
Automated testing in ReadAloud serves as the bedrock of application stability, security, and performance across diverse desktop operating systems. Because ReadAloud unites real-time on-device neural text-to-speech synthesis with a reactive GTK 4 and Libadwaita user interface, comprehensive test coverage is essential to guarantee that every subsystem performs predictably under intensive workloads. The test suite thoroughly validates the entire audio synthesis pipeline, from local ONNX model discovery, LRU voice session caching, progressive sentence streaming, adaptive multi-core CPU inference, and GPU hardware acceleration fallback to calibrated playback speeds, pitch preservation, and multi-format audio encoding in MP3, WAV, OGG, and FLAC. It rigorously exercises document parsing across plain text, Markdown, PDF, and EPUB files, ensuring that chapter extraction, expanded tag and symbol cleansing (`()`, `[]`, `|`, `#`, `*`, `-`, `>`, `<`), and intelligent sentence segmentation function flawlessly without dropping text or creating unnatural pauses. Furthermore, the tests verify thread-safe coordination between background audio generation workers and the main GTK application loop, confirming that progress HUDs, cancellation signals, ±15s streaming seeks, and dynamic word highlighting remain synchronized without race conditions or memory leaks. Integration tests also simulate network resilience, validating OS-aware GitHub release checking with rate-limit fallbacks, Wikimedia REST API autocomplete suggestions, weekly Top 25 Report scraping, in-memory thumbnail caching, and graceful offline fallbacks. By maintaining regression resistance across every core subsystem, automated testing guarantees an ethical, completely offline, and dependable reading companion for every user.

### Test Execution & Results Summary

Automated testing was conducted on **8 December 2026** alongside the release of version **v1.9.1**. A total of **367 tests** were executed across the entire test suite covering 32 test modules. **367 tests passed and 0 tests failed** (0 errors), achieving a **100% pass rate**.

| Metric | Result |
| :--- | :--- |
| **Date Conducted** | 8 December 2026 |
| **Target Version** | ReadAloud v1.9.1 |
| **Total Tests Conducted** | **367** |
| **Tests Passed** | **367 (100%)** |
| **Tests Failed** | **0 (0%)** |
| **Errors** | **0** |
| **Execution Duration** | ~5.5 seconds |
| **Test Runner** | Python `unittest` (`python3 -m unittest discover -s tests`) |

### Test Suite Module Breakdown

| Test Module | Focus Area / Subsystem | Tests Conducted | Passed | Failed |
| :--- | :--- | :---: | :---: | :---: |
| `tests/test_about_window.py` | About dialog metadata, version parity, Change Logs, and GPLv3 attribution | 7 | 7 | 0 |
| `tests/test_acceleration.py` | GPU execution provider detection, CPU topology tuning, and warmup fallback | 7 | 7 | 0 |
| `tests/test_appimage_launcher.py` | Standalone AppImage launcher slice detection, Range resumption, and self-contained runtime hooks | 16 | 16 | 0 |
| `tests/test_audio_playback_fallback.py` | Audio pipeline fallbacks across GStreamer and SoundDevice drivers | 8 | 8 | 0 |
| `tests/test_auto_remove_tags_and_font_popup.py` | Tag/symbol stripping (`()`, `[]`, `\|`, `#`, `*`, `-`, `>`, `<`), live suppression, and zoom capsule | 19 | 19 | 0 |
| `tests/test_bubble.py` | Word tracking bubble geometry, layout coordinates, and highlight tags | 37 | 37 | 0 |
| `tests/test_button_recolour.py` | Signature highlight yellow `#f6d32d` button styling and states | 5 | 5 | 0 |
| `tests/test_cached_playback.py` | Audio chunk caching, buffer memory reuse, and repeat playback | 7 | 7 | 0 |
| `tests/test_demos.py` | Preset voice demo scripts, speed/pitch configurations, and overwrite guards | 6 | 6 | 0 |
| `tests/test_document_importer.py` | Multi-format file ingestion, EPUB chapter extraction, and text decoding | 6 | 6 | 0 |
| `tests/test_drag_and_drop.py` | File dropzone signaling, multi-file queuing, and drag hover feedback | 18 | 18 | 0 |
| `tests/test_dropdown_full_text.py` | Dropdown text label overflow protection and ellipsis handling | 2 | 2 | 0 |
| `tests/test_editable_during_playback.py` | Document editor read-only locking and post-playback restoration | 1 | 1 | 0 |
| `tests/test_error_logger.py` | Structured crash logging, diagnostics formatting, and test session isolation | 11 | 11 | 0 |
| `tests/test_export_filename.py` | Audio export path sanitization and multi-format filename generation | 5 | 5 | 0 |
| `tests/test_fixed_pitch_and_dropdown_tick.py` | Pitch preservation across speed changes and active menu checkmarks | 4 | 4 | 0 |
| `tests/test_generation_cancellation.py` | Instant worker cancellation, background thread termination, and HUD reset | 6 | 6 | 0 |
| `tests/test_highlight_and_language_tick.py` | Dynamic word highlight tag lifecycle and language radio checkmarks | 8 | 8 | 0 |
| `tests/test_paths.py` | Cross-platform model paths, user directories, and GResource locations | 6 | 6 | 0 |
| `tests/test_pause_voice_switch.py` | Playback pause/resume cycles, voice hot-swapping, and position markers | 10 | 10 | 0 |
| `tests/test_playback_seek_buttons.py` | Backward and forward 15-second skip buttons and seek boundaries | 10 | 10 | 0 |
| `tests/test_shortcuts.py` | Keyboard accelerators (`Space`, `Escape`, `Ctrl+O`, `Ctrl+S`, `Ctrl+T`) | 16 | 16 | 0 |
| `tests/test_software_updater.py` | GitHub release checking, OS-specific upgrade profiles, embedded icon, and Pango Markdown notes | 11 | 11 | 0 |
| `tests/test_speed_dropdown.py` | Speech speed menu items (`Slower` through `Super Fast`) and model rates | 6 | 6 | 0 |
| `tests/test_streaming_playback.py` | `StreamingPCMBuffer` seeking/EOF, Sentence-0 streaming TTFA, and parallel sentence order | 5 | 5 | 0 |
| `tests/test_system_integrity.py` | Model discovery, metadata validation, and ONNX Runtime environment checks | 12 | 12 | 0 |
| `tests/test_tab_navigation_buttons.py` | Tab bar hover chevrons, auto-scroll positioning, and crossfade signals | 6 | 6 | 0 |
| `tests/test_tab_system.py` | Multi-tab document management, tab reordering, and close confirmation | 19 | 19 | 0 |
| `tests/test_text_tools.py` | Sentence segmentation, symbol cleansing, paragraph gaps, and hyphenation | 56 | 56 | 0 |
| `tests/test_voice_session_cache.py` | Bounded LRU ONNX session caching, provider fallback, and per-reader config isolation | 2 | 2 | 0 |
| `tests/test_wikipedia_importer.py` | REST API autocomplete, Top 25 table scraping, and thumbnail caching | 25 | 25 | 0 |
| `tests/test_word_wrap.py` | TextView margin calculations, word wrapping, and window resize adaptability | 10 | 10 | 0 |
| **Total Test Suite** | **Comprehensive Full System & Regression Validation** | **367** | **367** | **0** |

---

## 📁 Repository Structure

```
ReadAloud/
├── data/
│   ├── badges/                         # Download badges (Windows, AppImage, Flathub)
│   ├── icons/                          # Application icons (scalable SVG & symbolic)
│   ├── screenshots/                    # AppStream & GitHub showcase screenshots
│   ├── im.zackarious.ReadAloud.desktop # Desktop entry definition
│   ├── im.zackarious.ReadAloud.gschema # GSettings schema
│   └── im.zackarious.ReadAloud.metainfo.xml.in # AppStream metadata & release notes
├── models/                             # Bundled Piper ONNX voice models
├── po/                                 # Internationalization & gettext translations
├── scripts/
│   └── benchmark_synthesis.py          # Reproducible TTS latency & throughput benchmark
├── src/
│   ├── main.py                         # Application entrypoint, About & Change Logs UI
│   ├── window.py                       # Main application window, tabs & tag cleansing
│   ├── reader.py                       # Streaming & parallel TTS engine, VoiceSessionCache & export
│   ├── acceleration.py                 # GPU execution provider detection & CPU thread topology
│   ├── audio_backend.py                # GStreamer & PortAudio streaming/buffer playback backends
│   ├── software_updater.py             # OS-aware GitHub update checker, downloader & Markdown notes
│   ├── pipervoice.py                   # Piper TTS model wrapper & discovery
│   ├── document_importer.py            # TXT, MD, PDF & EPUB chapter importer
│   ├── wikipedia_importer.py           # Wikipedia autocomplete search & Top 25 Trending importer
│   ├── bubble.py                       # Floating always-on-top listener bubble
│   ├── error_logger.py                 # Crash session tracking & structured error diagnostics
│   ├── demos.py                        # Preset voice demos & configuration
│   └── window.ui                       # GTK 4 UI blueprint/template
├── tests/                              # 32 automated regression test modules (367 tests)
├── im.zackarious.ReadAloud.yaml        # Flatpak manifest definition
├── meson.build                         # Top-level Meson build definition
└── README.md                           # Documentation
```

---

## 🤝 Contributing

Contributions, bug reports, and feature suggestions are welcome!

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📜 License & Acknowledgments

- **License**: GNU General Public License v3.0 or later ([`GPL-3.0-or-later`](LICENSE)).
- **Original Parolu Project**: Created by [Walter Bernard](https://github.com/wbernard/parolu). ReadAloud is an evolution featuring enhanced English voice support, playback pausing, real-time tracking, multi-format audio export, and UI accessibility improvements.
- **Piper TTS**: Fast, local neural text-to-speech engine created by Michael Hansen ([Rhasspy / Piper](https://github.com/rhasspy/piper)).
- **Voices**: Voice models are provided by the [Piper Voices project](https://github.com/rhasspy/piper-voices) under their respective open licenses.
