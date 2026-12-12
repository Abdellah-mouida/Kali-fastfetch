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

A polished, animated **Kali Linux Fastfetch** customization suite combining the high-resolution Braille Kali dragon artwork, a multi-stage startup animation engine, and an **Ultimate Hacker Mode** system intelligence dashboard powered by live Fastfetch telemetry and Nerd Font iconography.

---

## Features

- **Exact High-Detail Braille Kali Dragon**: Preserves the full 88×33 UTF-8 Braille dragon (`assets/kali-dragon.txt`) with an auto-selected 53×20 Braille compact variant (`assets/kali-dragon-compact.txt`) for smaller terminal windows.
- **Ultimate Hacker Mode Dashboard (`scripts/dashboard.py`)**: Replaces plain key/value rows with six numbered, Unicode-framed cybersecurity sections:
  - `[01] 󰀄 IDENTITY // ACCESS` — user/host, session privilege badge, platform, kernel, shell/terminal, session type
  - `[02] 󰣇 SYSTEM // ENVIRONMENT` — device model, uptime & packages, DE/WM, display resolution/Hz, GTK & icon themes
  - `[03] 󰻠 HARDWARE // PROCESSING` — CPU + real per-core mean utilization bar (`ACTIVE`), GPU (`DETECTED`)
  - `[04] 󰍛 MEMORY // RESOURCE MONITOR` — RAM and Swap progress bars with threshold coloring (`#32D583` / `#FFB547` / `#FF5A70`)
  - `[05] 󰋊 STORAGE // FILESYSTEM` — Root filesystem bar and Battery/AC status bar (when battery present)
  - `[06] 󰖟 NETWORK // INTERFACES` — Active interface status (`ONLINE` / `OFFLINE`) with **local IP hidden by default** (`IP REDACTED`, opt-in via `--show-ip`)
- **Adaptive Nerd Font Icon System (`scripts/icons.sh`)**: Automatically detects Nerd Fonts via `fc-list` and falls back cleanly to 1-cell geometric Unicode (`◈ ▣ ◆ ◎ ▸ ▤ ◇ ▥ ◫ ⇄ ⏻`) or pure ASCII (`[U] [H] [O]`) without breaking box alignment.
- **Multi-Stage Startup Animation**: Sweeping truecolor `K A L I` wordmark reveal, dynamic `[BOOT]` / `[OK]` checks, progressive dragon matrix reveal, and vertical cyber scan beam with clean `Ctrl+C` cleanup.
- **Responsive Layout Engine**: Adapts cleanly across 1600×900 displays, 80-column terminals, and narrow panes (`full`, `compact`, `top`, `minimal`).
- **Safe XDG Installer & Uninstaller**: Zero-root user installation, manifest-tracked backups, automatic restoration on uninstall, and Zsh/Bash compatibility.

---

## Animated vs Static Usage

| Mode | Command | Behavior |
|---|---|---|
| **Static (Default)** | `kalifastfetch` or `kalifastfetch --static` | Instant gradient Kali dragon + Hacker Mode dashboard. Recommended for `.zshrc` / `.bashrc`. |
| **Animated** | `kalifastfetch --animate` | Plays wordmark sweep, `[BOOT]`/`[OK]` diagnostics, dragon reveal, and scanline beam before transitioning into the dashboard. |
| **Logo Only** | `kalifastfetch --logo` | Renders the gradient Kali dragon and spaced `K A L I` wordmark. |
| **Dashboard Only** | `kalifastfetch --info` | Renders the six-section Hacker Mode dashboard without the dragon logo. |
| **Raw Fastfetch** | `kalifastfetch --raw-fastfetch` | Uses `fastfetch --config` directly without the modular Python dashboard renderer. |

> **Note:** Non-interactive pipes, `TERM=dumb`, and `NO_COLOR=1` automatically fall back to clean static output (`TERM=dumb` switches automatically to pure ASCII borders and `[U]`/`[C]`/`[M]` tags).

---

## Illustrative Dashboard Preview

Hacker Mode dashboard (`kalifastfetch --info`, values collected dynamically by Fastfetch):

