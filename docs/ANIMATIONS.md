# Animation

Animation is opt-in: use `kalifastfetch --animate`. The sequence is finite, displays boot status messages, reveals the dragon line by line, prints the spaced KALI wordmark, then launches the ordinary Fastfetch profile.

Set `KALIFASTFETCH_SPEED=fast|normal|slow` to control the reveal delay. The default is normal. Animation is skipped for non-interactive stdout, `NO_COLOR`, and `TERM=dumb`. The renderer hides the cursor only during the reveal and restores it on exit or interruption.

The regular `kalifastfetch` command is static and lightweight.
