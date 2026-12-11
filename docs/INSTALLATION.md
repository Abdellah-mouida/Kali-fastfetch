# Installation

1. Install Fastfetch through your distribution package manager.
2. Clone or extract this repository.
3. Run `chmod +x install.sh && ./install.sh` as your regular user.
4. Ensure `~/.local/bin` is on `PATH`.
5. Run `kalifastfetch`.

The installer writes only to `$XDG_DATA_HOME/kalifastfetch` (or `~/.local/share/kalifastfetch`) and `~/.local/bin/kalifastfetch`. It does not edit your normal Fastfetch configuration or shell startup files. Existing KaliFastfetch-owned paths are backed up under `kalifastfetch-backups`.

Run `./uninstall.sh` from the source directory to remove the installed command and app data and restore the latest saved versions where available.
