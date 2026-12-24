# ReadAloud

<p align="center">
  <img src="data/icons/hicolor/scalable/apps/im.zackarious.ReadAloud.svg" alt="ReadAloud Logo" width="128" height="128"/>
</p>

<p align="center">
  <strong>An elegant, private, offline Text-to-Speech reader for Windows, Linux (GNOME, KDE Plasma & more), and macOS.</strong>
</p>

<p align="center">
  <a href="https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Setup-x64.exe"><img src="data/badges/download-windows.svg" alt="Download for Windows (.exe)" height="56"/></a>
  <a href="https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-linux-x86_64.AppImage"><img src="data/badges/download-appimage.svg" alt="Download for Linux (.AppImage)" height="56"/></a>
  <img src="data/badges/download-flathub.png" alt="Download on Flathub (Coming Soon)" height="56"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.9.7-blue.svg" alt="Version 1.9.7"/>
  <img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg" alt="GPL-3.0 License"/>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-0078D6.svg" alt="Platform: Windows, Linux & macOS"/>
  <img src="https://img.shields.io/badge/Desktop-GNOME%20%7C%20KDE%20Plasma%20%7C%20Windows%20%7C%20macOS-green.svg" alt="Desktop: GNOME, KDE Plasma, Windows & macOS"/>
  <img src="https://img.shields.io/badge/GTK-4-green.svg" alt="GTK 4"/>
  <img src="https://img.shields.io/badge/Libadwaita-1.0-purple.svg" alt="Libadwaita"/>
  <img src="https://img.shields.io/badge/Engine-Piper%20TTS-orange.svg" alt="Piper TTS"/>
</p>

---

**ReadAloud** is a modern, privacy-focused, cross-platform text-to-speech desktop application crafted with GTK4 and Libadwaita. Built for both **Microsoft Windows (10/11)** and **Linux** (including **GNOME**, **KDE Plasma**, Cinnamon, MATE, and XFCE), ReadAloud delivers a native, responsive experience across operating systems and desktop environments. Powered by the high-performance Piper neural speech engine with progressive sentence streaming and optional multi-core CPU & GPU hardware acceleration, ReadAloud transforms your written text into rich, natural-sounding audio across diverse voices, accents, pitches, and speeds—complete with synchronized word highlighting, intelligent sentence segmentation, seamless playback controls, preset demos, and voice-optimized audio export.

Unlike conventional cloud-based voice assistants and commercial speech tools, ReadAloud's speech synthesis runs completely offline. Every syllable is synthesized locally on your own machine using efficient on-device neural models—with no telemetry and no text sent to cloud TTS servers. Optional features (the Wikipedia Importer, Web Article URL Importer, Check for Updates, and the lightweight Debian `.deb` first-run voice pack download) only connect to the internet when you use them. Your personal documents, confidential manuscripts, private notes, and generated recordings remain entirely private, secure, and under your absolute personal control at all times.

ReadAloud is proud to be free and open-source software, licensed under the GNU General Public License v3.0. There are no subscriptions, no recurring fees, no locked paywalls, and no artificial daily usage limits. Transparent by design, the entire source code is openly audited and maintained by the community on GitHub at [https://github.com/Zackarious/ReadAloud](https://github.com/Zackarious/ReadAloud). Whether you are proofreading drafts, studying long articles, creating audio notes, or enhancing accessibility on Windows or Linux, ReadAloud offers an ethical, dependable, and always-accessible speech companion that forever puts your personal privacy and freedom first.

<p align="center">
  <a href="https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Setup-x64.exe"><strong>📥 Download ReadAloud for Windows (ReadAloud-1.9.7-Windows-Setup-x64.exe)</strong></a>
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

To make sure your listening experience sounds as natural as possible, ReadAloud quietly cleans up your text behind the scenes. When automatic tag removal is enabled, it filters out distracting formatting symbols—including round `()` and square `[]` brackets, Markdown pipes `|`, hashes `#`, stars `*`, bullet or divider hyphens `-`, and angle brackets `>` and `<`—on import, paste, and live typing so you only hear smooth, clear speech rather than awkward interruptions. When dragging and dropping a file, all five cleanup options start pre-selected so you can quickly untick anything you want to keep.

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

As of **Version 1.9**, ReadAloud starts reading almost instantly—no more waiting for an entire article or chapter to finish preparing before you hear a word. It generates the very first sentence right away (typically in under a second) and begins speaking immediately while quietly preparing the rest of your text in the background. It also keeps your favorite voice warmed up and ready in memory, so pressing **Play** feels snappy every time.

To speed things up even more, **Version 1.9** also introduced smart **CPU and GPU (graphics card) generation**:

- **Multi-Core CPU Speed**: Instead of relying on just one part of your computer's processor, ReadAloud automatically shares the workload across multiple CPU cores when preparing `low` and `medium` voices—making long articles and book chapters finish noticeably faster (while giving larger `high`-quality voices your processor's full focus so they stay smooth and responsive).
- **Optional GPU (Graphics Card) Acceleration**: If your computer has a compatible graphics card—such as a DirectX 12 card on **Windows** or an NVIDIA card on **Linux**—ReadAloud can use it to help generate speech even faster. It runs a quick safety check automatically and quietly falls back to your CPU if your graphics driver isn't supported, so playback always works reliably. You can leave this on **Auto (Recommended)** or switch between **GPU** and **CPU Only** anytime from the **Hardware Acceleration** menu.