```text
┌─ [01] 󰀄 IDENTITY // ACCESS ────────────────────────────────────────────┐
│ 󰀄 USER       <user>@<host>                               AUTHENTICATED │
│ 󰣇 PLATFORM   Kali GNU/Linux Rolling (x86_64)                           │
│ 󰒋 KERNEL     Linux 7.2.15+kali-amd64                                   │
│ 󰆍 SHELL      zsh 5.9.2 (gnome-terminal)                                │
│ 󰒃 SESSION    LOCAL / INTERACTIVE · Wayland                             │
└────────────────────────────────────────────────────────────────────────┘
┌─ [02] 󰣇 SYSTEM // ENVIRONMENT ─────────────────────────────────────────┐
│ 󰌢 HOST       <device model>                                            │
│ 󰥔 UPTIME     19h 42m · 3395 pkgs                                       │
│ 󰇄 DESKTOP    GNOME 50.5 / Mutter                                       │
│ 󰇄 DISPLAY    1600x900 @ 60Hz                                           │
│ 󰏘 THEME      adw-gtk3-blue-dark · Flat-Remix-Blue-Dark                 │
└────────────────────────────────────────────────────────────────────────┘
┌─ [03] 󰻠 HARDWARE // PROCESSING ────────────────────────────────────────┐
│ 󰻠 CPU        <processor>                                        ACTIVE │
│ 󰻠 UTIL       Core Mean                               [████░░░░░░]  42% │
│ 󰢮 GPU        <graphics adapter>                               DETECTED │
└────────────────────────────────────────────────────────────────────────┘
┌─ [04] 󰍛 MEMORY // RESOURCE MONITOR ────────────────────────────────────┐
│ 󰍛 RAM        <used> / <total>                        [████████░░]  81% │
│ 󰍛 SWAP       <used> / <total>                        [████░░░░░░]  44% │
└────────────────────────────────────────────────────────────────────────┘
┌─ [05] 󰋊 STORAGE // FILESYSTEM ─────────────────────────────────────────┐
│ 󰋊 ROOT /     <used>/<total> (ext4)                   [████░░░░░░]  36% │
│ 󰁹 POWER      AC Connected                            [██████████] 100% │
└────────────────────────────────────────────────────────────────────────┘
┌─ [06] 󰖟 NETWORK // INTERFACES ─────────────────────────────────────────┐
│ 󰖟 IFACE      wlan0 · IP REDACTED                                ONLINE │
└────────────────────────────────────────────────────────────────────────┘
  ●  ●  ●  ●  ●  ●  ●  ●   AMOLED // KALI
```

---

## Installation

### Prerequisites

- **OS**: Kali Linux (primary) or modern Linux (Debian, Ubuntu, Arch, Fedora, openSUSE, Alpine).
- **Required**: [`fastfetch`](https://github.com/fastfetch-cli/fastfetch) (`2.x+` recommended).
- **Recommended**: `python3` (for the Hacker Mode dashboard renderer and smooth truecolor animations; falls back cleanly to Fastfetch native config + POSIX `sh`/`awk` if absent) and a **Nerd Font** (falls back cleanly to Unicode/ASCII).
- **Terminal**: Tested on GNOME Terminal (including 1600×900) and 80-column terminals.

```zsh
sudo apt update && sudo apt install -y fastfetch
git clone https://github.com/Abdellah-mouida/Kali-fastfetch.git
cd Kali-fastfetch
chmod +x install.sh
./install.sh
```

Useful installer options:

```zsh
./install.sh --install-deps   # Install fastfetch if missing
./install.sh --add-path       # Idempotently add ~/.local/bin to ~/.zshrc or ~/.bashrc
```

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for XDG paths and backups.

---

## Uninstallation

```zsh
./uninstall.sh
```

Removes only KaliFastfetch-owned files, preserves `~/.config/fastfetch/backups/`, avoids deleting unrelated Fastfetch configs, and restores your previous Fastfetch config when a backup exists.

---

## Commands & Options

```text
kalifastfetch [OPTIONS]

Display Modes:
  -a, --animate            Play startup animation sequence, then show dashboard
  -s, --static             Show dashboard immediately without animation (default)
  -l, --logo               Render only the Kali dragon and wordmark
  -i, --info               Render only the Hacker Mode information dashboard
  -c, --compact            Use compact layout and compact Braille dragon

Appearance & Dashboard:
  -t, --theme <name>       Theme preset: cyber | amoled | compact | <path>
      --speed <preset>     Animation speed: fast | normal | slow
      --logo-color <mode>  Dragon colors: gradient | cyan | blue | violet | mono
      --layout <mode>      Layout mode: auto | full | compact | top | minimal
      --icons <mode>       Icon set: auto | nerd | unicode | ascii
      --show-ip            Include active local IP address (hidden by default)
      --raw-fastfetch      Bypass dashboard renderer and use raw Fastfetch output
      --no-boot            Skip boot diagnostics during --animate
      --no-scan            Skip cyber scan beam during --animate
      --no-color           Disable ANSI color output

Diagnostics:
      --check              Inspect terminal, icons, assets, and dependencies
  -v, --version            Show version information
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
│   ├── icons.sh                   # Nerd Font / Unicode / ASCII capability detector
│   ├── renderer.sh                # Terminal caps, color fallbacks, gradients
│   ├── system-info.sh             # Dynamic telemetry collector & runner
│   ├── dashboard.py               # Modular Hacker Mode dashboard renderer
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

- **Missing icons / boxes (`□`) in terminal**: Ensure a Nerd Font (such as `CaskaydiaCove Nerd Font`, `FiraCode Nerd Font`, or `JetBrainsMono Nerd Font`) is selected in your terminal profile, or switch to clean geometric symbols with `kalifastfetch --icons unicode` (or `KFF_ICONS="unicode"` in `~/.config/kalifastfetch/config.conf`).
- **Need to show local IP in `[06] NETWORK`**: Pass `--show-ip` or set `KFF_SHOW_IP=true` in `config.conf` (hidden by default for privacy).
- **`kalifastfetch: command not found`**: Add `export PATH="$HOME/.local/bin:$PATH"` to `~/.zshrc` or `~/.bashrc`, or run `./install.sh --add-path`.

---

## Development & Testing

```zsh
make lint   # Run POSIX sh -n and Python AST checks
make test   # Run config, installer, and rendering test suites
```

---

## License

Licensed under the [MIT License](LICENSE).
