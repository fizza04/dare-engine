#!/usr/bin/env python3
"""Mission 022: independent creative criticism of the three exports.

A vision model reviews sampled frames (1s, 3s, 5s, 7s) of each exported video
and returns timestamped findings. The review discloses that it used sampled
frames, not full playback.

    /Users/mac/Desktop/products/clipdesk/.venv/bin/python \
        scripts/mission022_video_critic.py --exports docs/mission-022/evidence/exports \
        --out docs/mission-022/evidence/review
"""
from __future__ import annotations

import argparse
import base64
import json
import pathlib
import re
import subprocess
import urllib.request

OLLAMA = "http://127.0.0.1:11434"
MODEL = "qwen2.5vl:7b"

SYSTEM = """You are an independent creative critic for short technology videos.
You are specific and honest. You separate what is shown from what is claimed.
You do not invent audience reactions. Answer with JSON only."""

USER = """Review this short technology video from four sampled frames at 1s, 3s,
5s and 7s (left to right).

Score 0-10: opening, entertainment, originality, visual_clarity, pacing,
on_screen_text, camera_motion, graphics, payoff, ending.

Then give timestamped findings: a list of {at, finding, severity} where severity
is "weak" or "strong". Point at real moments in the frames.

Return JSON:
{scores: {..}, findings: [{at, finding, severity}], overall: ".."}

Do not praise generically. Name the exact frame moment a finding refers to."""


def frames_strip(video: pathlib.Path, out: pathlib.Path) -> None:
    vf = "select='eq(n,30)+eq(n,90)+eq(n,150)+eq(n,210)',scale=480:-1,tile=4x1"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                    "-vf", vf, "-frames:v", "1", str(out)], check=True)


def ask(image: pathlib.Path) -> str:
    b64 = base64.b64encode(image.read_bytes()).decode()
    body = json.dumps({
        "model": MODEL, "system": SYSTEM, "prompt": USER,
        "images": [b64], "stream": False, "think": False,
        "options": {"num_predict": 3000, "temperature": 0.3},
    }).encode()
    req = urllib.request.Request(
        f"{OLLAMA}/api/generate", data=body, method="POST",
        headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=900).read()).get("response", "")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exports", default="docs/mission-022/evidence/exports")
    ap.add_argument("--out", default="docs/mission-022/evidence/review")
    args = ap.parse_args()
    exports = pathlib.Path(args.exports)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    results = {}
    for folder in sorted(p for p in exports.iterdir() if p.is_dir()):
        video = folder / "draft.mp4"
        if not video.is_file():
            continue
        strip = out / f"{folder.name}-strip.jpg"
        frames_strip(video, strip)
        raw = ask(strip)
        (out / f"{folder.name}-review.raw.txt").write_text(raw, encoding="utf-8")
        match = re.search(r"\{.*\}", raw, re.S)
        value = json.loads(match.group(0)) if match else {"raw": raw}
        value["method"] = "sampled frames at 1s/3s/5s/7s; no full playback or audio analysis"
        value["model"] = MODEL
        results[folder.name] = value
        print(f"=== {folder.name} ===")
        print(json.dumps(value.get("scores", {}), ensure_ascii=False))
        for f in value.get("findings", []):
            print(f"  [{f.get('at')}] {f.get('severity')}: {f.get('finding')}")
    (out / "video-critic.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