When saving full audio files (or preparing heavy voice models on slower computers), a clean, see-through status display appears on screen with a loading spinner, progress bar, live percentage, and a simple countdown in seconds so you always know how soon the task will finish. If you change your mind or picked the wrong passage, click the **Cancel** button (or press `Escape`) at any time—added in **Version 1.8.5**—to stop generation immediately and return straight to your text.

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
- 🔒 **Offline Speech & Privacy**: Text synthesis runs entirely on your machine using local ONNX neural models—zero cloud TTS servers or telemetry. Optional online tools (Wikipedia, web article URLs, update checks, and `.deb` voice pack downloads) only connect on demand.
- ⚡ **Instant Progressive Streaming & Voice Session Cache**: Begins speaking immediately after the first sentence is synthesized (~0.2–0.9s Time-to-First-Audio) while synthesizing remaining sentences in the background, paired with an LRU voice session cache and background startup pre-warming so neural models stay hot in memory.
- 🚀 **Multi-Core CPU & GPU Hardware Acceleration**: Adaptive multi-core CPU inference pipeline plus dedicated GPU acceleration (`Auto`, `GPU`, `CPU Only`) via DirectX 12 DirectML on Windows and NVIDIA CUDA on Linux, guarded by a warmup self-test with automatic CPU fallback.
- 🗣️ **Curated Offline English Neural Voices**: Includes 40 natural-sounding UK (12) and US (28) English voices across multiple voice actors, qualities (`low`, `medium`, `high`), and styles—pre-bundled in AppImage, Flatpak, Windows, and macOS builds, and downloaded on demand in the lightweight Debian `.deb` installer.
- 📄 **Multi-Format Document & Web Importer**: Drag and drop `.txt`, `.md`, Microsoft Word `.docx`, `.pdf`, or `.epub` files (splitting multi-chapter books and headings into separate tabs), or paste any web article URL (`Ctrl + Shift + U`) to extract clean, distraction-free prose.
- 👓 **Accessibility & Reading Comfort**: Includes an offline **OpenDyslexic** font toggle (`Ctrl + Shift + D`), 3 line/letter spacing presets, 6 low-glare paper tints (Warm Cream, Classic Sepia, Soft Sage, Calm Sky, Warm Night, System Default), and a Full-Screen Focus Mode (`Ctrl + Shift + F`).
- 🧭 **Navigation & Session Continuity**: Live word count and remaining duration clock, seekable timeline scrub bar, click-any-word live jump, in-app volume slider, loop playback with configurable pause gap (`Ctrl + L`), and persistent reading bookmarks saved across restarts.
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
  - **SubRip Subtitles (`.srt`)**: Export time-synced, two-line caption files alongside MP3/WAV narration or as standalone `.srt` files.
- 🎚️ **5 Calibrated Speech Speeds**: Choose between `Slower`, `Slow`, `Normal`, `Fast`, and `Super Fast` speeds—custom-calibrated across all 40 neural voice models with pitch preservation and keyboard shortcut navigation (`Ctrl + Up` / `Ctrl + Down`).
- 🔍 **Dynamic Text Zoom**: Scale editor font from 70% to 1000% via the circular tab-bar zoom capsule, shortcuts (`Ctrl +`, `Ctrl -`, `Ctrl 0`), or `Ctrl` + Mouse Wheel.
- 🔄 **OS-Aware Software Update Checker**: Built-in `Check for Updates…` dialog in the primary menu and About window that detects your OS, CPU architecture, and package format (Windows Setup vs. Portable, Windows ARM64, Linux AppImage, Debian `.deb`, Flatpak, or macOS Universal) with copyable CLI commands, formatted release notes, and in-app downloads.
- 📜 **In-App Change Logs & Crash Diagnostics**: Browse structured version history and inspect local error logs directly within the application.

