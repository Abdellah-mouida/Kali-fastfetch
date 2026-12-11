# KaliFastfetch

A polished Kali Linux Fastfetch experience with the original Braille dragon, a wider-spaced KALI ASCII identity, an AMOLED/electric-blue system profile, and an optional finite startup reveal.

## Project wordmark

```text
██╗  ██╗   █████╗   ██╗       ██╗
██║ ██╔╝  ██╔══██╗  ██║       ██║
█████╔╝   ███████║  ██║       ██║
██╔═██╗   ██╔══██║  ██║       ██║
██║  ██╗  ██║  ██║  ███████╗  ██║
╚═╝  ╚═╝  ╚═╝  ╚═╝  ╚══════╝  ╚═╝
```

## Features

- Full supplied Braille/Unicode Kali dragon preserved in `assets/kali-dragon.txt`.
- Separate block KALI wordmark with additional whitespace between the letter groups.
- AMOLED black, Kali blue, cyan, violet, green, amber, and cool-white palette.
- Dynamic Fastfetch modules for OS, host, kernel, uptime, packages, shell, desktop, window manager, themes, terminal, CPU, GPU, RAM, swap, disk, and battery when supported.
- Static by default; optional finite startup animation with progressive dragon reveal.
- Compact and information-only modes.
- POSIX shell scripts, Zsh/Bash-compatible usage, isolated tests, backup-aware install and uninstall.
- Does not modify the user's normal Fastfetch configuration or shell startup files.

## Requirements

Linux, Fastfetch, a UTF-8 terminal, and POSIX `sh`. Truecolor is recommended. The display respects `NO_COLOR` and `TERM=dumb`.

On Kali, install Fastfetch with:

```zsh
sudo apt update
sudo apt install fastfetch
```

## Installation

```zsh
chmod +x install.sh
./install.sh
```

The installer stores the app in `~/.local/share/kalifastfetch` (or `$XDG_DATA_HOME/kalifastfetch`) and installs `~/.local/bin/kalifastfetch`. Existing KaliFastfetch install paths are backed up under `kalifastfetch-backups`. It does not edit `.zshrc`, `.bashrc`, or `~/.config/fastfetch`.

Ensure `~/.local/bin` is on `PATH`. For Zsh, add this only when needed:

```zsh
export PATH="$HOME/.local/bin:$PATH"
```

## Commands

| Command | Action |
|---|---|
| `kalifastfetch` | Static system profile (default) |
| `kalifastfetch --static` | Static system profile |
| `kalifastfetch --animate` | Finite startup reveal, then Fastfetch |
| `kalifastfetch --logo` | Print the full dragon artwork |
| `kalifastfetch --info` | System information without custom artwork |
| `kalifastfetch --compact` | Compact layout |
| `kalifastfetch --version` | Installed version |
| `kalifastfetch --help` | Help |

Choose animation speed with `KALIFASTFETCH_SPEED=fast|normal|slow kalifastfetch --animate`. Animation is opt-in; normal invocations never wait for it. It falls back to static output for non-interactive output, `NO_COLOR`, or `TERM=dumb`.

## Configuration

Installed Fastfetch profiles are under `~/.local/share/kalifastfetch/config/`. Edit the JSONC-named profiles (their contents are strict JSON) to tune modules, colors, separators, and key widths. Customize the assets under `assets/`. Fastfetch gathers system data dynamically; host-specific values are not hardcoded. Local IP addresses are intentionally omitted from the default profile.

## Uninstall

Run `./uninstall.sh` from the source directory. Only KaliFastfetch's command and app data directory are removed; the latest pre-install backup is restored where available. Backups are retained.

## Development

```zsh
make test
```

Tests use temporary directories and a mocked Fastfetch executable; they do not modify the real user's configuration.

## Layout

```text
assets/       original dragon and spaced KALI wordmark
bin/          kalifastfetch CLI
config/       full, compact, and AMOLED Fastfetch profiles
scripts/      renderer, animation, startup, system info
docs/         installation, animation, configuration
tests/        shell, config, rendering, installer tests
install.sh
uninstall.sh
Makefile
VERSION
README.md
CHANGELOG.md
```

Kali Linux and Fastfetch are independent projects and retain their own names and trademarks. No affiliation is implied. No software license is currently declared by this repository.
