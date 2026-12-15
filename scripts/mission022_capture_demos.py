#!/usr/bin/env python3
"""Mission 022: record three real demonstrations as screen footage.

Each selected demonstration is opened in a real browser and driven through its
actual control while Playwright records. The footage is converted to h264/aac
with FFmpeg. This is engineering demonstration footage, never owner footage.

    /Users/mac/Desktop/products/clipdesk/.venv/bin/python \
        scripts/mission022_capture_demos.py --demos docs/mission-022/evidence/demos \
        --out docs/mission-022/evidence/footage
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess

WIDTH, HEIGHT, FPS = 1920, 1080, 30

# How to drive each demonstration through its real control.
DRIVE = {
    "A-search-bar-that-judges-you": """
const f = document.querySelector('input[type=text]');
if (f) f.value = 'please show me the result';
const b = document.querySelector('#clipdesk-control') || document.querySelector('button');
if (b) b.click();
""",
    "C-the-mouse-that-reads-your-mind": """
const area = document.getElementById('game-area') || document.body;
const r = area.getBoundingClientRect();
const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
await new Promise(res => {
  let t = 0;
  const slow = () => {
    if (t++ > 30) return res();
    const x = cx - 200 + t * 3, y = cy - 120 + t * 2;
    area.dispatchEvent(new MouseEvent('mousemove', {clientX: x, clientY: y, bubbles: true}));
    setTimeout(slow, 60);
  };
  slow();
});
""",
    "D-excel-chart-that-eats-data": """
const b = document.querySelector('#clipdesk-control') || document.querySelector('button');
if (b) b.click();
""",
}


def record(page_path: pathlib.Path, out_webm: pathlib.Path, script: str, seconds: float) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": WIDTH, "height": HEIGHT},
                                      device_scale_factor=1,
                                      record_video_dir=str(out_webm.parent),
                                      record_video_size={"width": WIDTH, "height": HEIGHT})
        page = context.new_page()
        page.goto(page_path.as_uri(), wait_until="load")
        page.wait_for_timeout(900)
        if script:
            page.evaluate(f"(async () => {{ {script} }})()")
        page.wait_for_timeout(int(seconds * 1000))
        context.close()
        browser.close()
    produced = sorted(out_webm.parent.glob("*.webm"), key=lambda x: x.stat().st_mtime)
    if not produced:
        raise SystemExit(f"no video produced for {page_path.name}")
    shutil.move(str(produced[-1]), str(out_webm))


def to_mp4(webm: pathlib.Path, mp4: pathlib.Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm),
                    "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                    "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264",
                    "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", str(mp4)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--demos", default="docs/mission-022/evidence/demos")
    ap.add_argument("--out", default="docs/mission-022/evidence/footage")
    args = ap.parse_args()
    demos = pathlib.Path(args.demos).resolve()
    out = pathlib.Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)

    for key, script in DRIVE.items():
        html = demos / f"{key}.html"
        if not html.is_file():
            raise SystemExit(f"missing {html}")
        webm = out / f"{key}.webm"
        mp4 = out / f"{key}.mp4"
        record(html, webm, script, 7.0)
        to_mp4(webm, mp4)
        webm.unlink(missing_ok=True)
        duration = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(mp4)],
            check=True, capture_output=True, text=True).stdout.strip()
        print(f"[{key}] {mp4.name} {duration}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