### 🆕 What's New in Version 1.9.7 (23 December 2026)

Version **1.9.7** expands ReadAloud's curated offline voice library from **35 to 40 English voices**, adding **1 new UK voice** (`southern_english_female` medium) and **4 new US voices** (`hifi_tts_92`, `kathleen` medium, `mike`, and `reza_ibrahim`) with tuned pitch and five-step speed settings, while removing the lower-quality `sam` US voice. It also ensures all 40 voices are properly packaged inside Flatpak and Meson builds (`models/meson.build`).

To keep downloads friendly and well under GitHub's file-size limit, the Debian/Ubuntu `.deb` installer is now lightweight and automatically downloads balanced UK and US offline voice packs on first launch (or anytime from **Menu → Download Offline Voices…**), and multi-part Windows, Linux AppImage, and macOS downloads are now split into **50/50 balanced halves**. Behind the scenes, new automated integrity checks, retry limits, and corrupt-archive cleanup make installs, downloads, and future updates much more dependable.

### 🆕 What's New in Version 1.9.6 (22 December 2026)

Version **1.9.6** makes ReadAloud more dependable across Linux, Windows, and macOS by fixing a collection of behind-the-scenes file, folder, and naming quirks. Voices with uppercase filenames or stored in folders with special characters now load properly without showing duplicates, e-books and Word documents with unusual internal paths open cleanly, and saving audio or text avoids common Windows filename errors and gives a clear message if you pick a remote/virtual folder.

On native Linux and AppImage builds, ReadAloud now keeps its settings, bookmarks, and logs neatly inside `~/.local/share/readaloud/` while automatically reading any older files left in `~/.local/share/`—so nobody loses their preferences. It also uses UTF-8 encoding everywhere so accented language names work smoothly on every computer.

### 🆕 What's New in Version 1.9.5 (22 December 2026)

Version **1.9.5** fixes a Linux folder-naming bug so manually added Piper voice models show up automatically in the AppImage. ReadAloud now checks both `~/.local/share/readaloud/models/` and `~/.local/share/ReadAloud/models/`, so you no longer have to copy files between folders—and existing setups keep working seamlessly.

### 🆕 What's New in Version 1.9.4 (20 December 2026)

Version **1.9.4** adds a friendly **Donate** button on the **About** page for anyone who would like to help ReadAloud grow. Clicking it opens a clean **Support ReadAloud** window with one-click copy buttons and full-color icons for **Bitcoin**, **Ethereum**, **Bitcoin Cash**, **Monero**, and **Dogecoin**—all built right into the app so everything still works offline.

### 🆕 What's New in Version 1.9.3 (20 December 2026)

Version **1.9.3** tidies up the **Import from Wikipedia** window so it fits comfortably inside the main ReadAloud screen without stretching too wide. Long trending article titles and descriptions now trim or wrap neatly inside their columns, preventing layout warnings on modern Linux desktops like Ultramarine and Fedora.

The empty-tab **Drag & Drop** welcome card has also been redesigned to feel calmer and easier to read. It removes the cluttered bullet points and symbol-stripping text, replacing them with a friendly prompt and a separate rounded **Supported files** bubble showing `.TXT`, `.MD`, `.DOCX`, `.PDF`, and `.EPUB` badges that match Light mode, Dark mode, and all six paper tints.

The close-window audio prompt is now simpler too: it displays a friendly audio icon and asks **"Save Audio Before Closing?"** with just **Don't Save** and **Save**. Only if you choose **Save**—and have more than one unsaved tab open—does it ask whether to save the current tab or all tabs.

### 🆕 What's New in Version 1.9.2 (19 December 2026)

Version **1.9.2** adds new comfort, navigation, and import/export tools across the app. You can now switch to a built-in offline **OpenDyslexic** font with wider line spacing, pick from 6 gentle low-glare paper tints to reduce eye strain, or enter a distraction-free **Full-Screen Focus Mode**. A new bar above the playback controls shows your word count, remaining time, a working timeline slider you can click or drag, loop playback with a pause gap, and an in-app volume slider—and ReadAloud remembers your open tabs and reading position when you reopen it.

