```text
██╗  ██╗    █████╗    ██╗        ██╗
██║ ██╔╝   ██╔══██╗   ██║        ██║
█████╔╝    ███████║   ██║        ██║
██╔═██╗    ██╔══██║   ██║        ██║
██║  ██╗   ██║  ██║   ███████╗   ██║
╚═╝  ╚═╝   ╚═╝  ╚═╝   ╚══════╝   ╚═╝
       F A S T F E T C H   V 3
```

# Kali Fastfetch V3

A full-screen, continuously animated **Kali Linux Fastfetch V3 (`3.0.0`)** cybersecurity workstation interface launched directly via the single user-facing command **`fastfetch`**.

---

## Features

- **Single `fastfetch` Entrypoint (`bin/fastfetch`)**: Typing `fastfetch` launches the full-screen V3 animated dashboard by default on interactive TTYs. The original compiled Fastfetch binary is isolated privately inside `~/.local/share/kalifastfetch/libexec/fastfetch` (never on `PATH`) for genuine system telemetry and transparent pass-through of native queries (`fastfetch -s OS --format json`).
- **Pre-Launch Exit Notice**: Displays a brief, abortable `KALI FASTFETCH V3` notice before entering the alternate screen (`Press Q at any time to quit and return to your terminal.`).
- **Full-Screen 3-Pane Cybersecurity Workstation (`scripts/tui.py`)**:
  - **Left — Kali Identity**: Animated 88×33 (or compact 53×20) UTF-8 Braille dragon with a Deep Violet → Dark Purple → Dark Indigo → Midnight Blue → Electric Blue → Cyan depth gradient (`#3B1578 → #5B21B6 → #312E81 → #1D409E → #367BF5 → #00D7FF`) and smooth vertical energy pulse.
  - **Center — Cyber Operations**: Animated local bus/interface topology with moving data packets, live `/proc` sparklines (CPU, RAM, RX/TX throughput), scrolling hex/matrix streams, and rotating diagnostic telemetry.
  - **Right — Live System Intelligence**: Four structured sections (`[01] SYSTEM`, `[02] HARDWARE`, `[03] NETWORK`, `[04] ENVIRONMENT`) with one fixed separator column (`│`) and radial + diamond resource gauges (`◑ ◆◆◆◆◆◇◇◇◇◇`).
- **Discreet Controls & Context-Sensitive Navigation**:
  - Ultra-subtle dim bottom status hint (`q quit · n normal · space pause · h help`).
  - Instant single-key controls (no Enter required): `Q` quit & restore terminal, `N` Normal View (static layout), `A` Animated View, `Space` pause/resume, `R` refresh telemetry, `H` / `Esc` toggle complete Help overlay.
- **Line-Diffed Alternate Screen Engine**: Low-CPU, flicker-free differential updates, `SIGWINCH` resize adaptation across wide/medium/narrow/ultra-narrow viewports, non-blocking `/proc` + async Fastfetch JSON store (`scripts/telemetry.py`), and automatic fallback to static output in pipes, `TERM=dumb`, or `NO_COLOR=1`.

---

## Display Modes & Usage

| Mode | Command | Behavior |
|---|---|---|
| **V3 Animated TUI (Default)** | `fastfetch` or `fastfetch --animate` | Shows brief `Q`-abortable pre-launch notice, creative boot sequence, and full-screen animated 3-pane workstation. |
| **Static Dashboard** | `fastfetch --static` (`-s`) | Instant gradient Kali dragon + static V3 dashboard (also automatic for pipes, `TERM=dumb`, `NO_COLOR=1`). |
| **Logo Only** | `fastfetch --logo` (`-l`) | Renders the gradient Kali dragon and spaced `K A L I` wordmark. |
| **Dashboard Only** | `fastfetch --info` (`-i`) | Renders the static four-section cybersecurity console without the dragon logo. |
| **Raw Fastfetch** | `fastfetch --raw-fastfetch` | Renders using `libexec/fastfetch --config` directly. |
| **Native Pass-Through** | `fastfetch -s OS --format json` | Forwards native Fastfetch flags straight to the private `libexec/fastfetch` binary. |

### Interactive TUI Shortcuts

| Key | Action |
|---|---|
| `Q` / `Ctrl+C` | Quit immediately from pre-launch notice, boot sequence, TUI, or Normal View and restore terminal |
| `N` | Switch to **Normal View** (static V3 layout inside session; `Up`/`Down`/`j`/`k`/`PgUp`/`PgDn` to scroll) |
| `A` | Return to **Animated View** |
| `Space` | Pause / resume live animations |
| `R` | Refresh Fastfetch & `/proc` telemetry immediately |
| `H` / `Esc` | Toggle / dismiss floating Help overlay |

