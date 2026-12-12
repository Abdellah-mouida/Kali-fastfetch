# Configuration Guide

## User Settings (`~/.config/kalifastfetch/config.conf`)

```ini
KFF_ANIMATE=false       # false = instant static default, true = animate on launch
KFF_SPEED="normal"      # fast | normal | slow
KFF_THEME="cyber"       # cyber | amoled | compact
KFF_LOGO_COLOR="gradient" # gradient | cyan | blue | violet | mono
KFF_LAYOUT="auto"       # auto | full | compact | top | minimal
KFF_COLOR="auto"        # auto | truecolor | 256 | ansi | off
KFF_SHOW_BOOT=true      # true | false
KFF_SHOW_SCAN=true      # true | false
```

CLI flags always override `config.conf`, and `NO_COLOR=1` or `TERM=dumb` always disables ANSI colors.

---

## Color Palette

| Role | Hex | Usage |
|---|---|---|
| Deep Black / AMOLED | `#000000` / `#080B12` | Terminal background & fade origin |
| Kali Electric Blue | `#367BF5` | Section dividers, gradients, borders |
| Bright Cyan | `#00D7FF` | Keys, highlights, primary dragon accents |
| Light Blue | `#8FCBFF` | Section titles & subtitles |
| Violet | `#A78BFA` | Hostname & gradient tail |
| Semantic Status | `#32D583` / `#FFB547` / `#FF5A70` | Usage bars (RAM, Swap, Disk, Battery) |
| Primary / Secondary Text | `#E6F1FF` / `#8195AE` | Values and muted separators |

---

## Built-in Themes (`config/themes/`)

- **`cyber`** (`kali-cyber.jsonc`): Full 88×33 dragon, `#00D7FF` keys, `│` vertical dividers, `━━` section headers, circular color dots.
- **`amoled`** (`kali-amoled.jsonc`): High-contrast `#367BF5` / `#8FCBFF` scheme with sleek `──` rules and `━─` usage bars.
- **`compact`** (`kali-compact.jsonc`): Pairs the 53×20 compact Braille dragon with a tightened key width (`10`) and condensed module list.

---

## Responsive Layout Thresholds

When `KFF_LAYOUT="auto"`:

| Terminal Size | Layout Selected | Dragon Variant |
|---|---|---|
| `≥ 148 cols` and `≥ 34 lines` | `full` | 88×33 HD dragon side-by-side |
| `≥ 104 cols` and `≥ 22 lines` | `compact` | 53×20 compact dragon side-by-side |
| `≥ 60 cols` | `top` | 53×20 compact dragon above info |
| `< 60 cols` | `minimal` | Info only (no logo clipping) |
