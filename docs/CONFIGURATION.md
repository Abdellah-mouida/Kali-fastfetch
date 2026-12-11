# Configuration

- `config/config.jsonc`: full system profile.
- `config/config-compact.jsonc`: reduced module set and narrower keys.
- `config/themes/amoled.jsonc`: AMOLED/electric-blue palette example.
- `assets/kali-dragon.txt`: supplied full Braille/Unicode artwork.
- `assets/kali-wordmark.txt`: block KALI wordmark with additional inter-letter spacing.

The `.jsonc` files intentionally contain strict JSON without comments and can be checked with Python's standard JSON parser. Fastfetch collects device information dynamically; machine-specific values are not hardcoded. Local IP addresses are omitted from the default profile.