---

## Installation

### Prerequisites

- **OS**: Kali Linux (primary) or modern Linux (Debian, Ubuntu, Arch, Fedora, openSUSE, Alpine).
- **Required**: [`fastfetch`](https://github.com/fastfetch-cli/fastfetch) (`2.x+` recommended) and `python3` (for the V3 full-screen TUI; static native fallback works without `python3`).
- **Recommended**: A **Nerd Font** (falls back cleanly to geometric Unicode or pure ASCII).

```zsh
sudo apt update && sudo apt install -y fastfetch python3
git clone https://github.com/Abdellah-mouida/Kali-fastfetch.git
cd Kali-fastfetch
chmod +x install.sh
./install.sh --add-path
```

Restart your shell (or `export PATH="$HOME/.local/bin:$PATH"`) and run:

```zsh
fastfetch
```

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for XDG paths, `libexec` isolation, backups, and V2→V3 upgrades.

---

## Uninstallation

```zsh
./uninstall.sh
```

Removes `~/.local/bin/fastfetch`, `~/.local/share/kalifastfetch` (including private `libexec/fastfetch`), and any legacy `kalifastfetch` binary, while preserving `~/.config/fastfetch/backups/` and restoring your original `~/.config/fastfetch/config.jsonc` when a backup exists.

---

## Commands & Options

```text
fastfetch [OPTIONS]

Display Modes:
  -a, --animate            Launch full-screen animated V3 dashboard (TTY default)
  -s, --static             Show static V3 dashboard without entering TUI
  -l, --logo               Render only the Kali dragon and wordmark
  -i, --info               Render only the static system intelligence dashboard
  -c, --compact            Use compact layout and compact Braille dragon

Appearance & Dashboard:
  -t, --theme <name>       Theme preset: cyber | amoled | compact | <path>
      --speed <preset>     Animation speed: fast | normal | slow
      --logo-color <mode>  Dragon colors: gradient | cyan | blue | violet | mono
      --layout <mode>      Layout mode: auto | full | compact | top | minimal
      --icons <mode>       Icon set: auto | nerd | unicode | ascii
      --show-ip            Include active local IP address (hidden by default)
      --raw-fastfetch      Bypass dashboard renderer and use raw Fastfetch output
      --no-boot            Skip boot diagnostics sequence
      --no-scan            Skip cyber scan beam sequence
      --no-color           Disable ANSI color output

Diagnostics & Info:
      --check              Inspect terminal, icons, assets, and dependencies
  -v, --version            Show version information (Kali Fastfetch V3 (3.0.0))
  -h, --help               Show this help message
```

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
│   └── fastfetch                  # Sole POSIX CLI entrypoint (replaces kalifastfetch)
├── assets/
│   ├── kali-dragon.txt            # Exact 88x33 UTF-8 Braille Kali dragon
│   ├── kali-dragon-compact.txt    # 53x20 Braille compact variant
│   └── kali-wordmark.txt          # Spaced KALI block wordmark
├── config/
│   ├── config.jsonc               # Default Fastfetch configuration
│   ├── kalifastfetch.conf         # User preferences template (V3 defaults)
│   └── themes/
│       ├── kali-cyber.jsonc       # Dark violet / electric blue / cyan theme
│       ├── kali-amoled.jsonc      # High-contrast AMOLED theme
│       └── kali-compact.jsonc     # Compact terminal theme
├── scripts/
│   ├── icons.sh                   # Nerd Font / Unicode / ASCII capability detector
│   ├── renderer.sh                # Terminal caps, color fallbacks, gradients
│   ├── system-info.sh             # libexec binary resolver & telemetry runner
│   ├── telemetry.py               # Non-blocking /proc probes & Fastfetch JSON cache
│   ├── dashboard.py               # Static V3 console & Normal View renderer
│   ├── tui.py                     # Full-screen animated V3 workstation TUI
│   ├── animation.sh               # Startup sequence fallback
│   └── startup.sh                 # Mode orchestrator
├── docs/
│   ├── INSTALLATION.md
│   ├── ANIMATIONS.md
│   └── CONFIGURATION.md
└── tests/
    ├── test-config.sh
    ├── test-installer.sh
    ├── test-rendering.sh
    └── test-tui.py
```

---

## Development & Testing

```zsh
make lint   # Run POSIX sh -n and Python AST checks
make test   # Run config, installer, rendering, and V3 TUI unit/PTY test suites
```

---

## License

Licensed under the [MIT License](LICENSE).
