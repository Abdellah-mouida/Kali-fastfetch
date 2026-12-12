# Changelog

All notable changes to **KaliFastfetch** are documented in this file.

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
- **Theme Presets (`config/themes/`)**: Added `kali-cyber.jsonc`, `kali-amoled.jsonc`, and `kali-compact.jsonc` with aligned columns, section headers, visual usage bars, and dynamic network/battery/hardware telemetry.
- **Responsive Renderer (`scripts/renderer.sh`)**: Terminal capability detection, 24-bit truecolor / 256-color / 16-color fallback, `NO_COLOR` and `TERM=dumb` compliance, and automatic `full` / `compact` / `top` / `minimal` layout selection.
- **POSIX Installer, Uninstaller & Test Suite**:
  - Manifest-tracked backup and automatic restoration in `install.sh` and `uninstall.sh`.
  - Automated tests in `tests/test-config.sh`, `tests/test-installer.sh`, and `tests/test-rendering.sh`.

### Removed
- Removed legacy v1 files (`bin/kali-fastfetch-spin`, root `config.jsonc`, `assets/kali-fastfetch.txt`).
