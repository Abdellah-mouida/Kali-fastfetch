# Changelog

All notable changes to **Kali Fastfetch** are documented in this file.

## [3.2.4] - 2027-01-01

### Changed
- **Customized `README.md`**: Redesigned the repository front page with a centered ASCII banner, release/platform/engine/license badges, quick navigation links, feature & control tables, architecture overview, and collapsible CLI reference.
- **Version Synchronization (`3.2.4`)**: Automatically incremented patch version to `3.2.4` across `bin/fastfetch`, `scripts/tui.py`, `scripts/dashboard.py`, `scripts/animation.sh`, `install.sh`, `config/kalifastfetch.conf`, `README.md`, documentation, and tests.

## [3.2.3] - 2027-01-01

### Fixed
- **Clock Digit `1` Alignment (`scripts/tui.py`)**: Removed `plain_row.rstrip()` from `render_large_clock()` so every digit and colon maintains an exact fixed cell width (`3` cols per digit, `27` cols total). Previously, trailing spaces on rows `0` and `1` of digit `1` (`▄█ `, ` █ `) were stripped whenever `1` appeared in the seconds ones column (`01`, `11`, `21`, ..., `51`), shifting the top/stem off-center relative to its base (`▀▀▀`).

### Added
- **True Full-Screen Layout Mode & `F` Toggle (`scripts/tui.py`, `scripts/dashboard.py`)**:
  - Added keyboard shortcut **`F`** to toggle live between the Centered dashboard and an immersive Full-Screen layout without restarting.
  - Full-Screen mode distributes the animated neon Kali logo, **SYSTEM**, **NETWORK**, and **HARDWARE** across the entire usable terminal width and height with multi-column section placement on wide terminals and larger `10×5` circular Braille utilization gauges (`large=True`), while keeping the `HH:MM:SS` clock anchored at bottom center and dynamically adapting on every `SIGWINCH` resize.
  - Displays the active layout state (`Centered` or `Full-Screen`) subtly in the `H` Help overlay.

### Changed
- **Version Synchronization (`3.2.3`)**: Automatically incremented patch version to `3.2.3` across `bin/fastfetch`, `scripts/tui.py`, `scripts/dashboard.py`, `scripts/animation.sh`, `install.sh`, `config/kalifastfetch.conf`, documentation, and tests.

## [3.2.2] - 2026-12-30

### Changed
- **Continuous Neon Logo Color Animation**: Replaced static/subtle pulse logo styling with a smoothly interpolated flowing neon gradient (`Deep Violet #3B1578` → `Dark Purple #5B21B6` → `Dark Indigo #312E81` → `Midnight Blue #1D409E` → `Electric Blue #367BF5` → `Cyan #00D7FF`) that continuously moves across the Kali dragon in the default dashboard without distorting its shape.
- **Consolidated 3-Section Layout**: Unified all system telemetry into **SYSTEM** (OS, Kernel, Desktop/WM, Shell, Uptime), **HARDWARE** (CPU, GPU, RAM, Swap, Storage, Thermal/Power + circular gauges), and **NETWORK** (Interface, Status, Download, Upload, IP).
- **Zero Divider Lines Around Logo**: Removed horizontal rules, dividers, and border clutter around the Kali dragon and info sections, using negative space and centered positioning instead.
- **Reusable Circular Consumption Gauges**: Replaced all rectangular/diamond progress bars with a reusable proportional Braille circular gauge (`render_circular_gauge`, highlighting RAM alongside CPU, GPU when exposed, Swap, Storage, and Power).
- **Bottom-Center Large Digital Clock**: Moved the live clock (`HH:MM:SS`) to a dedicated bottom-center position rendered in clean half-block digits without date clutter.
- **Bold Typography & Display-Width Alignment**: Styled section titles and specification labels in bold while preserving exact display-width-aware separator alignment.
- **Version Synchronization (`3.2.2`)**: Synchronized `3.2.2` across `bin/fastfetch`, `scripts/tui.py`, `scripts/animation.sh`, `install.sh`, `config/*`, documentation, and tests.

### Removed
- Removed the separate Animated Cyber View (`-a`/`--animate` mode, `A` and `N` view switching), `Space` pause/resume controls, and `KALI LIVE` badge/references so one streamlined live dashboard remains.

## [3.0.0] - 2026-12-30

