# Animation & TUI Engine (Kali Fastfetch V3)

Kali Fastfetch V3 (`3.0.0`) runs a full-screen, continuously animated cybersecurity workstation TUI (`scripts/tui.py`) backed by non-blocking `/proc` & `/sys` telemetry (`scripts/telemetry.py`) and private `libexec/fastfetch` JSON probes.

---

## Launch & Boot Lifecycle

When invoked interactively with `fastfetch`:

1. **Kali Linux Check**: Verifies `/etc/os-release` identifies Kali Linux (`ID=kali` / `ID_LIKE` containing `kali`). Non-Kali systems receive a clean message and exit `1` unless `--no-kali` is passed.
2. **Pre-Launch Exit Notice (Normal Terminal)**: Prints a concise V3 notice:
   ```text
   KALI FASTFETCH V3

   Real-Time Cybersecurity Workstation Monitor
   Press Q at any time to quit and return to your terminal.

   Initializing...
   ```
   Pressing `Q` or `Ctrl+C` during initialization cancels immediately and returns cleanly to the shell without entering the alternate screen.
3. **Normal View (Default)**: Enters the alternate screen and renders a horizontally and vertically centered composition combining:
   - **Neon-Only Animated Kali Logo**: Smooth Deep Violet → Dark Purple → Dark Indigo → Midnight Blue → Electric Blue → Cyan pulse without flashing or glitch effects.
   - **Fixed Digital Clock & Real-Time Cards**: Dedicated `HH:MM:SS` clock plus live **CPU**, **MEMORY (RAM)**, **GPU** (sysfs/DRM), **SWAP**, **STORAGE** (`statvfs` + disk I/O), and **NETWORK** (`B/s`, `KB/s`, `MB/s` RX/TX + dynamic interface status).
4. **Optional Animated View (`A` or `--animate`)**: Runs the progressive boot sequence and launches the full 3-pane Cyber Operations workstation (`TOPOLOGY`, live sparklines, hex/matrix stream, diagnostic feed).
5. **Discreet Status Footer & Independent Pause**: Shows `KALI FASTFETCH V3 · MONITORING/ANIM PAUSED · HH:MM:SS` and ultra-subtle dim hints (`a animated · space pause · r refresh · h help · q quit`). Pressing `Space` pauses visual animations only while live telemetry sampling continues independently.

---

## Performance & Terminal Restoration

- **Line-Diffed Compositing**: Only modified terminal rows are transmitted (`\033[{y+1};1H...\033[K`) in a single buffered write per frame.
- **No Blocking Subprocesses**: Live `/proc` probes run in microseconds while `libexec/fastfetch --format json` refreshes asynchronously in a background daemon thread.
- **Clean Restoration on Every Exit**: `try ... finally` and `SIGINT`/`SIGTERM`/`SIGHUP` handlers restore original `termios` attributes, SGR reset (`\033[0m`), cursor visibility (`\033[?25h`), and normal screen buffer (`\033[?1049l`).
- **Resize Adaptation (`SIGWINCH`)**: Dynamically reflows between 3-pane, 2-pane, stacked, and ultra-narrow layouts on terminal resize without clipping or overlap.

---

## Speed & Options

| Flag / Setting | Description |
|---|---|
| `--speed fast` | ~0.55× frame & boot pacing |
| `--speed normal` | 1.0× default pacing (~12 FPS) |
| `--speed slow` | ~1.45× deliberate pacing |
| `--no-boot` | Skips the boot sequence and enters the 3-pane TUI immediately |
| `--no-scan` | Disables the boot scan beam |
| `--static` | Renders the static V3 layout directly without entering the TUI |
