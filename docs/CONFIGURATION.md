# Configuration Guide

## User Settings (`~/.config/kalifastfetch/config.conf`)

```ini
KFF_ANIMATE=false         # false = instant static default, true = animate on launch
KFF_SPEED="normal"        # fast | normal | slow
KFF_THEME="cyber"         # cyber | amoled | compact
KFF_LOGO_COLOR="gradient" # gradient | cyan | blue | violet | mono
KFF_LAYOUT="auto"         # auto | full | compact | top | minimal
KFF_COLOR="auto"          # auto | truecolor | 256 | ansi | off
KFF_ICONS="auto"          # auto | nerd | unicode | ascii
KFF_SHOW_IP=false         # true | false (local IP hidden by default for privacy)
KFF_SHOW_BOOT=true        # true | false
KFF_SHOW_SCAN=true        # true | false
```

CLI flags always override `config.conf`, and `NO_COLOR=1` or `TERM=dumb` always disables ANSI colors (`TERM=dumb` also forces `ascii` icons and `minimal` layout).

---

## Nerd Font Icon System & Fallbacks

| Category | Nerd Font | Unicode Fallback | ASCII Fallback |
|---|---|---|---|
| Identity | `󰀄` | `◈` | `[U]` |
| Host | `󰌢` | `▣` | `[H]` |
| OS / Platform | `󰣇` | `◆` | `[O]` |
| Kernel | `󰒋` | `◎` | `[K]` |
| Shell | `󰆍` | `▸` | `[$]` |
| Desktop / Display | `󰇄` | `▤` | `[D]` |
| CPU | `󰻠` | `◈` | `[C]` |
| GPU | `󰢮` | `◇` | `[G]` |
| RAM / Swap | `󰍛` | `▥` | `[M]` |
| Storage | `󰋊` | `◫` | `[S]` |
| Network | `󰖟` | `⇄` | `[N]` |
| Battery / Power | `󰁹` | `⏻` | `[B]` |
| Uptime | `󰥔` | `◷` | `[T]` |
| Packages | `󰏖` | `▫` | `[P]` |
| Theme | `󰏘` | `◐` | `[A]` |
| Security / Session | `󰒃` | `◊` | `[#]` |

When `KFF_ICONS="auto"`:
1. `TERM=dumb` or non-UTF-8 locale selects `ascii` (plus `+ - |` ASCII box borders).
2. UTF-8 locale with a Nerd Font detected via `fc-list` selects `nerd`.
3. UTF-8 locale without a Nerd Font detected falls back cleanly to `unicode`.

---

## Color Palette & Gauges

| Role | Hex | Usage |
|---|---|---|
| Deep Violet / Dark Purple | `#3B1578` / `#5B21B6` | Primary dragon logo depth & upper shadow gradient |
| Dark Indigo / Midnight Blue | `#312E81` / `#1D409E` | Mid-logo body & subtle decorative frame accents |
| Electric Blue | `#367BF5` | Lower dragon highlights, separator spine, shiny headings |
| Bright Cyan | `#00D7FF` | Subtle logo edge highlights, username, network & toolchain highlights |
| Vivid Violet / Magenta / Crimson | `#8B5CF6` / `#D946EF` / `#E11D48` | Section indices, luminous section headers, targeted status accents |
| White / Light Gray | `#F0F6FF` / `#B8C6DA` | Primary readable values & secondary hardware/theme details |
| Muted Slate / Dim | `#7C8FA8` / `#3A4A6C` | Field labels, inactive diamond gauge track, horizontal rules |
| Semantic Status | `#32D583` / `#FFB547` / `#FF5A70` | Healthy (`ONLINE`/`ACTIVE`/`AUTHENTICATED`), warnings, critical usage |

Resource meters combine a radial dial (`○ ◔ ◑ ◕ ●`, ASCII `( ) (.) (o) (*)`) with a 10-cell diamond gauge (`◆ ◈ ◇`, ASCII `# .`) and resource-specific thresholds (CPU load, Memory/Swap pressure, Storage usage, and inverted Power/Battery capacity). Every layout preserves one empty line above the first visible element and one empty line below the last visible element.

---

## Responsive Layout Thresholds

When `KFF_LAYOUT="auto"`:

| Terminal Size | Layout Selected | Dragon Variant |
|---|---|---|
| `≥ 146 cols` and `≥ 34 lines` | `full` | 88×33 HD dragon side-by-side with Hacker Mode dashboard |
| `≥ 104 cols` and `≥ 22 lines` | `compact` | 53×20 compact dragon side-by-side with Hacker Mode dashboard |
| `≥ 60 cols` | `top` | 53×20 compact dragon centered above Hacker Mode dashboard |
| `< 60 cols` or `TERM=dumb` | `minimal` | Dashboard only (fits narrow panes without clipping) |
