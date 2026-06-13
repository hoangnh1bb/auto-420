#!/usr/bin/env python3
"""
macOS GUI auto-loop for the PageFly admin app.

Drives the real mouse via CoreGraphics events (isTrusted clicks, no browser
automation, nothing injected into the page). Locates buttons by image match
against reference crops, so it survives small window moves. Jittered cadence
so the timing doesn't look robotic.

Run:  python3 auto_loop.py            # loop forever
      python3 auto_loop.py --once     # one cycle then exit
      python3 auto_loop.py --times 20 # 20 cycles then exit
      python3 auto_loop.py --check    # verify each crop is findable on screen now

Abort: Ctrl-C, or slam the mouse into any screen corner (pyautogui failsafe).
"""
import argparse
import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import pyautogui
except ImportError:
    sys.exit("pyautogui not installed. Run: pip install -r requirements.txt")

try:
    import cv2  # noqa: F401  -- enables confidence= fuzzy matching
    HAS_CV = True
except ImportError:
    HAS_CV = False

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.0

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "images"
COUNT_FILE = ROOT / "count.json"


def log(msg: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def screen_scale() -> float:
    """Retina screenshots are 2x logical points; click coords use logical points.
    Only needed for image-click mode. Returns 1.0 if the screen can't be read."""
    try:
        sw, _ = pyautogui.size()
        shot = pyautogui.screenshot()
        return shot.width / sw if sw else 1.0
    except Exception:
        log("  ! cannot read screen (grant Screen Recording for image mode); assuming scale 1.0")
        return 1.0


def locate(path: Path, confidence: float):
    if not path.exists():
        log(f"  ! missing reference image: {path.name}")
        return None
    try:
        kwargs = {"confidence": confidence} if HAS_CV else {}
        return pyautogui.locateCenterOnScreen(str(path), **kwargs)
    except Exception as e:  # ImageNotFoundException name varies across versions
        if "ImageNotFound" in type(e).__name__ or "could not" in str(e).lower():
            return None
        log(f"  ! locate error for {path.name}: {e}")
        return None


def jitter_sleep(rng) -> float:
    t = random.uniform(rng[0], rng[1])
    time.sleep(t)
    return t


def human_click(point, scale: float) -> None:
    x, y = point.x / scale, point.y / scale
    pyautogui.moveTo(
        x + random.randint(-3, 3),
        y + random.randint(-3, 3),
        duration=random.uniform(0.3, 0.9),
    )
    pyautogui.click()


def human_scroll(down: int, up: int) -> None:
    """Move cursor over the page, scroll down a bit, pause, scroll back up."""
    w, h = pyautogui.size()
    pyautogui.moveTo(w // 2, h // 2, duration=random.uniform(0.3, 0.6))
    for _ in range(down):
        pyautogui.scroll(-4)
        time.sleep(random.uniform(0.2, 0.5))
    time.sleep(random.uniform(0.4, 0.9))
    for _ in range(up):
        pyautogui.scroll(4)
        time.sleep(random.uniform(0.2, 0.5))


def bump_count() -> int:
    """Persistent all-time cycle counter across runs."""
    data = {"total_cycles": 0}
    if COUNT_FILE.exists():
        try:
            data = json.loads(COUNT_FILE.read_text())
        except Exception:
            pass
    data["total_cycles"] = data.get("total_cycles", 0) + 1
    COUNT_FILE.write_text(json.dumps(data))
    return data["total_cycles"]


def goto_url(url: str) -> None:
    """Navigate Chrome by keyboard: focus address bar, type URL, Enter."""
    pyautogui.hotkey("command", "l")  # selects the current URL
    time.sleep(0.4)
    pyautogui.write(url, interval=0.01)
    time.sleep(0.2)
    pyautogui.press("enter")


def run_step(step: dict, scale: float, base_url: str) -> bool:
    name = step.get("name") or step.get("goto") or step.get("image", "?")
    if "goto" in step:
        goto_url(base_url + step["goto"])
    elif "image" in step:
        point = locate(IMAGES / step["image"], step.get("confidence", 0.85))
        if point is None:
            reason = "optional, skipping" if step.get("optional") else "NOT FOUND, skipping"
            log(f"  - {name}: {reason}")
            return False
        human_click(point, scale)

    sc = step.get("scroll")
    if sc:
        down, up = (5, 5) if sc is True else (sc.get("down", 5), sc.get("up", 5))
        human_scroll(down, up)

    waited = jitter_sleep(step.get("wait_after", [4, 8]))
    log(f"  → {name} (waited {waited:.1f}s)")
    return True


def check_images(steps: list, scale: float) -> None:
    imgs = [s for s in steps if "image" in s]
    if not imgs:
        log("  (no image steps — this flow uses keyboard URL navigation, no crops needed)")
        return
    seen = set()
    for step in imgs:
        img = step["image"]
        if img in seen:
            continue
        seen.add(img)
        point = locate(IMAGES / img, step.get("confidence", 0.85))
        if point:
            log(f"  ✓ {img} found at ({point.x / scale:.0f}, {point.y / scale:.0f})")
        else:
            log(f"  ✗ {img} NOT found on current screen")


def main() -> None:
    ap = argparse.ArgumentParser(description="macOS auto-loop GUI clicker")
    ap.add_argument("--config", default=str(ROOT / "steps.json"))
    ap.add_argument("--times", type=int, default=0, help="cycles to run; 0 = forever")
    ap.add_argument("--once", action="store_true", help="run one cycle then exit")
    ap.add_argument("--check", action="store_true", help="locate every crop on screen, then exit")
    args = ap.parse_args()

    with open(args.config) as f:
        cfg = json.load(f)
    steps = cfg["steps"]
    cycle_wait = cfg.get("cycle_wait", [30, 120])
    base_url = cfg.get("base_url", "")

    if not HAS_CV:
        log("opencv-python not installed -> exact-match only (no confidence=). "
            "Install it for robust matching: pip install opencv-python")

    needs_screen = args.check or any("image" in s for s in steps)
    scale = screen_scale() if needs_screen else 1.0
    if needs_screen:
        log(f"screen scale = {scale:g} ({'Retina' if scale > 1 else 'standard'})")

    log("switch to Chrome now -- starting in 5s. Slam mouse to a corner to abort.")
    time.sleep(5)

    if args.check:
        log("--- checking reference crops on current screen ---")
        check_images(steps, scale)
        return

    log(f"loaded {len(steps)} steps from {Path(args.config).name}")
    target = 1 if args.once else args.times
    n = 0
    try:
        while True:
            n += 1
            log(f"--- cycle {n}{f'/{target}' if target else ''} ---")
            for step in steps:
                run_step(step, scale, base_url)
            total = bump_count()
            log(f"cycle {n} done — all-time total: {total}")
            if target and n >= target:
                break
            waited = jitter_sleep(cycle_wait)
            log(f"idling {waited:.0f}s before next")
    except KeyboardInterrupt:
        log("stopped by user")
    log(f"finished after {n} cycle(s) this run")


if __name__ == "__main__":
    main()
