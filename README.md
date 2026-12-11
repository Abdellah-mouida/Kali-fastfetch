# Kalifastfetch

A Kali Linux Fastfetch theme with a framed Kali ASCII dragon, an AMOLED-friendly cyan/blue palette, a detailed desktop and hardware profile, and an optional animated 3D logo.

## Preview

- Static profile: custom Kali artwork on the left and system information on the right.
- Colors: electric cyan, Kali blue, cool white, and muted blue-grey.
- Resource usage: RAM and swap include percentage bars and values.
- Privacy: local IP addresses are not included in the default module list.
- Animation: Fastfetch's native rotating 3D logo, started only when requested.

## Requirements

- Kali Linux or another Linux distribution.
- Fastfetch installed.
- Fastfetch 2.71 or newer for the animated logo. The static theme works on earlier builds that support the current config options.
- A terminal with UTF-8 and ANSI color support. GNOME Terminal is suitable.

On Kali, install Fastfetch if needed:

```zsh
sudo apt update
sudo apt install fastfetch
```

## Install

Extract the ZIP, open a terminal in the extracted `Kalifastfetch` directory, then run:

```zsh
chmod +x install.sh
./install.sh
```

The installer copies these files:

| Package file | Installed location |
|---|---|
| `config.jsonc` | `~/.config/fastfetch/config.jsonc` |
| `assets/kali-fastfetch.txt` | `~/.config/fastfetch/kali-fastfetch.txt` |
| `bin/kali-fastfetch-spin` | `~/.local/bin/kali-fastfetch-spin` |

Existing files with the same names are backed up under `~/.config/fastfetch/backups/<timestamp>/` before being replaced. The installer does not use `sudo`, install packages, or modify `.zshrc`.

After installation, run:

```zsh
fastfetch
```

## Animation

Start the rotating Kali logo with:

```zsh
~/.local/bin/kali-fastfetch-spin
```

Press `Ctrl+C` to stop it. If `~/.local/bin` is already in your `PATH`, you can use the shorter command:

```zsh
kali-fastfetch-spin
```

The animation uses Fastfetch's native `spin` logo mode and refreshes the display about ten times per second. It is optional; normal `fastfetch` remains a one-shot static display.

## Uninstall

From the extracted package directory:

```zsh
chmod +x uninstall.sh
./uninstall.sh
```

The uninstaller removes the three installed Kalifastfetch files. It leaves timestamped backups untouched. Check the backup directory before restoring an older configuration.

## Customize

Edit `~/.config/fastfetch/config.jsonc` to change the modules, colors, or spacing. Edit `~/.config/fastfetch/kali-fastfetch.txt` to change the logo artwork. Fastfetch reads the configuration each time it runs; no shell restart is required.

## References

- [Fastfetch configuration guide](https://fastfetch.dev/config/)
- [Fastfetch logo options](https://github.com/fastfetch-cli/fastfetch/wiki/Logo-options)

The custom text artwork and theme files in this package are provided for personal customization. Fastfetch itself is a separate project.
