# Installation Guide

## Requirements

| Component | Purpose | Requirement |
|---|---|---|
| Linux OS | Host platform | Kali Linux (primary) or Debian/Ubuntu/Arch/Fedora/openSUSE/Alpine |
| `fastfetch` | Dynamic hardware & OS telemetry | Required (`2.x+` recommended) |
| `python3` | Smooth truecolor frame interpolation | Recommended (POSIX `sh` + `awk` fallback built in) |
| UTF-8 Terminal | Braille dragon & box-drawing display | GNOME Terminal, Kitty, Alacritty, WezTerm, Foot, Tilix |

---

## Quick Install

1. Install Fastfetch if not already present:

   ```zsh
   sudo apt update && sudo apt install -y fastfetch
   ```

2. Clone and run the installer (no `sudo` required for user files):

   ```zsh
   git clone https://github.com/Abdellah-mouida/Kali-fastfetch.git
   cd Kali-fastfetch
   chmod +x install.sh
   ./install.sh
   ```

3. If `~/.local/bin` is not in your `PATH` yet, either re-run with `--add-path` or add it manually to `~/.zshrc` (or `~/.bashrc`):

   ```zsh
   export PATH="$HOME/.local/bin:$PATH"
   ```

---

## Installed File Locations

KaliFastfetch follows XDG Base Directory conventions:

| Source | Installed Target | Purpose |
|---|---|---|
| `bin/kalifastfetch` | `~/.local/bin/kalifastfetch` | CLI command |
| `config/config.jsonc` | `~/.config/fastfetch/config.jsonc` | Default Fastfetch layout |
| `config/kalifastfetch.conf` | `~/.config/kalifastfetch/config.conf` | User animation/theme settings (preserved on upgrade) |
| `assets/*` | `~/.local/share/kalifastfetch/assets/` | Full dragon, compact dragon, wordmark |
| `scripts/*` | `~/.local/share/kalifastfetch/scripts/` | Icon detector, renderer, dashboard, animation, startup |
| `config/themes/*` | `~/.local/share/kalifastfetch/config/themes/` | `cyber`, `amoled`, and `compact` themes |

---

## Backups & Idempotency

- Running `./install.sh` multiple times is safe and idempotent.
- Your existing `~/.config/kalifastfetch/config.conf` is never overwritten on reinstall.
- If a pre-existing `~/.config/fastfetch/config.jsonc` existed before KaliFastfetch was installed, it is copied to `~/.config/fastfetch/backups/<timestamp>/config.jsonc` and recorded in `~/.local/share/kalifastfetch/.manifest`.

---

## Uninstallation

```zsh
./uninstall.sh
```

The uninstaller removes only KaliFastfetch-managed files, leaves `~/.config/fastfetch/backups/` untouched, avoids touching unrelated Fastfetch configurations, and restores your original `~/.config/fastfetch/config.jsonc` if a pre-install backup was recorded.
