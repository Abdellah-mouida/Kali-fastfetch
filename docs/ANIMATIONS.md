# Animation & TUI Engine (Kali Fastfetch V3)

Kali Fastfetch V3 (`3.0.0`) runs a full-screen, continuously animated cybersecurity workstation TUI (`scripts/tui.py`) backed by non-blocking `/proc` & `/sys` telemetry (`scripts/telemetry.py`) and private `libexec/fastfetch` JSON probes.

---

## Launch & Boot Lifecycle

When invoked interactively with `fastfetch`:

1. **Pre-Launch Exit Notice (Normal Terminal)**: Prints a concise V3 notice:
   ```text
   KALI FASTFETCH V3

   Animated Cybersecurity Dashboard
   Press Q at any time to quit and return to your terminal.

   Initializing...
   ```
   Pressing `Q` or `Ctrl+C` during initialization cancels immediately and returns cleanly to the shell without entering the alternate screen.
2. **Brief Boot Sequence (Alternate Screen)**: Progressively illuminates the Kali Braille dragon in Deep Violet → Dark Purple → Dark Indigo → Midnight Blue → Electric Blue → Cyan, streams real detected hardware/network initialization lines, and sweeps a quick scan beam (`--no-boot` or `Space`/`Enter` skips straight to the live TUI).
3. **Continuous 3-Pane Workstation**:
   - **Kali Identity**: Vertically pulsing Braille dragon with subtle glow modulation.
   - **Cyber Operations**: Animated node topology with moving data packets, live CPU/RAM/RX-TX sparklines, scrolling hex/matrix telemetry, and rotating local diagnostic logs.
   - **Live System Intelligence**: Real Fastfetch + `/proc` telemetry updated without flicker.
4. **Discreet Status Footer**: Shows `KALI FASTFETCH V3 · LIVE/PAUSED · HH:MM:SS` and ultra-subtle dim hints (`q quit · n normal · space pause · h help`).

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
