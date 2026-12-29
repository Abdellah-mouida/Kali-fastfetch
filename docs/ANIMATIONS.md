# Animation Engine

KaliFastfetch separates animation rendering (`scripts/animation.sh`) from Fastfetch's telemetry collection (`scripts/system-info.sh`), ensuring system metrics stay 100% accurate while startup visuals run smoothly in standard terminals such as GNOME Terminal.

---

## Startup Sequence

When invoked with `kalifastfetch --animate` (or `KFF_ANIMATE=true`):

1. **Wordmark Reveal**: Centers the spaced `K A L I` block wordmark and sweeps a cyan-white-violet highlight across each glyph while typing the subtitle underneath.
2. **Dynamic Boot Diagnostics**: Prints `[BOOT]` and `[OK]` status lines reporting real terminal dimensions, detected color depth, loaded dragon asset variant, OS/kernel telemetry, and active animation settings alongside an animated progress bar.
3. **Dragon Matrix Reveal**: Progressively illuminates either the full 88×33 Braille dragon or the 53×20 compact variant (based on terminal dimensions) from dark AMOLED indigo into the 6-stop Deep Violet → Dark Purple → Dark Indigo → Midnight Blue → Electric Blue → Cyan depth gradient.
4. **Cyber Scanline Beam**: Sweeps a 3-row luminous beam (`#E6F1FF` core, `#00D7FF` halo, `#A78BFA` trailing decay) vertically across the dragon, concluding with `SYSTEM PROFILE LOADED`.
5. **Fastfetch Transition**: Cleanly exits the alternate screen buffer and runs Fastfetch so the final terminal output remains persistent and scrollable.

---

## Terminal Safety & Fallbacks

- **Finite by default**: Animations complete and hand off to Fastfetch automatically—they never loop endlessly.
- **Clean interruption (`Ctrl+C`)**: Traps `INT`, `TERM`, `HUP`, and `EXIT` to restore alternate screen (`\033[?1049l`), cursor visibility (`\033[?25h`), color reset (`\033[0m`), and `stty` echo state.
- **No flicker & low CPU**: Buffered single-write frame updates inside `python3` (when available) or single-pass `awk` fallback.
- **Non-interactive & accessibility fallbacks**: Non-TTY pipes, `TERM=dumb`, and `NO_COLOR=1` automatically bypass animations and render clean static output.

---

## Speed & Options

| Flag / Setting | Description |
|---|---|
| `--speed fast` | ~0.55× frame delay (snappy) |
| `--speed normal` | 1.0× default pacing |
| `--speed slow` | ~1.55× deliberate showcase pacing |
| `--no-boot` | Skips the `[BOOT]` / `[OK]` check sequence |
| `--no-scan` | Skips the vertical scanline sweep across the dragon |
