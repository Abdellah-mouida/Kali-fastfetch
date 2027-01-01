# Animation & TUI Engine (Kali Fastfetch V3.2.3)

Kali Fastfetch V3.2.3 (`3.2.3`) runs a centered & full-screen real-time cybersecurity dashboard (`scripts/tui.py`) backed by non-blocking `/proc` & `/sys` telemetry (`scripts/telemetry.py`) and private `libexec/fastfetch` JSON probes.

---

## Launch & Runtime Lifecycle

When invoked interactively with `fastfetch`:

1. **Kali Linux Check**: Verifies `/etc/os-release` identifies Kali Linux (`ID=kali`). Non-Kali systems receive a clean message and exit `1` unless `--no-kali` is passed.
2. **Pre-Launch Exit Notice (Normal Terminal)**: Prints a concise notice:
   ```text
   KALI FASTFETCH V3.2.3

   Press Q at any time to quit and return to your terminal.

   Initializing...
   ```
   Pressing `Q` or `Ctrl+C` during initialization cancels immediately and returns cleanly to the shell without entering the alternate screen.
3. **Unified Live Dashboard (Centered / Full-Screen)**: Enters the alternate screen and renders the live composition (press **`F`** at any time to toggle between Centered and True Full-Screen layout):
   - **Continuously Animated Neon Kali Logo**: Smoothly interpolates Deep Violet → Dark Purple → Dark Indigo → Midnight Blue → Electric Blue → Cyan across the Kali dragon on every frame with a traveling neon highlight wave.
   - **Consolidated 3-Section Telemetry (`SYSTEM`, `HARDWARE`, `NETWORK`)**: Bold section titles, bold specification labels aligned to one separator column, zero dividing lines around the logo, and proportional Braille circular utilization gauges (`render_circular_gauge`) instead of rectangular bars.
   - **Bottom-Center Large Digital Clock**: Dedicated `HH:MM:SS` half-block clock centered at the bottom above the subtle footer, updated every second without date clutter.

---

## Performance & Terminal Restoration

- **Line-Diffed Compositing**: Only modified terminal rows are transmitted (`\033[{y+1};1H...\033[K`) in a single buffered write per frame.
- **No Blocking Subprocesses**: Live `/proc` & `/sys` probes run in microseconds while `libexec/fastfetch --format json` refreshes asynchronously in a background daemon thread.
- **Clean Restoration on Every Exit**: `try ... finally` and `SIGINT`/`SIGTERM`/`SIGHUP` handlers restore original `termios` attributes, SGR reset (`\033[0m`), cursor visibility (`\033[?25h`), and normal screen buffer (`\033[?1049l`).
- **Resize Adaptation (`SIGWINCH`)**: Dynamically centers and adapts between full dragon, compact dragon, and panel-only layouts on terminal resize without clipping or overlap.

---

## Speed & Options

| Flag / Setting | Description |
|---|---|
| `--speed fast` | ~0.65× frame pacing for faster logo neon flow |
| `--speed normal` | 1.0× default pacing (~12 FPS) |
| `--speed slow` | ~1.35× deliberate pacing |
| `--static` | Renders the static 3-section layout directly without entering the TUI |
