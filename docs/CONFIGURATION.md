# Configuration Guide (Kali Fastfetch V3.2.4)

## User Settings (`~/.config/kalifastfetch/config.conf`)

```ini
KFF_ANIMATE=true          # true = live dashboard default, false = static view
KFF_SPEED="normal"        # fast | normal | slow (logo neon flow speed)
KFF_THEME="cyber"         # cyber | amoled | compact
KFF_LOGO_COLOR="gradient" # gradient | cyan | blue | violet | mono
KFF_LAYOUT="auto"         # auto | full | compact | top | minimal
KFF_COLOR="auto"          # auto | truecolor | 256 | ansi | off
KFF_ICONS="auto"          # auto | nerd | unicode | ascii
KFF_SHOW_IP=false         # true | false (local IP hidden by default for privacy)
```

CLI flags always override `config.conf`. Non-TTY pipes, `NO_COLOR=1`, and `TERM=dumb` never launch the interactive TUI and automatically render clean static output (`TERM=dumb` also forces `ascii` icons and `minimal` layout).

---

## Interactive Controls

During the pre-launch notice and active live dashboard (single-key, no Enter required):

| Key | Behavior |
|---|---|
| `F` | Toggle instantly between Centered and True Full-Screen layout |
| `Q` / `Ctrl+C` | Abort pre-launch immediately or exit TUI and restore original terminal |
| `R` | Refresh Fastfetch JSON and `/proc` telemetry immediately |
| `H` | Show or toggle floating Help overlay |
| `Esc` | Close floating Help overlay |
| `Up`/`Down` / `j`/`k` / `PgUp`/`PgDn` | Scroll dashboard when terminal height is small |

---

## Nerd Font Icon System & Fallbacks

| Category | Nerd Font | Unicode Fallback | ASCII Fallback |
|---|---|---|---|
| Identity | `󰀄` | `●` | `[U]` |
| OS / Platform | `󰣇` | `✦` | `[O]` |
| Kernel | `󰒋` | `◎` | `[K]` |
| Desktop / Display | `󰇄` | `▤` | `[D]` |
| Shell | `󰆍` | `▸` | `[$]` |
| Uptime | `󰥔` | `◷` | `[T]` |
| CPU | `󰻠` | `◎` | `[C]` |
| GPU | `󰢮` | `◉` | `[G]` |
| RAM | `󰍛` | `◐` | `[M]` |
| Swap | `󰾴` | `◑` | `[W]` |
| Storage | `󰋊` | `◫` | `[S]` |
| Thermal | `󰔏` | `☼` | `[F]` |
| Battery / Power | `󰁹` | `⏻` | `[B]` |
| Network / Link | `󰖟` / `󰤨` | `⇄` / `◉` | `[N]` / `[~]` |
| Download / Upload | `󰇚` / `󰕒` | `↓` / `↑` | `[v]` / `[^]` |
| IP | `󰩟` | `◎` | `[@]` |

---

## Color Palette & Circular Gauges

| Role | Hex | Usage |
|---|---|---|
| Deep Violet / Dark Purple | `#3B1578` / `#5B21B6` | Flowing dragon logo base & empty gauge tracks |
| Dark Indigo / Midnight Blue | `#312E81` / `#1D409E` | Mid-logo body & subtle separator accents |
| Electric Blue | `#367BF5` | Lower dragon highlights, headings, clock accent |
| Bright Cyan | `#00D7FF` | Neon glow crest, RAM/network highlights, clock edge |
| Vivid Violet / Magenta / Crimson | `#8B5CF6` / `#D946EF` / `#E11D48` | Section titles, GPU accents, high-load intensity |
| Dim Muted Violet/Slate | `#545086` | Subtle bottom shortcut hint |
| White / Light Gray | `#F0F6FF` / `#BAC8DC` | Readable values & bold specification labels |
| Semantic Status | `#32D583` / `#FFB547` / `#FF5A70` | Healthy (`ONLINE`), warning, critical utilization |

Resource gauges use a reusable `6×3` Braille circular ring (`render_circular_gauge`, with 1-row radial Unicode dials `○ ◔ ◑ ◕ ●` on short `<30`-row terminals) showing exact percentage inside the ring and smooth clockwise proportional fill from 0% to 100%.
