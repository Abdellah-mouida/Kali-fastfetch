<div align="center">

```text
██╗  ██╗    █████╗    ██╗        ██╗
██║ ██╔╝   ██╔══██╗   ██║        ██║
█████╔╝    ███████║   ██║        ██║
██╔═██╗    ██╔══██║   ██║        ██║
██║  ██╗   ██║  ██║   ███████╗   ██║
╚═╝  ╚═╝   ╚═╝  ╚═╝   ╚══════╝   ╚═╝
     F A S T F E T C H   V 3 . 2 . 4
```

# Kali Fastfetch V3.2.4

**A minimalist, centered & true full-screen real-time Kali Linux workstation dashboard — launched directly via `fastfetch`.**

[![Version](https://img.shields.io/badge/version-3.2.4-367BF5?style=for-the-badge)](CHANGELOG.md)
[![Platform](https://img.shields.io/badge/OS-Kali%20Linux-5B21B6?style=for-the-badge&logo=kalilinux&logoColor=white)](https://www.kali.org/)
[![Engine](https://img.shields.io/badge/engine-Python3%20%2B%20POSIX%20sh-00D7FF?style=for-the-badge)](scripts/tui.py)
[![License](https://img.shields.io/badge/license-MIT-312E81?style=for-the-badge)](LICENSE)

[Features](#features) · [Quick Start](#installation) · [Display Modes](#display-modes--usage) · [Controls](#interactive-controls) · [Configuration](#configuration--themes) · [Architecture](#architecture) · [Changelog](CHANGELOG.md)

</div>

---

## Overview

**Kali Fastfetch** turns the everyday `fastfetch` command into a calm, high-craft Kali Linux live telemetry workstation without replacing or breaking native Fastfetch usage.

- Running **`fastfetch`** interactively verifies `/etc/os-release`, shows a brief `Q`-abortable pre-launch notice, and enters a flicker-free alternate-screen dashboard with a **continuously flowing neon Kali dragon**, **3 consolidated sections**, **circular Braille resource gauges**, and a **bottom-center `HH:MM:SS` clock**.
- Press **`F`** at any time to switch instantly between the **Centered** composition and **True Full-Screen** mode (which distributes the logo, System, Network, Hardware, and larger `10×5` circular gauges across the full terminal viewport).
- Running **`fastfetch -s OS --format json`** or any native query passes transparently through to the privately isolated compiled Fastfetch binary under `~/.local/share/kalifastfetch/libexec/fastfetch`.

---

## Features

| Area | What You Get |
|---|---|
| **Neon Animated Kali Logo** | Smooth cyclic 24-bit color interpolation (**Deep Violet `#3B1578` → Dark Purple `#5B21B6` → Dark Indigo `#312E81` → Midnight Blue `#1D409E` → Electric Blue `#367BF5` → Cyan `#00D7FF`**) with a traveling highlight wave across the exact Braille dragon silhouette. |
| **Centered & True Full-Screen (`F`)** | Instant live toggle between a balanced centered dashboard and a genuine full-viewport multi-column layout that adapts dynamically to every `SIGWINCH` terminal resize. |
| **3 Consolidated Sections** | **SYSTEM** (OS, Kernel, Desktop/WM, Shell, Uptime) · **HARDWARE** (CPU, GPU, RAM, Swap, Storage, Thermal/Power) · **NETWORK** (Interface, Status, Download, Upload, redacted IP). |
| **Circular Braille Gauges** | Proportional clockwise Braille circular indicators (`6×3` compact rings and `10×5` full-screen rings) highlighting RAM alongside CPU, GPU (when exposed), Swap, Storage, and Power — zero rectangular bars. |
| **Bottom-Center Digital Clock** | Fixed-width `3×5` half-block `HH:MM:SS` live clock anchored at bottom center (date-free), updated every second with zero jitter across digit transitions. |
| **Zero Divider Clutter** | Negative-space separation around the dragon logo, bold section titles, bold specification labels, display-width-aware padding, and one unified separator column. |
| **Privacy & Safe Isolation** | Local IP hidden by default (`--show-ip` opt-in); original compiled binary isolated in `libexec/fastfetch` so wrapper recursion is impossible; non-TTY pipes and `TERM=dumb` / `NO_COLOR=1` fall back cleanly to static output. |

---

## Display Modes & Usage

| Mode | Command | Behavior |
|---|---|---|
| **Live Dashboard (Default)** | `fastfetch` | Verifies Kali Linux, shows brief `Q`-abortable notice, and launches the live dashboard (press `F` for Full-Screen). |
| **Static Dashboard** | `fastfetch --static` (`-s`) | One-shot gradient Kali dragon + static 3-section dashboard (automatic in pipes, `TERM=dumb`, or `NO_COLOR=1`). |
| **Logo Only** | `fastfetch --logo` (`-l`) | Renders the gradient Kali dragon and `K A L I` wordmark. |
| **Dashboard Only** | `fastfetch --info` (`-i`) | Renders the static 3-section system dashboard without the dragon logo. |
| **Non-Kali Override** | `fastfetch --no-kali` | Bypasses `/etc/os-release` Kali verification on Debian, Ubuntu, Arch, Fedora, etc. |
| **Raw Fastfetch** | `fastfetch --raw-fastfetch` | Renders using private `libexec/fastfetch --config` directly. |
| **Native Pass-Through** | `fastfetch -s OS --format json` | Forwards native Fastfetch queries directly to `libexec/fastfetch`. |

### Interactive Controls

| Key | Action |
|---|---|
| `F` | Toggle instantly between **Centered** and **Full-Screen** layout |
| `Q` / `Ctrl+C` | Quit immediately and restore the original terminal |
| `R` | Refresh Fastfetch & `/proc` telemetry immediately |
| `H` | Toggle the Help overlay (displays active layout, theme, and icon state) |
| `Esc` | Close the Help overlay |
| `↑` / `↓` / `j` / `k` / `PgUp` / `PgDn` | Scroll vertically on small terminals |

---

## Installation

### Prerequisites

- **OS**: Kali Linux (primary) or Debian, Ubuntu, Arch, Fedora, openSUSE, Alpine (`--no-kali` when non-Kali).
- **Required**: [`fastfetch`](https://github.com/fastfetch-cli/fastfetch) (`2.x+` recommended) and `python3` (for the live TUI; static fallback works without `python3`).
- **Recommended**: A **Nerd Font** (gracefully falls back to Unicode or ASCII).

```zsh
sudo apt update && sudo apt install -y fastfetch python3
git clone https://github.com/Abdellah-mouida/Kali-fastfetch.git
cd Kali-fastfetch
chmod +x install.sh
./install.sh --add-path
```

Reload your shell (or `export PATH="$HOME/.local/bin:$PATH"`) and launch:

```zsh
fastfetch
```

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for XDG install paths, `libexec` binary isolation, and automatic backup handling.

### Uninstallation

```zsh
./uninstall.sh
```

Cleanly removes `~/.local/bin/fastfetch`, `~/.local/share/kalifastfetch` (including `libexec/fastfetch`), and any legacy `kalifastfetch` command while preserving `~/.config/fastfetch/backups/` and restoring your original `~/.config/fastfetch/config.jsonc`.

---

## Configuration & Themes

User preferences live in `~/.config/kalifastfetch/config.conf` (CLI flags always take precedence):

| Theme / Option | Values | Notes |
|---|---|---|
| **Themes (`-t`, `--theme`)** | `cyber` (default), `amoled`, `compact`, `<path>` | Defined in `config/themes/kali-*.jsonc` |
| **Logo Color (`--logo-color`)** | `gradient` (default), `cyan`, `blue`, `violet`, `mono` | Applied across dragon art |
| **Speed (`--speed`)** | `fast`, `normal` (default), `slow` | Controls neon gradient flow rate |
| **Layout (`--layout`)** | `auto` (default), `full`, `compact`, `top`, `minimal` | Automatically adapts to viewport size |
| **Icons (`--icons`)** | `auto` (default), `nerd`, `unicode`, `ascii` | Auto-detects Nerd Font / UTF-8 / ASCII |

<details>
<summary><strong>Full CLI Reference (fastfetch --help)</strong></summary>

```text
fastfetch [OPTIONS]

Display Modes:
  (default)                Launch live V3.2.4 dashboard (press F for Full-Screen)
  -s, --static             Show one-shot static dashboard without entering TUI
  -l, --logo               Render only the Kali dragon and wordmark
  -i, --info               Render only the static system intelligence dashboard
  -c, --compact            Use compact layout and compact Braille dragon

Appearance & Dashboard:
  -t, --theme <name>       Theme preset: cyber | amoled | compact | <path>
      --speed <preset>     Logo animation speed: fast | normal | slow
      --logo-color <mode>  Dragon colors: gradient | cyan | blue | violet | mono
      --layout <mode>      Layout mode: auto | full | compact | top | minimal
      --icons <mode>       Icon set: auto | nerd | unicode | ascii
      --show-ip            Include active local IP address (hidden by default)
      --no-kali            Bypass Kali Linux /etc/os-release verification
      --raw-fastfetch      Bypass dashboard renderer and use raw Fastfetch output
      --no-color           Disable ANSI color output

Diagnostics & Info:
      --check              Inspect terminal, icons, assets, and dependencies
  -v, --version            Show version information (Kali Fastfetch V3.2.4)
  -h, --help               Show this help message
```

</details>

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md) and [docs/ANIMATIONS.md](docs/ANIMATIONS.md) for detailed customization options.

---

## Architecture

```text
Kali-fastfetch/
├── bin/fastfetch               # Single user-facing CLI entrypoint & Kali OS gate
├── scripts/
│   ├── tui.py                  # Full-screen & centered alt-screen TUI, clock, neon dragon
│   ├── dashboard.py            # 3-section formatter, circular Braille gauges, Stylist
│   ├── telemetry.py            # Non-blocking /proc & /sys probes + Fastfetch JSON store
│   ├── startup.sh              # Mode dispatch & static/TUI runtime bootstrap
│   ├── system-info.sh          # Private libexec/fastfetch resolver & raw execution
│   ├── icons.sh                # Nerd / Unicode / ASCII glyph capability detection
│   └── renderer.sh             # POSIX fallback renderer
├── assets/                     # Kali Braille dragon (full & compact) + wordmark
├── config/                     # Fastfetch JSONC templates, themes, user config
└── tests/                      # Config, installer, rendering/PTY, and Python TUI suites
```

---

## Versioning & Testing

This project follows semantic versioning (`MAJOR.MINOR.PATCH`). Every code, configuration, or documentation update automatically increments the version across all project metadata, docs, changelog, and tests (current release: **`3.2.4`**).

```zsh
make lint   # POSIX sh -n syntax checks + Python3 AST checks
make test   # Runs config, installer, rendering/PTY, and unittest suites
```

---

## License

Licensed under the [MIT License](LICENSE).