This release also adds **Microsoft Word (`.docx`)** import, **time-synced subtitle (`.srt`)** export alongside your audio files, and **web article URL import** so you can paste any news, blog, or guide link to listen without menus or ads. PDF drag-and-drop now works inside Flatpak builds, paper tints update immediately on GNOME 50, timeline scrubbing stays smooth, and the import cleanup checkboxes now start pre-ticked so you can simply untick anything you want to keep.

### 🆕 What's New in Version 1.9.1 (8 December 2026)

Version **1.9.1** makes the standalone Linux AppImage completely self-contained so it opens and works right out of the box across modern and rolling Linux desktops—including Ultramarine Linux, Fedora, Arch Linux, Debian, Ubuntu, openSUSE, and Linux Mint. Everything ReadAloud needs is now packaged right inside the app itself, so you never have to worry about what software versions are on your computer or install any extra helper tools first.

This update also smooths out audio startup on newer Linux sound systems so narration plays reliably through your speakers or headphones right away, and tidies up the screenshots on this page to make browsing the feature guide much easier on any screen.

### 🆕 What's New in Version 1.9 — Major New Release (3 December 2026)

Version **1.9** makes listening feel almost instant. Instead of making you wait for an entire article or chapter to finish preparing before speaking, ReadAloud now starts reading the very first sentence aloud in under a second while quietly preparing the rest of your text in the background—complete with smooth yellow word highlighting, pause and resume, and 15-second skip controls. It also keeps your chosen voice ready in the background and can use your computer's multi-core processor or dedicated graphics card to generate longer recordings much faster.

Alongside faster playback, Version **1.9** adds a built-in **Check for Updates** window that automatically recognizes whether you are on Windows, Linux, or macOS and guides you to the right download for your system. Automatic text cleanup has also been expanded to filter out stray dashes and angle-bracket symbols so copied notes, e-books, and web articles sound even smoother and more natural when read aloud.

### 🎙️ Voice Quality Levels & Multi-Speaker Models

#### Quality
The 40 curated English voices use 3 quality levels:
- **`low`** — 16 kHz audio, 15–20M params (fast generation)
- **`medium`** — 22.05 kHz audio, 15–20M params (balanced speed & clarity)
- **`high`** — 22.05 kHz audio, 28–32M params (richest fidelity)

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
| **Toggle Loop Playback** | `Ctrl + L` |
| **Toggle Dyslexia Font** | `Ctrl + Shift + D` |
| **Toggle Focus Mode** | `Ctrl + Shift + F` |
| **Import Web Article URL** | `Ctrl + Shift + U` |
| **Unwrap Text (Smooth Line Breaks)** | `Ctrl + Shift + W` / `Ctrl + J` |
| **Increase Speed (Next Preset)** | `Ctrl + Up` |
| **Decrease Speed (Previous Preset)** | `Ctrl + Down` |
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
| **Hard Disk Space** | 4 GB of available storage space for application executable, GTK4 runtime, and 40 offline neural voice models (pre-bundled, or downloaded on first launch for `.deb`) |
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
> Because ReadAloud pre-bundles 40 offline neural voice models and full runtime engines (~2.8 GB total), large packages are split into **50/50 balanced volumes** (`.001`, `.002`, ~1.4 GB each) to stay comfortably under GitHub's 2.0 GiB release asset ceiling. Download all numbered parts into the same folder before opening or extracting.

### 🪟 Microsoft Windows (10 / 11 / Server)

- 💽 **Windows Setup Installer (x64)**: Download all 3 setup files into the same folder, then double-click the `.exe` to run the setup wizard:
  - [`ReadAloud-1.9.7-Windows-Setup-x64.exe`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Setup-x64.exe) (Setup Launcher, 2.5 MB)
  - [`ReadAloud-1.9.7-Windows-Setup-x64-1.bin`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Setup-x64-1.bin) (Part 1 Data Slice, ~1.4 GB)
  - [`ReadAloud-1.9.7-Windows-Setup-x64-2.bin`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Setup-x64-2.bin) (Part 2 Data Slice, ~1.4 GB)
  - Full Inno Setup installer with desktop and Start Menu integration.
  - **Smart Component Detection & Auto-Download**: If either `ReadAloud-1.9.7-Windows-Setup-x64-1.bin` or `ReadAloud-1.9.7-Windows-Setup-x64-2.bin` is missing, Setup automatically detects the missing file(s) before file extraction begins, prompts for confirmation, and automatically downloads them directly from GitHub into your setup folder.
  - Pre-bundles all 40 neural voices, DirectX 12 DirectML GPU-capable ONNX Runtime, GTK4/Libadwaita runtimes, and MSVC 2022 libraries.
  - Supports silent enterprise installation: `ReadAloud-1.9.7-Windows-Setup-x64.exe /VERYSILENT /SUPPRESSMSGBOXES`
