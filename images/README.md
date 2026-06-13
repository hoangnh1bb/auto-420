# Reference crops (optional)

The default flow in `steps.json` navigates by **URL** and needs **no crops** —
this folder can stay empty.

Only used for the optional **click-by-image** mode (a step with `"image": "x.png"`
instead of `"goto"`). If you use that mode:

1. Capture a tight crop of the button with **⌘⇧4** (just the icon + label, minimal
   background — loose crops with empty background fail to match).
2. Save it here with the filename referenced in `steps.json`.
3. Validate: `python3 auto_loop.py --check` → must report `✓ found`.

Crops are resolution / zoom / theme sensitive, so capture them on the machine
that runs the loop. Re-capture if you change Chrome zoom, window size, or theme.
