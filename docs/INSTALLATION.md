# Installation Guide (Kali Fastfetch V3.2.4)

## Requirements

| Component | Purpose | Requirement |
|---|---|---|
| Linux OS | Host platform | Kali Linux (primary) or Debian/Ubuntu/Arch/Fedora/openSUSE/Alpine |
| `fastfetch` | Dynamic hardware & OS telemetry | Required (`2.x+` recommended) |
| `python3` | Full-screen V3 animated TUI & static renderer | Strongly recommended (native fallback built in) |
| UTF-8 Terminal | Braille dragon & box-drawing display | GNOME Terminal, Kitty, Alacritty, WezTerm, Foot, Tilix |

---

## Quick Install

1. Install Fastfetch and Python 3 if not already present:

   ```zsh
   sudo apt update && sudo apt install -y fastfetch python3
   ```

2. Clone and run the installer (no `sudo` required for user files):

   ```zsh
   git clone https://github.com/Abdellah-mouida/Kali-fastfetch.git
   cd Kali-fastfetch
   chmod +x install.sh
   ./install.sh --add-path
   ```

3. Ensure `~/.local/bin` precedes `/usr/bin` in `PATH` (handled automatically by `--add-path`), then launch:

   ```zsh
   fastfetch
   ```

---

## Installed File Locations

Kali Fastfetch V3 follows XDG Base Directory conventions and keeps **`fastfetch`** as the single user-facing command:

| Source | Installed Target | Purpose |
|---|---|---|
| `bin/fastfetch` | `~/.local/bin/fastfetch` | Sole user-facing CLI entrypoint |
| System `fastfetch` | `~/.local/share/kalifastfetch/libexec/fastfetch` | Private compiled telemetry binary (not in `PATH`) |
| `config/config.jsonc` | `~/.config/fastfetch/config.jsonc` | Default Fastfetch layout |
| `config/kalifastfetch.conf` | `~/.config/kalifastfetch/config.conf` | User V3 TUI/theme settings (migrated cleanly on V2→V3 upgrade) |
| `assets/*` | `~/.local/share/kalifastfetch/assets/` | Full dragon, compact dragon, wordmark |
| `scripts/*` | `~/.local/share/kalifastfetch/scripts/` | V3 TUI, telemetry store, dashboard, renderer, icons, startup |
| `config/themes/*` | `~/.local/share/kalifastfetch/config/themes/` | `cyber`, `amoled`, and `compact` themes |

Any legacy `~/.local/bin/kalifastfetch` from V2 is removed automatically on install so no duplicate command remains.

---

## Backups & Idempotency

- Running `./install.sh` multiple times is safe and idempotent—even when `~/.local/bin` is already first in `PATH`, the installer never overwrites `libexec/fastfetch` with the wrapper script.
- Upgrading from V2 migrates `KFF_ANIMATE=false` to `KFF_ANIMATE=true` once; V3 reinstalls preserve your `config.conf` untouched.
- Pre-existing `~/.config/fastfetch/config.jsonc` files are backed up to `~/.config/fastfetch/backups/<timestamp>/config.jsonc` and recorded in `~/.local/share/kalifastfetch/.manifest`.

---

## Uninstallation

```zsh
./uninstall.sh
```

Removes `~/.local/bin/fastfetch`, `~/.local/share/kalifastfetch` (including private `libexec/fastfetch`), and any legacy `kalifastfetch` binary, preserves `~/.config/fastfetch/backups/`, and restores your original `~/.config/fastfetch/config.jsonc` when a backup exists.