- 💼 **Windows Portable Edition (x64)**: Download [`ReadAloud-1.9.7-Windows-Portable-x64.7z.001`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Portable-x64.7z.001) and [`ReadAloud-1.9.7-Windows-Portable-x64.7z.002`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-Windows-Portable-x64.7z.002) into the same folder, then extract with 7-Zip or WinRAR.
- ⚡ **Windows Portable Edition (ARM64)**: Download [`ReadAloud-1.9.7-windows-arm64-portable.zip.001`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-windows-arm64-portable.zip.001) and [`ReadAloud-1.9.7-windows-arm64-portable.zip.002`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-windows-arm64-portable.zip.002) into the same folder, then extract with 7-Zip, WinRAR, or Windows Explorer.
  - Native ARM64 build for Microsoft Surface Pro, Snapdragon X Elite, and Windows on ARM devices.

---

### 🐧 Linux (GNOME, KDE Plasma, XFCE & All Environments)

ReadAloud is fully supported across all Linux distributions and desktop environments.

#### Native Debian / Ubuntu Package (`.deb`)
The official `.deb` package is a **lightweight installer** (~150–250 MB) that downloads balanced offline voice packs (`ReadAloud-1.9.7-voices-en_GB.tar.gz`, `en_US-part1.tar.gz`, `en_US-part2.tar.gz`) automatically on first launch—or anytime via **Menu → Download Offline Voices…**—so it never hits GitHub's 2.0 GiB package limit. Download it from the **[Releases Page](https://github.com/Zackarious/ReadAloud/releases/latest)**:
```bash
# Install via APT (automatically resolves system dependencies)
sudo apt update
sudo apt install ./readaloud_1.9.7_amd64.deb

# Launch ReadAloud (prompts to download offline voice packs on first run)
readaloud
```

#### Standalone Linux AppImage (`.AppImage`)
Download the standalone AppImage launcher directly:
- [`ReadAloud-1.9.7-linux-x86_64.AppImage`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-linux-x86_64.AppImage) (Standalone Launcher, ~1 MB)

Launch directly:
```bash
# Make executable and launch
chmod +x ReadAloud-1.9.7-linux-x86_64.AppImage
./ReadAloud-1.9.7-linux-x86_64.AppImage
```

- **Self-Contained Cross-Distro Python 3.12 Runtime**: The assembled AppImage bundles its own isolated CPython 3.12 interpreter, standard library, PyGObject/Cairo bindings, `lib64` GObject Introspection typelib discovery, and fallback SONAME libraries (`libssl.so.3`, `libbz2.so.1.0`, `libcrypt.so.1`), running out-of-the-box on Ubuntu, Debian, Fedora, Ultramarine Linux (Python 3.15), Arch Linux, openSUSE, and Linux Mint with zero dependency on host Python versions or `pip`.
- **Native Libadwaita Setup & Auto-Download**: If either data slice (`ReadAloud-1.9.7-linux-x86_64.AppImage.001` or `ReadAloud-1.9.7-linux-x86_64.AppImage.002`) is missing, ReadAloud automatically detects missing components on launch and displays a unified native Libadwaita setup window featuring real-time download speed (MB/s), time-remaining estimates (ETA), interactive Pause / Resume controls with HTTP Range resumption, and automatic assembly into a high-performance offline runtime.
- **Manual Download (Alternative)**: Download both data slices into the same folder alongside the AppImage before running:
  - [`ReadAloud-1.9.7-linux-x86_64.AppImage.001`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-linux-x86_64.AppImage.001) (Part 1 Data Slice, ~1.4 GB)
  - [`ReadAloud-1.9.7-linux-x86_64.AppImage.002`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-linux-x86_64.AppImage.002) (Part 2 Data Slice, ~1.4 GB)

