# Configuration Guide (Kali Fastfetch V3)

## User Settings (`~/.config/kalifastfetch/config.conf`)

```ini
KFF_ANIMATE=true          # true = full-screen V3 TUI default, false = instant static view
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

CLI flags always override `config.conf`. Non-TTY pipes, `NO_COLOR=1`, and `TERM=dumb` never launch the interactive TUI and automatically render clean static output (`TERM=dumb` also forces `ascii` icons and `minimal` layout).

---

## Interactive TUI Controls

During the pre-launch notice and active V3 TUI session (all single-key, no Enter required):

| Key | Behavior |
|---|---|
| `Q` / `Ctrl+C` | Abort pre-launch immediately or exit TUI and restore original terminal |
| `N` | Switch to **Normal View** (centered real-time monitor with neon-only logo) |
| `A` | Switch to optional **Animated View** (3-pane Cyber Operations workstation) |
| `Space` | Pause or resume visual animations (telemetry sampling continues independently) |
| `R` | Refresh Fastfetch JSON and `/proc` telemetry immediately |
| `H` / `Esc` | Toggle or close floating Help overlay |
| `Up`/`Down` / `j`/`k` / `PgUp`/`PgDn` | Scroll Normal View when output exceeds terminal height |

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

---

## Color Palette & Gauges

| Role | Hex | Usage |
|---|---|---|
| Deep Violet / Dark Purple | `#3B1578` / `#5B21B6` | Primary dragon logo depth & upper shadow gradient |
| Dark Indigo / Midnight Blue | `#312E81` / `#1D409E` | Mid-logo body & subtle decorative frame accents |
| Electric Blue | `#367BF5` | Lower dragon highlights, separator spine, shiny headings |
| Bright Cyan | `#00D7FF` | Subtle logo edge highlights, packet pulses, network highlights |
| Vivid Violet / Magenta / Crimson | `#8B5CF6` / `#D946EF` / `#E11D48` | Section indices, luminous section headers, targeted status accents |
| Dim Muted Violet/Slate | `#4C4A7A` | Ultra-subtle bottom status bar & shortcut hints |
| White / Light Gray | `#F0F6FF` / `#B8C6DA` | Primary readable values & secondary hardware/theme details |
| Semantic Status | `#32D583` / `#FFB547` / `#FF5A70` | Healthy (`ONLINE`/`ACTIVE`/`AUTHENTICATED`), warnings, critical usage |

Resource meters combine a radial dial (`○ ◔ ◑ ◕ ●`, ASCII `( ) (.) (o) (*)`) with a 10-cell diamond gauge (`◆ ◈ ◇`, ASCII `# .`) and resource-specific thresholds.

---

## Responsive Layout Thresholds

| Terminal Size | Animated V3 TUI Layout | Static (`--static`) Layout |
|---|---|---|
| `≥ 132×25` | 3-Pane Workstation (Identity + Cyber Ops + Live Intel) | Side-by-side full dragon (`≥146×34`) or compact |
| `88–131` cols | 2-Pane Split (Identity/Ops + Live Intel) | Side-by-side compact dragon |
| `56–87` cols | Stacked Cyber Ops strip + Live Intel | Compact dragon above console (`≥60` cols) |
| `< 56` cols or `TERM=dumb` | Single-column Live System Intelligence | Dashboard only (fits without clipping) |
