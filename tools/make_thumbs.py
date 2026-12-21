"""Capture a cover thumbnail (slide 1) for every deck in the catalog.

Needs the site served locally (python -m http.server 8765 --directory website)
and Google Chrome or Microsoft Edge installed.

Usage:  python website/tools/make_thumbs.py [--only slug1,slug2] [--force]
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
THUMBS = os.path.join(ROOT, "insights", "thumbs")
BASE = "http://127.0.0.1:8765"
BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def catalog():
    js = open(os.path.join(ROOT, "insights", "catalog.js"), encoding="utf-8").read()
    return json.loads(re.search(r"window\.CATALOG = (\[.*\]);", js, re.S).group(1))


def looks_valid(path):
    """A real cover has varied pixels; an error or blank page is nearly flat."""
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return True
    im = Image.open(path).convert("L").resize((90, 112))
    return ImageStat.Stat(im).stddev[0] > 8


def shoot(browser, slug, tries=3):
    for _ in range(tries):
        slug, status = shoot_once(browser, slug)
        if status == "ok":
            return slug, status
    return slug, status


def shoot_once(browser, slug):
    png = os.path.join(THUMBS, slug + ".png")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as prof:
        try:
            subprocess.run([
                browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
                "--no-first-run", "--user-data-dir=" + prof, "--force-device-scale-factor=1.5",
                "--window-size=540,675", "--virtual-time-budget=6000",
                "--screenshot=" + png, f"{BASE}/read.html?d={slug}&thumb=1",
            ], capture_output=True, timeout=90)
        except subprocess.TimeoutExpired:
            pass  # the screenshot is often written before the browser hangs on exit
    if not os.path.exists(png):
        return slug, "FAILED"
    if not looks_valid(png):
        os.remove(png)
        return slug, "BAD"
    try:
        from PIL import Image
        im = Image.open(png).convert("RGB")
        im.save(os.path.join(THUMBS, slug + ".jpg"), quality=82, optimize=True, progressive=True)
        os.remove(png)
    except ImportError:
        os.replace(png, os.path.join(THUMBS, slug + ".jpg"))  # browsers sniff the PNG fine
    return slug, "ok"


def main():
    browser = next((b for b in BROWSERS if os.path.exists(b)), None)
    if not browser:
        sys.exit("Chrome or Edge not found")
    os.makedirs(THUMBS, exist_ok=True)
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    todo = [d["slug"] for d in catalog()
            if (only is None or d["slug"] in only)
            and ("--force" in sys.argv or only or not os.path.exists(os.path.join(THUMBS, d["slug"] + ".jpg")))]
    print(f"Capturing {len(todo)} thumbnails with {os.path.basename(browser)}")
    with cf.ThreadPoolExecutor(max_workers=2) as ex:
        for slug, status in ex.map(lambda s: shoot(browser, s), todo):
            print(f"  {status:6} {slug}")


if __name__ == "__main__":
    main()