---

### 🍏 Apple macOS (Apple Silicon & Intel)

#### Standalone macOS Universal Application (`.zip`)
Download the multi-volume macOS Universal split files from the **[Releases Page](https://github.com/Zackarious/ReadAloud/releases/latest)**:
- [`ReadAloud-1.9.7-macos-universal.zip.001`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-macos-universal.zip.001)
- [`ReadAloud-1.9.7-macos-universal.zip.002`](https://github.com/Zackarious/ReadAloud/releases/download/v1.9.7/ReadAloud-1.9.7-macos-universal.zip.002)

Extract and run:
```bash
# Extract multi-volume zip using 7-Zip, The Unarchiver, or Terminal:
7z x ReadAloud-1.9.7-macos-universal.zip.001
# Or in Terminal:
cat ReadAloud-1.9.7-macos-universal.zip.* > ReadAloud.zip && unzip ReadAloud.zip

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
git clone https://github.com/Zackarious/ReadAloud.git
cd ReadAloud

# Build and install locally using org.flatpak.Builder (uses local source via im.zackarious.ReadAloud.json)
flatpak run org.flatpak.Builder \
  --user --install --force-clean \
  --install-deps-from=flathub \
  ~/flatpak-build/readaloud \
  im.zackarious.ReadAloud.json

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
- **Piper TTS**: `piper-tts`, `onnxruntime`, `sounddevice`, `numpy`
- **Document & Web Helpers**: `pypdf`, `beautifulsoup4`, `requests`, `pathvalidate`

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
Automated testing in ReadAloud serves as the bedrock of application stability, security, and performance across diverse desktop operating systems. Because ReadAloud unites real-time on-device neural text-to-speech synthesis with a reactive GTK 4 and Libadwaita user interface, comprehensive test coverage is essential to guarantee that every subsystem performs predictably under intensive workloads. The test suite thoroughly validates the entire audio synthesis pipeline, from local ONNX model discovery, LRU voice session caching, progressive sentence streaming, adaptive multi-core CPU inference, and GPU hardware acceleration fallback to calibrated playback speeds, pitch preservation, and multi-format audio encoding in MP3, WAV, OGG, FLAC, and time-synced `.srt` subtitles. It rigorously exercises document and web parsing across plain text, Markdown, Microsoft Word (`.docx`), PDF, EPUB, and web article URLs, ensuring that chapter extraction, expanded tag and symbol cleansing (`()`, `[]`, `|`, `#`, `*`, `-`, `>`, `<`), and intelligent sentence segmentation function flawlessly without dropping text or creating unnatural pauses. It also verifies Reading Comfort styling (OpenDyslexic font, spacing, paper tints, Focus Mode), Navigation & Session Continuity (timeline scrubbing, word-jump, volume, loop, bookmarks), balanced voice-pack building and safe downloads with HTTP `416`/corruption recovery, and automated repository-integrity checks guarding Meson manifests, GResource assets, PyInstaller `hiddenimports`, and cross-file version parity. Furthermore, the tests verify thread-safe coordination between background workers and the main GTK loop alongside OS-aware GitHub release checking, Wikimedia REST API autocomplete, Top 25 Report scraping, and offline fallbacks.

### Test Execution & Results Summary

Automated testing was conducted on **23 December 2026** alongside the release of version **v1.9.7**. A total of **467 tests** were executed across the entire test suite covering 37 test modules. **467 tests passed and 0 tests failed** (0 errors), achieving a **100% pass rate**.

| Metric | Result |
| :--- | :--- |
| **Date Conducted** | 23 December 2026 |
| **Target Version** | ReadAloud v1.9.7 |
| **Total Tests Conducted** | **467** |
| **Tests Passed** | **467 (100%)** |
| **Tests Failed** | **0 (0%)** |
| **Errors** | **0** |
| **Execution Duration** | ~13.2 seconds |
| **Test Runner** | Python `unittest` (`python3 -m unittest discover -s tests`) |

### Test Suite Module Breakdown

| Test Module | Focus Area / Subsystem | Tests Conducted | Passed | Failed |
| :--- | :--- | :---: | :---: | :---: |
| `tests/test_about_window.py` | About dialog metadata, version parity, Change Logs, Donate dialog, and GPLv3 attribution | 8 | 8 | 0 |
| `tests/test_acceleration.py` | GPU execution provider detection, CPU topology tuning, and warmup fallback | 7 | 7 | 0 |
| `tests/test_appimage_launcher.py` | Standalone AppImage launcher slice detection, Range resumption, multi-slice assembly, and retry caps | 18 | 18 | 0 |
| `tests/test_audio_playback_fallback.py` | Audio pipeline fallbacks across GStreamer and SoundDevice drivers | 8 | 8 | 0 |
| `tests/test_auto_remove_tags_and_font_popup.py` | Tag/symbol stripping (`()`, `[]`, `\|`, `#`, `*`, `-`, `>`, `<`), live suppression, and zoom capsule | 19 | 19 | 0 |
| `tests/test_bubble.py` | Word tracking bubble geometry, layout coordinates, and highlight tags | 37 | 37 | 0 |
| `tests/test_button_recolour.py` | Signature highlight yellow `#f6d32d` button styling and states | 5 | 5 | 0 |
| `tests/test_cached_playback.py` | Audio chunk caching, buffer memory reuse, and repeat playback | 7 | 7 | 0 |
| `tests/test_demos.py` | Preset voice demo scripts, speed/pitch configurations, and overwrite guards | 6 | 6 | 0 |
| `tests/test_document_importer.py` | Multi-format file ingestion, EPUB chapter extraction, and text decoding | 6 | 6 | 0 |
| `tests/test_drag_and_drop.py` | File dropzone signaling, multi-file queuing, and drag hover feedback | 20 | 20 | 0 |
| `tests/test_dropdown_full_text.py` | Dropdown text label overflow protection and ellipsis handling | 2 | 2 | 0 |
| `tests/test_editable_during_playback.py` | Document editor read-only locking and post-playback restoration | 1 | 1 | 0 |
| `tests/test_error_logger.py` | Structured crash logging, diagnostics formatting, and test session isolation | 11 | 11 | 0 |
| `tests/test_export_filename.py` | Audio export path sanitization and multi-format filename generation | 5 | 5 | 0 |
| `tests/test_fixed_pitch_and_dropdown_tick.py` | Pitch preservation across speed changes and active menu checkmarks (all 40 voices) | 4 | 4 | 0 |
| `tests/test_generation_cancellation.py` | Instant worker cancellation, background thread termination, and HUD reset | 6 | 6 | 0 |
| `tests/test_highlight_and_language_tick.py` | Dynamic word highlight tag lifecycle and language radio checkmarks | 8 | 8 | 0 |
| `tests/test_import_export_expansion.py` | Microsoft Word (`.docx`) import, `.srt` subtitle export, and web article URL extraction | 34 | 34 | 0 |
| `tests/test_navigation_session.py` | Word stats, duration clock, timeline scrub, word-jump, volume, loop, and bookmarks | 12 | 12 | 0 |
| `tests/test_paths.py` | Cross-platform model paths, XDG scoping, casing/ZIP/filename hardening, and GResource locations | 18 | 18 | 0 |
| `tests/test_pause_voice_switch.py` | Playback pause/resume cycles, voice hot-swapping, and position markers | 10 | 10 | 0 |
| `tests/test_playback_seek_buttons.py` | Backward and forward 15-second skip buttons and seek boundaries | 10 | 10 | 0 |
| `tests/test_reading_comfort.py` | Offline OpenDyslexic font, spacing presets, paper tints, and Focus Mode | 14 | 14 | 0 |
| `tests/test_repo_integrity.py` | Meson/GResource/PyInstaller drift guards, version parity, CI wildcards, and case-insensitive lookups | 12 | 12 | 0 |
| `tests/test_shortcuts.py` | Keyboard accelerators (`Space`, `Escape`, `Ctrl+O`, `Ctrl+S`, `Ctrl+T`) | 16 | 16 | 0 |
| `tests/test_software_updater.py` | GitHub release checking, multi-slice discovery, voice packs, path sanitization, and Markdown notes | 13 | 13 | 0 |
| `tests/test_speed_dropdown.py` | Speech speed menu items (`Slower` through `Super Fast`) across all 40 voices | 6 | 6 | 0 |
| `tests/test_streaming_playback.py` | `StreamingPCMBuffer` seeking/EOF, Sentence-0 streaming TTFA, and parallel sentence order | 5 | 5 | 0 |
| `tests/test_system_integrity.py` | Model discovery, metadata validation, and ONNX Runtime environment checks | 12 | 12 | 0 |
| `tests/test_tab_navigation_buttons.py` | Tab bar hover chevrons, auto-scroll positioning, and crossfade signals | 6 | 6 | 0 |
| `tests/test_tab_system.py` | Multi-tab document management, tab reordering, and close confirmation | 20 | 20 | 0 |
| `tests/test_text_tools.py` | Sentence segmentation, symbol cleansing, paragraph gaps, and hyphenation | 56 | 56 | 0 |
| `tests/test_voice_downloader.py` | Balanced voice pack builder, safe extraction, HTTP `416` recovery, and corrupt-archive cleanup | 8 | 8 | 0 |
| `tests/test_voice_session_cache.py` | Bounded LRU ONNX session caching, provider fallback, and per-reader config isolation | 2 | 2 | 0 |
| `tests/test_wikipedia_importer.py` | REST API autocomplete, Top 25 table scraping, and thumbnail caching | 25 | 25 | 0 |
| `tests/test_word_wrap.py` | TextView margin calculations, word wrapping, and window resize adaptability | 10 | 10 | 0 |
| **Total Test Suite** | **Comprehensive Full System & Regression Validation** | **467** | **467** | **0** |

---

## 📁 Repository Structure

```
ReadAloud/
├── build_linux/                        # AppImage launcher, Debian .deb & voice pack builders
│   └── build_voice_packs.py            # Balanced locale .tar.gz voice pack generator
├── build_macos/                        # macOS Universal .app & split-zip packager
├── build_windows/                      # PyInstaller spec, Inno Setup script & ARM64 packager
├── data/
│   ├── badges/                         # Download badges (Windows, AppImage, Flathub)
│   ├── icons/                          # Application icons (scalable SVG & symbolic)
│   ├── screenshots/                    # AppStream & GitHub showcase screenshots
│   ├── im.zackarious.ReadAloud.desktop # Desktop entry definition
│   ├── im.zackarious.ReadAloud.gschema.xml # GSettings schema
│   └── im.zackarious.ReadAloud.metainfo.xml.in # AppStream metadata & release notes
├── models/                             # 40 curated UK & US Piper ONNX voice models
├── po/                                 # Internationalization & gettext translations
├── scripts/
│   └── benchmark_synthesis.py          # Reproducible TTS latency & throughput benchmark
├── src/
│   ├── fonts/                          # Bundled OpenDyslexic font files
│   ├── icons/                          # Embedded GResource icons (UI, Wikipedia & crypto)
│   ├── main.py                         # Application entrypoint, About, Donate & Change Logs UI
│   ├── window.py                       # Main application window, tabs & tag cleansing
│   ├── reader.py                       # Streaming & parallel TTS engine, VoiceSessionCache & export
│   ├── paths.py                        # Cross-platform app-scoped data & model path helpers
│   ├── acceleration.py                 # GPU execution provider detection & CPU thread topology
│   ├── audio_backend.py                # GStreamer & PortAudio streaming/buffer playback backends
│   ├── software_updater.py             # OS-aware GitHub update checker, downloader & Markdown notes
│   ├── voice_downloader.py             # On-demand offline voice pack downloader dialog
│   ├── pipervoice.py                   # Piper TTS model wrapper & discovery
│   ├── vocxpo.py                       # Voice export helper utilities
│   ├── document_importer.py            # TXT, MD, DOCX, PDF & EPUB chapter importer
│   ├── subtitle_exporter.py            # Time-synced SubRip (.srt) subtitle exporter
│   ├── web_article_importer.py         # General web article URL Reader-View extractor
│   ├── reading_comfort.py              # Offline OpenDyslexic font, spacing, tints & Focus Mode
│   ├── navigation_session.py           # Word stats, timeline clock, volume/loop & bookmarks
│   ├── wikipedia_importer.py           # Wikipedia autocomplete search & Top 25 Trending importer
│   ├── bubble.py                       # Floating always-on-top listener bubble
│   ├── error_logger.py                 # Crash session tracking & structured error diagnostics
│   ├── demos.py                        # Preset voice demos & configuration
│   └── window.ui                       # GTK 4 UI blueprint/template
├── tests/                              # 37 automated regression test modules (467 tests)
├── im.zackarious.ReadAloud.json        # Local Flatpak Builder manifest
├── im.zackarious.ReadAloud.yaml        # Tagged Flatpak manifest definition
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
