#!/usr/bin/env python3
"""Mission 022: render three publication-oriented videos through the real pipeline.

The recorded demonstrations are attached to real ideas on a throwaway database,
planned from their real scene timings, given three different treatments, and
rendered by ``draft.assemble`` with FFmpeg. The owner's database is never
touched.

    DATABASE_URL=postgresql://clipdesk@127.0.0.1:55432/clipdesk_m022 \
    /Users/mac/Desktop/products/clipdesk/.venv/bin/python \
        scripts/mission022_render_videos.py --footage docs/mission-022/evidence/footage \
        --out docs/mission-022/evidence/exports
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import sys
import uuid

import psycopg

ROOT = pathlib.Path(__file__).resolve().parents[1]
API = str(ROOT / "api")
if API not in sys.path:
    sys.path.insert(0, API)
sys.path.insert(0, str(ROOT / "shared"))
import importlib.util as _ilu  # noqa: E402

for _src, _name in ((ROOT / "shared" / "llm.py", "llm_shared"),
                    (ROOT / "shared" / "key_crypto.py", "key_crypto")):
    if _name not in sys.modules:
        _s = _ilu.spec_from_file_location(_name, _src)
        _m = _ilu.module_from_spec(_s)
        _s.loader.exec_module(_m)
        sys.modules[_name] = _m

from app import db, draft, storage  # noqa: E402

USER_ID = "00000000-0000-4000-8000-000000000001"
CHANNEL_ID = "00000000-0000-4000-8000-000000000003"

# Three different creative structures and treatments.
IDEAS = {
    "A-search-bar-that-judges-you": {
        "title": "The Search Bar That Judges You",
        "treatment": "entertaining_invention",
        "beats": [
            "I built a search bar that only answers polite people.",
            "Type a command without please.",
            "Watch the button stay gray.",
            "Add please and it works.",
        ],
    },
    "C-the-mouse-that-reads-your-mind": {
        "title": "The Mouse That Reads Your Mind",
        "treatment": "creative_challenge",
        "beats": [
            "This button dodges a slow cursor.",
            "Move slowly and it runs.",
            "Move fast and it gives up.",
            "That is the whole game.",
        ],
    },
    "D-excel-chart-that-eats-data": {
        "title": "The Chart That Eats Its Own Data",
        "treatment": "software_walkthrough",
        "beats": [
            "This chart deletes the data it is drawn from.",
            "Press run.",
            "Watch the bars shrink and the cells vanish.",
            "The sheet ends up empty.",
        ],
    },
}


def insert_idea(cur, key: str, spec: dict, source: pathlib.Path) -> str:
    idea_id = str(uuid.uuid4())
    recording_id = str(uuid.uuid4())
    suffix = source.suffix
    storage_key = f"recordings/{USER_ID}/mission022-{key}{suffix}"
    storage.put_file(storage_key, str(source))
    beats = [{"beat": f"Part {i + 1}", "role": "curiosity" if i == 0 else (
        "payoff" if i == len(spec["beats"]) - 1 else "setup"),
        "duration_seconds": 2, "narration": line, "visual": line}
        for i, line in enumerate(spec["beats"])]
    script = {"hook": spec["beats"][0], "payoff": spec["beats"][-1],
              "experiment_status": "PROPOSED_EXPERIMENT", "estimated_minutes": 1,
              "production_effort": "low", "narrative": beats,
              "thumbnail_concept": ""}
    concept = {"premise": spec["title"], "demonstration": spec["title"],
               "visible_result": spec["beats"][-1], "mechanism": spec["treatment"],
               "experiment_status": "PROPOSED_EXPERIMENT"}
    fingerprint = hashlib.sha256(f"{key}:{spec['title']}".encode()).hexdigest()
    cur.execute(
        "INSERT INTO video_ideas (id, fingerprint, title, angle, audience, why_now, hook, "
        "promise, platform, duration_seconds, language, production_effort, thumbnail_concept, "
        "alternative_titles, sources, editorial, rules_applied, claims, script, status, "
        "current_version, owner_id, channel_id, concept, checklist, recording_id, "
        "script_state, production_status) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'youtube_short',30,'en','low','','[]','[]','{}','[]',"
        "'[]',%s,'candidate',1,%s,%s,%s,'{}',NULL,'ready','idea')",
        (idea_id, fingerprint, spec["title"], spec["beats"][0], "curious viewers",
         spec["beats"][0], spec["beats"][0], spec["beats"][-1],
         json.dumps(script), USER_ID, CHANNEL_ID, json.dumps(concept)))
    cur.execute(
        "INSERT INTO studio_recordings (id, user_id, filename, storage_key, "
        "duration_seconds, width, height) VALUES (%s,%s,%s,%s,%s,%s,%s)",
        (recording_id, USER_ID, f"mission022-{key}{suffix}", storage_key,
         draft._duration(str(source)), 1920, 1080))
    cur.execute(
        "INSERT INTO idea_recordings (idea_id, recording_id, user_id, kind) "
        "VALUES (%s,%s,%s,'capture')", (idea_id, recording_id, USER_ID))
    cur.execute("UPDATE video_ideas SET recording_id = %s WHERE id = %s",
                (recording_id, idea_id))
    return idea_id


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--footage", default="docs/mission-022/evidence/footage")
    ap.add_argument("--out", default="docs/mission-022/evidence/exports")
    args = ap.parse_args()
    import os
    dsn = os.environ["DATABASE_URL"]
    footage = pathlib.Path(args.footage)
    out = pathlib.Path(args.out)

    rendered = {}
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            for key, spec in IDEAS.items():
                source = footage / f"{key}.mp4"
                idea_id = insert_idea(cur, key, spec, source)
                cur.execute(
                    "SELECT id, title, concept, script, recording_id FROM video_ideas WHERE id = %s",
                    (idea_id,))
                row = cur.fetchone()
                idea = {"id": str(row[0]), "title": row[1], "concept": row[2],
                        "script": row[3], "recording_id": row[4]}
                cur.execute(
                    "SELECT storage_key, duration_seconds FROM studio_recordings WHERE id = %s",
                    (idea["recording_id"],))
                rec_row = cur.fetchone()
                src = {"recording_id": str(idea["recording_id"]),
                       "filename": f"{key}.mp4",
                       "duration_seconds": float(rec_row[1] or 0)}
                plan = draft.plan_from_idea(idea, source=src)
                plan["idea_id"] = idea_id
                plan["title"] = spec["title"]
                plan["source"] = src
                plan.setdefault("treatment", {})
                plan["treatment"]["format"] = spec["treatment"]
                import tempfile
                with tempfile.TemporaryDirectory(prefix="m022r-") as tmp:
                    tmp = pathlib.Path(tmp)
                    local = tmp / "source.mp4"
                    storage.get_file(rec_row[0], str(local))
                    meta = draft.assemble(plan, str(local), str(tmp / "out"))
                    folder = out / key
                    folder.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(tmp / "out" / "draft.mp4", folder / "draft.mp4")
                    (folder / "metadata.json").write_text(
                        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
                rendered[key] = {"idea_id": idea_id, "folder": str(folder),
                                 "treatment": spec["treatment"],
                                 "duration": meta["duration_seconds"],
                                 "clips": len(plan["items"]),
                                 "captions": meta.get("caption_count"),
                                 "title": spec["title"]}
                print(f"[{key}] treatment={spec['treatment']} "
                      f"{meta['duration_seconds']}s clips={len(plan['items'])} "
                      f"captions={meta.get('caption_count')}", flush=True)
        conn.commit()
    (out / "summary.json").write_text(json.dumps(rendered, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
