```text
██╗  ██╗    █████╗    ██╗        ██╗
██║ ██╔╝   ██╔══██╗   ██║        ██║
█████╔╝    ███████║   ██║        ██║
██╔═██╗    ██╔══██║   ██║        ██║
██║  ██╗   ██║  ██║   ███████╗   ██║
╚═╝  ╚═╝   ╚═╝  ╚═╝   ╚══════╝   ╚═╝
          F A S T F E T C H
```

# KaliFastfetch

A polished, animated **Kali Linux Fastfetch** customization suite featuring the high-resolution Braille Kali dragon artwork, a 24-bit truecolor cyber/AMOLED palette, a multi-stage startup animation engine, responsive terminal layout adaptation, and clean POSIX installation tooling.

---

## Features

- **Exact High-Detail Braille Kali Dragon**: Preserves the full 88×33 UTF-8 Braille dragon (`assets/kali-dragon.txt`) with an auto-selected 53×20 Braille compact variant (`assets/kali-dragon-compact.txt`) for smaller terminal windows.
- **Multi-Stage Startup Animation**:
  - Sweeping truecolor `K A L I` wordmark reveal and typed subtitle.
  - Dynamic `[BOOT]` / `[OK]` system diagnostics with animated progress bar.
  - Progressive dragon matrix reveal followed by a luminous vertical scanline beam.
  - Seamless transition into Fastfetch with full `Ctrl+C` (`SIGINT`/`SIGTERM`) cleanup and cursor restoration.
- **Cyber & AMOLED Color System**: Cohesive `#00D7FF` cyan, `#367BF5` Kali blue, `#8FCBFF` ice blue, `#A78BFA` violet, and semantic health indicators (`#32D583` / `#FFB547` / `#FF5A70`), with automatic fallback for 256-color, 16-color, `NO_COLOR`, and `TERM=dumb`.
- **Responsive Layout Engine**: Automatically switches between `full` (≥148×34), `compact` (≥104×22), `top` (≥60 cols), and `minimal` (<60 cols) without clipping or distorting the dragon.
- **Dynamic System Telemetry**: User/host, OS, device model, kernel, uptime, packages, shell, display resolution & refresh rate, DE, WM, GTK theme, icon theme, font, terminal & terminal font, CPU, GPU, RAM/Swap/Disk/Battery visual bars, and active local IP.
- **Safe XDG Installer & Uninstaller**: Zero-root user installation, manifest-tracked backups, automatic restoration on uninstall, and Zsh/Bash compatibility.

---

## Animated vs Static Usage

KaliFastfetch keeps normal shell usage fast and practical while giving you full cinematic startup animations on demand:

| Mode | Command | Behavior |
|---|---|---|
| **Static (Default)** | `kalifastfetch` or `kalifastfetch --static` | Instant Fastfetch render with gradient Braille dragon and aligned telemetry. Recommended for `.zshrc` / `.bashrc` startup. |
| **Animated** | `kalifastfetch --animate` | Plays the wordmark sweep, `[BOOT]`/`[OK]` diagnostics, dragon matrix reveal, and cyber scan beam before transitioning cleanly into Fastfetch. |
| **Logo Only** | `kalifastfetch --logo` | Renders the gradient Kali dragon and spaced `K A L I` wordmark. |
| **Info Only** | `kalifastfetch --info` | Renders the Fastfetch telemetry block without the dragon logo. |

> **Tip:** To enable animations by default without passing `--animate`, set `KFF_ANIMATE=true` in `~/.config/kalifastfetch/config.conf`. Non-interactive pipes, `TERM=dumb`, and `NO_COLOR=1` automatically fall back to clean static output.

---

## Illustrative Terminal Preview

Startup boot sequence (`kalifastfetch --animate`):

```text
██╗  ██╗    █████╗    ██╗        ██╗
██║ ██╔╝   ██╔══██╗   ██║        ██║
█████╔╝    ███████║   ██║        ██║
██╔═██╗    ██╔══██║   ██║        ██║
██║  ██╗   ██║  ██║   ███████╗   ██║
╚═╝  ╚═╝   ╚═╝  ╚═╝   ╚══════╝   ╚═╝

      F A S T F E T C H   •   K A L I   L I N U X   E D I T I O N
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[BOOT]  Initializing KaliFastfetch v2.0.0...
[OK]    Terminal capabilities detected (160x44, truecolor)
[OK]    Kali dragon asset loaded (88x33 Braille HD, UTF-8)
[OK]    System telemetry collected (Kali GNU/Linux Rolling, 7.2.15+kali-amd64)
[OK]    Color engine initialized (scheme: gradient)
[OK]    Animation engine ready (speed: normal)

          [██████████████████████████████████████] 100%
```

Followed by the progressive dragon reveal, vertical scanline sweep, and the aligned Fastfetch system panel (`SYSTEM`, `WORKSPACE`, `HARDWARE`, `NETWORK`).

---

## Installation

### Prerequisites

