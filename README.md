```text
██╗  ██╗    █████╗    ██╗        ██╗
██║ ██╔╝   ██╔══██╗   ██║        ██║
█████╔╝    ███████║   ██║        ██║
██╔═██╗    ██╔══██║   ██║        ██║
██║  ██╗   ██║  ██║   ███████╗   ██║
╚═╝  ╚═╝   ╚═╝  ╚═╝   ╚══════╝   ╚═╝
     F A S T F E T C H   V 3 . 2 . 3
```

# Kali Fastfetch V3.2.3

A minimalist, centered & full-screen, real-time **Kali Linux Fastfetch V3.2.3** cybersecurity workstation dashboard launched directly via the single user-facing command **`fastfetch`**.

---

## Features

- **Single `fastfetch` Entrypoint (`bin/fastfetch`)**: Typing `fastfetch` verifies `/etc/os-release` for Kali Linux (with `--no-kali` override for testing/other distros) and launches the unified live dashboard on interactive TTYs. The original compiled Fastfetch binary is isolated privately inside `~/.local/share/kalifastfetch/libexec/fastfetch` (never on `PATH`) for genuine telemetry and transparent pass-through of native queries (`fastfetch -s OS --format json`).
- **Pre-Launch Notice**: Displays a brief, abortable `KALI FASTFETCH V3.2.3` notice before entering the alternate screen (`Press Q at any time to quit and return to your terminal.`).
- **Continuously Animated Neon Kali Logo**: Smoothly interpolates Deep Violet (`#3B1578`) → Dark Purple (`#5B21B6`) → Dark Indigo (`#312E81`) → Midnight Blue (`#1D409E`) → Electric Blue (`#367BF5`) → Cyan (`#00D7FF`) across the exact Kali dragon silhouette in the default dashboard with zero shape distortion or flashing.
- **Consolidated 3-Section Layout**:
  - **SYSTEM**: OS, Kernel, Desktop / Window Manager, Shell, Uptime.
  - **HARDWARE**: CPU, GPU, RAM, Swap, Storage, Thermal / Power, plus a consistent row of **circular Braille consumption gauges** (highlighting RAM alongside CPU, GPU when exposed, Swap, Storage, and Power — zero rectangular bars).
  - **NETWORK**: Active interface, connection status, live download speed (`B/s`, `KB/s`, `MB/s`), live upload speed, and privacy-redacted IP (opt-in via `--show-ip`).
- **Bottom-Center Digital Clock**: Dedicated `HH:MM:SS` large half-block digital clock centered at the bottom of the terminal (date-free), updated every second.
- **Clean Negative-Space Composition**: Zero horizontal divider lines or border clutter around the Kali logo; bold section titles and bold specification labels aligned cleanly to one fixed separator column.
- **Line-Diffed Alternate Screen Engine**: Low-CPU, flicker-free updates, `SIGWINCH` resize adaptation, non-blocking `/proc` + `/sys` + async Fastfetch JSON store (`scripts/telemetry.py`), and automatic static fallback in pipes, `TERM=dumb`, or `NO_COLOR=1`.

---

## Display Modes & Usage

| Mode | Command | Behavior |
|---|---|---|
| **Live Dashboard (Default)** | `fastfetch` | Verifies Kali Linux, shows brief `Q`-abortable notice, and launches the centered live dashboard with flowing neon Kali logo and circular gauges. |
| **Static Dashboard** | `fastfetch --static` (`-s`) | Instant gradient Kali dragon + static 3-section dashboard (also automatic for pipes, `TERM=dumb`, `NO_COLOR=1`). |
| **Logo Only** | `fastfetch --logo` (`-l`) | Renders the gradient Kali dragon and spaced `K A L I` wordmark. |
| **Dashboard Only** | `fastfetch --info` (`-i`) | Renders the static 3-section system intelligence dashboard without the dragon logo. |
| **Non-Kali Override** | `fastfetch --no-kali` | Bypasses `/etc/os-release` Kali verification on non-Kali Linux systems. |
| **Raw Fastfetch** | `fastfetch --raw-fastfetch` | Renders using `libexec/fastfetch --config` directly. |
| **Native Pass-Through** | `fastfetch -s OS --format json` | Forwards native Fastfetch flags straight to the private `libexec/fastfetch` binary. |

### Interactive Controls

| Key | Action |
|---|---|
| `F` | Toggle between Centered and True Full-Screen layout |
| `Q` / `Ctrl+C` | Quit immediately and restore terminal |
| `R` | Refresh Fastfetch & `/proc` telemetry immediately |
| `H` | Show or toggle Help overlay |
| `Esc` | Close Help overlay |
| `Up`/`Down` / `j`/`k` / `PgUp`/`PgDn` | Scroll on small terminals |

---

## Installation

### Prerequisites

- **OS**: Kali Linux (primary) or modern Linux (Debian, Ubuntu, Arch, Fedora, openSUSE, Alpine).
- **Required**: [`fastfetch`](https://github.com/fastfetch-cli/fastfetch) (`2.x+` recommended) and `python3` (for the live TUI; static native fallback works without `python3`).
- **Recommended**: A **Nerd Font** (falls back cleanly to Unicode or pure ASCII).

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

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for XDG paths, `libexec` isolation, and backups.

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
  (default)                Launch live V3.2.3 dashboard (press F for Full-Screen)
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
  -v, --version            Show version information (Kali Fastfetch V3.2.3)
  -h, --help               Show this help message
```

---

## Versioning Rule

This project follows semantic versioning (`MAJOR.MINOR.PATCH`). Every code, configuration, or documentation change increments the version across `bin/fastfetch`, `scripts/tui.py`, `scripts/animation.sh`, `install.sh`, documentation, `CHANGELOG.md`, and tests (current release: **`3.2.3`**).

---

## Development & Testing

```zsh
make lint   # Run POSIX sh -n and Python AST checks
make test   # Run config, installer, rendering, and TUI unit/PTY test suites
```

---

## License

Licensed under the [MIT License](LICENSE).
