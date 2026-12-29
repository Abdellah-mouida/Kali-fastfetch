# Changelog

All notable changes to **Kali Fastfetch** are documented in this file.

## [3.0.0] - 2026-12-30

### Added
- **Single `fastfetch` Command & Private `libexec` Telemetry Isolation**:
  - Replaced `kalifastfetch` completely with `bin/fastfetch` (`~/.local/bin/fastfetch`) as the sole user-facing entrypoint.
  - Isolated the original compiled Fastfetch binary privately under `~/.local/share/kalifastfetch/libexec/fastfetch` (never exposed in `PATH`) for genuine system telemetry and transparent pass-through of native Fastfetch flags (`-s <modules> --format json`, `--config`, `--list-*`, etc.).
- **Full-Screen Animated Cybersecurity Workstation TUI (`scripts/tui.py`)**:
  - Launches full-screen in the alternate screen buffer by default on interactive TTYs using line-diffed 24-bit ANSI rendering and `SIGWINCH` live resize handling.
  - **Pre-Launch V3 Notice**: Displays `KALI FASTFETCH V3` / `Press Q at any time to quit and return to your terminal.` before entering the alternate screen; pressing `Q` aborts immediately back to the shell.
  - **3-Pane Workstation Composition**: Left **Kali Identity** (animated Deep Violet → Dark Purple → Dark Indigo → Midnight Blue → Electric Blue → Cyan Braille dragon), Center **Cyber Operations** (animated network topology packet pulses, live `/proc` sparklines, hex/matrix streams, diagnostic feed), Right **Live System Intelligence** (fixed separator column, radial + diamond resource gauges).
  - **Interactive Context-Sensitive Controls**: `Q`/`Ctrl+C` Quit, `N` Normal View (scrollable static V3 layout inside session), `A` Animated View, `Space` Pause/Resume, `R` Refresh telemetry, `H`/`Esc` toggle Help overlay.
  - **Ultra-Subtle Bottom Status Hints**: Discreet dim dark-violet footer (`q quit · n normal · space pause · h help`) that never competes with the dashboard.
- **Non-Blocking Linux Telemetry Store (`scripts/telemetry.py`)**:
  - Direct `/proc/stat`, `/proc/meminfo`, `/proc/net/dev`, `/proc/diskstats`, `/proc/loadavg`, `/sys/class/power_supply` sampling with background Fastfetch JSON refresh caching.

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
  - Added `--animate`, `--static`, `--logo`, `--info`, `--compact`, `--theme`, `--speed`, `--logo-color`, `--layout`, `--no-boot`, `--no-scan`, `--no-color`, `--check`, `--version`, and `--help`.
- **Theme Presets (`config/themes/`)**: Added `kali-cyber.jsonc`, `kali-amoled.jsonc`, and `kali-compact.jsonc` with aligned columns, Nerd Font section headers, visual usage bars, and privacy-safe network defaults.
- **Ultimate Hacker Mode Dashboard (`scripts/dashboard.py`, `scripts/icons.sh`)**:
  - Six numbered, framed cybersecurity sections fed by real Fastfetch JSON telemetry.
  - Adaptive Nerd Font icon mapping with automatic `fc-list` detection and Unicode/ASCII fallbacks (`--icons auto|nerd|unicode|ascii`).
  - Privacy-first network status (local IP redacted by default; opt-in via `--show-ip`).
- **Responsive Renderer (`scripts/renderer.sh`)**: Terminal capability detection, 24-bit truecolor / 256-color / 16-color fallback, `NO_COLOR` and `TERM=dumb` compliance, and automatic `full` / `compact` / `top` / `minimal` layout selection.
- **POSIX Installer, Uninstaller & Test Suite**:
  - Manifest-tracked backup and automatic restoration in `install.sh` and `uninstall.sh`.
  - Automated tests in `tests/test-config.sh`, `tests/test-installer.sh`, and `tests/test-rendering.sh`.

### Removed
- Removed legacy v1 files (`bin/kali-fastfetch-spin`, root `config.jsonc`, `assets/kali-fastfetch.txt`).