- **OS**: Kali Linux (recommended) or any modern Linux distribution (Debian, Ubuntu, Arch, Fedora, openSUSE, Alpine).
- **Required**: [`fastfetch`](https://github.com/fastfetch-cli/fastfetch) (2.x+ recommended).
- **Recommended**: `python3` (for 24-bit truecolor frame interpolation; falls back automatically to POSIX `sh` + `awk` if absent).
- **Terminal**: Any UTF-8 terminal emulator with ANSI support (tested in GNOME Terminal at 1600×900).

Install Fastfetch on Kali Linux if needed:

```zsh
sudo apt update && sudo apt install -y fastfetch
```

### Install KaliFastfetch

```zsh
git clone https://github.com/Abdellah-mouida/Kali-fastfetch.git
cd Kali-fastfetch
chmod +x install.sh
./install.sh
```

Useful installer flags:

```zsh
./install.sh --install-deps   # Offer package-manager install if fastfetch is missing
./install.sh --add-path       # Idempotently add ~/.local/bin to ~/.zshrc or ~/.bashrc
```

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for full details on XDG paths, backups, and Zsh/Bash setup.

---

## Uninstallation

```zsh
./uninstall.sh
```

`uninstall.sh` removes only KaliFastfetch-owned files (`~/.local/bin/kalifastfetch`, `~/.local/share/kalifastfetch`, `~/.config/kalifastfetch/config.conf`, and the managed `~/.config/fastfetch/config.jsonc`), preserves your backup archive under `~/.config/fastfetch/backups/`, and restores your previous Fastfetch configuration if one existed prior to installation.

---

## Commands & Options

```text
kalifastfetch [OPTIONS]

Display Modes:
  -a, --animate            Play startup animation sequence, then show Fastfetch
  -s, --static             Show Fastfetch immediately without animation (default)
  -l, --logo               Render only the Kali dragon and wordmark
  -i, --info               Render only Fastfetch system information (no logo)
  -c, --compact            Use compact layout and compact Braille dragon

Appearance & Animation:
  -t, --theme <name>       Theme preset: cyber | amoled | compact | <path>
      --speed <preset>     Animation speed: fast | normal | slow
      --logo-color <mode>  Dragon colors: gradient | cyan | blue | violet | mono
      --layout <mode>      Layout mode: auto | full | compact | top | minimal
      --no-boot            Skip boot diagnostics during --animate
      --no-scan            Skip cyber scan beam during --animate
      --no-color           Disable ANSI color output

Diagnostics:
      --check              Inspect terminal, assets, and dependency readiness
  -v, --version            Show version information
  -h, --help               Show this help message
```

### Examples

```zsh
# Default instant profile
kalifastfetch

# Full animated startup at fast speed
kalifastfetch --animate --speed fast

# AMOLED theme with solid electric-blue dragon
kalifastfetch --theme amoled --logo-color blue

# Compact side-by-side mode for split panes
kalifastfetch --compact

# Verify terminal capabilities, assets, and Fastfetch
kalifastfetch --check
```

---

## Configuration

User preferences live in `~/.config/kalifastfetch/config.conf`, and the Fastfetch layout config lives in `~/.config/fastfetch/config.jsonc`. Three built-in theme presets (`kali-cyber.jsonc`, `kali-amoled.jsonc`, `kali-compact.jsonc`) are also included.

See [docs/CONFIGURATION.md](docs/CONFIGURATION.md) and [docs/ANIMATIONS.md](docs/ANIMATIONS.md) for all options and palette specifications.

---

## Project Architecture

```text
Kali-fastfetch/
├── README.md
├── LICENSE
├── CHANGELOG.md
├── Makefile
├── install.sh
├── uninstall.sh
├── bin/
│   └── kalifastfetch              # Main POSIX CLI entrypoint
├── assets/
│   ├── kali-dragon.txt            # Exact 88x33 UTF-8 Braille Kali dragon
│   ├── kali-dragon-compact.txt    # 53x20 Braille compact variant
│   └── kali-wordmark.txt          # Spaced KALI block wordmark
├── config/
│   ├── config.jsonc               # Default Fastfetch configuration
│   ├── kalifastfetch.conf         # User preferences template
│   └── themes/
│       ├── kali-cyber.jsonc       # Cyan / Kali blue / violet theme
│       ├── kali-amoled.jsonc      # High-contrast AMOLED theme
│       └── kali-compact.jsonc     # Compact terminal theme
├── scripts/
│   ├── renderer.sh                # Terminal caps, color fallbacks, gradients
│   ├── system-info.sh             # Dynamic system probe & Fastfetch runner
│   ├── animation.sh               # Multi-stage startup animation engine
│   └── startup.sh                 # Startup mode orchestrator
├── docs/
│   ├── INSTALLATION.md
│   ├── ANIMATIONS.md
│   └── CONFIGURATION.md
└── tests/
    ├── test-config.sh
    ├── test-installer.sh
    └── test-rendering.sh
```

---

## Troubleshooting

- **`kalifastfetch: command not found`**: Ensure `~/.local/bin` is in your `PATH` (add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` or `~/.bashrc`, or run `./install.sh --add-path`).
- **Braille characters look misaligned or broken**: Confirm your terminal uses UTF-8 (`LANG=en_US.UTF-8` or similar) and a font with Unicode Braille Patterns support (e.g., DejaVu Sans Mono, Noto Sans Mono, JetBrains Mono, Ubuntu Mono, or Cantarell/Monospace in GNOME Terminal).
- **Colors appear muted**: Verify `COLORTERM=truecolor` or `TERM=xterm-256color` is set in your terminal profile. Run `kalifastfetch --check` to inspect detected capabilities.
- **Dragon clipped in a narrow pane**: Resize the window or use `--compact` / `--layout top` (the default `auto` mode adapts automatically).

---

## Development & Testing

```zsh
make lint   # Run POSIX sh -n syntax checks across all scripts
make test   # Run config, installer, and rendering test suites
```

---

## Contributing

Contributions are welcome:

1. Fork the repository and create a feature branch.
2. Keep shell scripts POSIX `/bin/sh` compatible unless explicitly isolated.
3. Run `make test` to verify syntax, config validity, installer safety, and rendering fallbacks.
4. Submit a clear pull request describing your changes.

---

## License

Licensed under the [MIT License](LICENSE).