### Added
- **Single `fastfetch` Command & Private `libexec` Telemetry Isolation**:
  - Replaced `kalifastfetch` completely with `bin/fastfetch` (`~/.local/bin/fastfetch`) as the sole user-facing entrypoint.
  - Isolated the original compiled Fastfetch binary privately under `~/.local/share/kalifastfetch/libexec/fastfetch` (never exposed in `PATH`) for genuine system telemetry and transparent pass-through of native Fastfetch flags (`-s <modules> --format json`, `--config`, `--list-*`, etc.).
- **Full-Screen Animated Cybersecurity Workstation TUI (`scripts/tui.py`)**:
  - Launches full-screen in the alternate screen buffer by default on interactive TTYs using line-diffed 24-bit ANSI rendering and `SIGWINCH` live resize handling.
  - **Pre-Launch Notice**: Displays `KALI FASTFETCH` / `Press Q at any time to quit and return to your terminal.` before entering the alternate screen; pressing `Q` aborts immediately back to the shell.
- **Non-Blocking Linux Telemetry Store (`scripts/telemetry.py`)**:
  - Direct `/proc/stat`, `/proc/meminfo`, `/proc/net/dev`, `/proc/diskstats`, `/proc/loadavg`, `/sys/class/power_supply`, DRM, and `/sys/class/thermal` sampling with background Fastfetch JSON refresh caching.

### Changed
- Updated all version metadata, installer/uninstaller, configs, documentation, and automated tests to **Kali Fastfetch V3 (`3.0.0`)**.
- Migrated V2 `config.conf` `KFF_ANIMATE=false` defaults to `KFF_ANIMATE=true` during upgrade while preserving user customizations on V3 reinstalls.

### Removed
- Removed `bin/kalifastfetch` and legacy `kalifastfetch` binary references from `PATH`.

## [2.0.0] - 2026-12-12

### Added
- **KaliFastfetch Identity & Wordmark**: Rebranded project to KaliFastfetch with spaced `K A L I` block-character wordmark (`assets/kali-wordmark.txt`).
- **Braille Kali Dragon Artwork**: Added the full 88x33 UTF-8 Braille Kali dragon (`assets/kali-dragon.txt`) and a mathematically resampled 53x20 compact Braille variant (`assets/kali-dragon-compact.txt`).
- **Multi-Stage Startup Animation (`scripts/animation.sh`)**:
  - Sweeping truecolor wordmark reveal.
  - Dynamic `[BOOT]` / `[OK]` system verification checks with animated progress bar.
  - Progressive dragon matrix reveal.
  - Luminous vertical scan beam sweep with violet decay trail and clean transition into Fastfetch.
  - Full `Ctrl+C` (`SIGINT`/`SIGTERM`), alternate-screen, and `stty` cursor restoration.
- **CLI & Configuration (`bin/kalifastfetch`, `config/kalifastfetch.conf`)**:
  - Added `--static`, `--logo`, `--info`, `--compact`, `--theme`, `--speed`, `--logo-color`, `--layout`, `--no-color`, `--check`, `--version`, and `--help`.
- **Theme Presets (`config/themes/`)**: Added `kali-cyber.jsonc`, `kali-amoled.jsonc`, and `kali-compact.jsonc` with aligned columns, Nerd Font section headers, and privacy-safe network defaults.
- **Ultimate Hacker Mode Dashboard (`scripts/dashboard.py`, `scripts/icons.sh`)**:
  - Adaptive Nerd Font icon mapping with automatic `fc-list` detection and Unicode/ASCII fallbacks (`--icons auto|nerd|unicode|ascii`).
  - Privacy-first network status (local IP redacted by default; opt-in via `--show-ip`).
- **Responsive Renderer (`scripts/renderer.sh`)**: Terminal capability detection, 24-bit truecolor / 256-color / 16-color fallback, `NO_COLOR` and `TERM=dumb` compliance, and automatic `full` / `compact` / `top` / `minimal` layout selection.
- **POSIX Installer, Uninstaller & Test Suite**:
  - Manifest-tracked backup and automatic restoration in `install.sh` and `uninstall.sh`.
  - Automated tests in `tests/test-config.sh`, `tests/test-installer.sh`, and `tests/test-rendering.sh`.

### Removed
- Removed legacy v1 files (`bin/kali-fastfetch-spin`, root `config.jsonc`, `assets/kali-fastfetch.txt`).
