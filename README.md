# auto-loop

macOS GUI auto-navigator for the PageFly admin app. Drives the **real keyboard**
(and optionally mouse) via CoreGraphics events, so Chrome receives genuine
`isTrusted` input — no browser automation, no `navigator.webdriver`, nothing
injected into the page. Shopify's bot detection has no signal to read. Timing is
jittered so the cadence doesn't look robotic (fixed-interval is the usual tell).

Default flow navigates by **URL** (`⌘L` → type → Enter), which is rock-solid:
no screenshots, no DPR issues, no dependence on the sidebar (which collapses on
its own). One cycle: **Pages → app → Sections → app**, then idle 30–120s, repeat.

## Setup

```bash
cd tools/auto-loop
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### macOS permission (required — the script silently no-ops without it)

System Settings → Privacy & Security → **Accessibility** → add your terminal app
(Terminal / iTerm) → enable. Quit and reopen the terminal afterwards.

> Screen Recording permission is only needed for the optional image-click mode
> (see bottom). The default URL flow doesn't need it.

## Run

1. Open **Chrome**, log into Shopify admin, open the PageFly app once (so the
   session is live). Leave that tab focused.
2. Start the loop:

   ```bash
   python3 auto_loop.py            # loop forever (Ctrl-C to stop)
   python3 auto_loop.py --once     # single cycle
   python3 auto_loop.py --times 15 # 15 cycles then exit
   ```

3. A **5-second countdown** prints — click the Chrome window so it's focused.
   The script then types each URL into the address bar and hits Enter on a
   jittered cadence.

**Abort any time:** `Ctrl-C` (let it land between steps), or slam the mouse into
a screen corner (pyautogui failsafe).

## Customising the flow — `steps.json`

```json
{
  "base_url": "https://admin.shopify.com/store/page-fly-dev-420/apps/pagefly",
  "cycle_wait": [30, 120],
  "steps": [
    { "name": "Open Pages",    "goto": "/pages",    "wait_after": [4, 8] },
    { "name": "Back to app",   "goto": "",          "wait_after": [4, 8] }
  ]
}
```

- `goto` is appended to `base_url`. `""` = the app home. Add any path you want.
- `wait_after` = random seconds to wait after that step (let the page settle).
- `cycle_wait` = random idle between full cycles. **Keep the low end ≥ 30s** —
  that jitter is what keeps the pattern from looking automated.

## Optional: click-by-image mode

If you ever need to click something that has no URL, a step can use an image
crop instead of `goto`:

```json
{ "name": "Click Save", "image": "save.png", "confidence": 0.85, "wait_after": [2, 5] }
```

Put the PNG in `images/`, then `python3 auto_loop.py --check` verifies it's
findable on screen. This mode needs `opencv-python` (already in requirements)
and **Screen Recording** permission. Note: image matching is sensitive to
resolution / zoom / theme, so crops must be captured on the machine that runs
the loop. The URL flow above avoids all of that — prefer it.
