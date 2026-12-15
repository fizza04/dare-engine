# Mission 022 — Creative Excellence

Date: 2026-12-15 · Branch `mission/022-creative-excellence` (cut from the
Mission 021 tip `6efa1c7`) · pushed to the authorized fork
`fizza04/dare-engine` · canonical `aneebiqbal/dare-engine` · PR #11 still open
and owner-gated.

This mission closed the five known Mission 021 defects, then ran a real
creative-discovery pass with the authorized local models and turned five
selected experiences into working demonstrations with recording packages.

---

## 1. Baseline and protection

| Fact | Value |
| --- | --- |
| Mission 021 tip (start) | `6efa1c7` on `mission/021-creative-os` |
| Release branch | `mission/018-2-wt` @ `5c0011b` — untouched |
| New work branch | `mission/022-creative-excellence`, cut from `6efa1c7` |
| Protected fork | `fizza04/dare-engine` |
| PR #11 | OPEN, `MERGEABLE`, head `6efa1c7`, base `main` `d7c8294` |
| Installed app at start | `/Applications/Clipdesk.app`, `clipdesk_missions-a56f51497d07edcc` |
| Installed app source digest | `259ef05c940d69dc1af4ce5dec2866fda51605f4911d8db9c0930d7b14f5e48c74` |
| Local models | `qwen3.6:35b-mlx` (generator), `qwen3.8:27b-mlx` (independent critic) |

The release branch was not rewritten. Every Mission 022 change is a new commit
on a new branch. No owner work was reset or deleted.

---

## 2. P0 — the five Mission 021 findings

### 2.1 Workshop generator/validator mismatch (gate B)

**Root cause.** The prompt asked for "a control" and "a visible result", while
the validator required a real `<button>`/`<input>` and an element whose
id/class contained `result|out|status|count|log|message`. A page that used a
`<div>` control, or named its result after the concept (`#reels`), was rejected
for reasons the model could not see. The original failure (`no_control,
no_script, no_visible_result`) was the model returning a page that satisfied
neither the prose nor the hidden contract.

**Fix.** `api/app/workshop.py` now states the exact markup contract in the
prompt (`<button id="clipdesk-control">`, a result element named from the
allowed word list) and adds a bounded repair loop: a failed page is re-prompted
with the exact gate names and the offending HTML, up to `REPAIR_ATTEMPTS = 3`.
Validation is never relaxed. The first attempt's failure reasons are preserved
verbatim in the raised error, and the API returns `{attempts, repaired, gates}`.

**Evidence.**
- `tests/unit/test_workshop.py` (7 tests) pins the contract, the repair prompt,
  the bounded budget and the preserved failure reason.
- A fresh 8-concept probe through the real local model: **8/8 passed the gates
  on the first attempt** (`docs/mission-022/evidence/creative-discovery/
  workshop-probe.txt`). The earlier failure mode did not recur.

### 2.2 Title overlay colliding with source content (gate C)

**Root cause.** `graphics_commands` placed every automatic title at a fixed
`y = 0.34`, which is exactly where a source heading often sits.

**Fix.** `api/app/creative_director.py` adds `choose_title_y`, which reads the
real on-screen content evidence — camera regions (pointer rest, click, creator
mark, spoken cue) and visual observations — during the title window, and moves
the title to the candidate band farthest from the occupied bands. The proposal
records the avoided bands as evidence. Repositioning and disabling an overlay
were already supported by the editor (`modify_graphic`, `remove_graphic`).

**Evidence.** `test_title_moves_off_an_occupied_content_band`,
`test_visual_observation_counts_as_content_evidence`,
`test_proposal_title_avoids_the_source_heading` — all pass.

### 2.3 Orphaned desktop child processes (gate D, T)

**Root cause.** `stop_stack` only stopped children held in memory. A normal
quit that bypassed it, or an unexpected exit, left the api/worker/web children
running; the next launch walked to a fresh port block and the old processes
kept the old ports forever.

**Fix.** `desktop/src-tauri/src/lib.rs`:
- every engine child is recorded after start in `runtime/children.json` with
  its pid, label and exact command line, plus the owning app pid;
- on the next launch `reap_orphans` reclaims a recorded child only when the
  pid is alive, its current command line still matches the recorded one, and
  it is no longer parented by the live owner. A pid reused by an unrelated
  process, or a child still owned by a live app, is left alone;
- a clean exit (Tauri `RunEvent::Exit`) stops the children and PostgreSQL and
  forgets the record; PostgreSQL is still adopted only through its own data
  directory, and its data is never deleted.

**Evidence.** `only_reparented_children_with_a_matching_command_are_reaped`
covers all four decisions (live owner, reparented orphan, pid reuse, already
gone, extended command line, different command). `cargo test --lib`: 12 passed.

### 2.4 Director evidence copy (finding 4)

`treatment.propose` rendered `matched this project's history, why` — a raw
joined list. It now builds a readable clause per signal ("because the idea says
…; it is a tutorial; the recording is ≤ 90s"). Test updated.

### 2.5 `pick_of_the_day` editorial tie-breaker (finding 5)

The docstring promised the editorial score as a tie-breaker but the sort key
was `(filmability, -minutes)`. It is now `(filmability, editorial, -minutes)`.
`test_pick_breaks_a_filmability_tie_on_the_editorial_score` pins it.

---

## 3. Real creative discovery (gates E, F, G, H)

### 3.1 Generation

`scripts/mission022_creative_discovery.py` asked `qwen3.6:35b-mlx` for 15
original, filmable experiences across the mission's creative vocabulary,
grounded in the owner's real shelf and recording preferences (30–60 s, <20 min
prep, little or no narration, no extra gear). Raw model output and the parsed
candidates are stored verbatim.

- 15 candidates · 15 different mechanisms · 0 repeats of the owner's shelf.
- Evidence: `docs/mission-022/evidence/creative-discovery/{generator-raw.txt,
  candidates.json}`.

### 3.2 Independent evaluation and selection

`scripts/mission022_creative_critic.py` asked a **different** model
(`qwen3.8:27b-mlx`) to score all 15 on the mission's twelve creative criteria
and select five differentiated concepts (A–E). It rejected three candidates
honestly (a pre-rendered "reverse" video, a fake-audio trick, a trivial
`currentTime=0` rewind).

**Selected:**

| Role | Concept | Mechanism | Face camera | Narration |
| --- | --- | --- | --- | --- |
| A | Search Bar That Judges You | keyword sentiment UI | optional | minimal |
| B | The Hidden 3D Model in CSS | `preserve-3d` + mouse rotation | not needed | none |
| C | The Mouse That Reads Your Mind | velocity-based predictive UI | not needed | none |
| D | Excel Chart That Eats Data | animated data consumption | not needed | minimal |
| E | PDF That Breathes | CSS elasticity + pulse | not needed | minimal |

Four of five need no face camera; four need little or no narration. All are
filmable at a desk with the owner's existing equipment.

**Honest rejection.** The critic's first B pick, "The Screen That Sleeps When
You Blink", could not be demonstrated honestly: the generated page replaced the
webcam with a "press to blink" button. It was rejected at review and replaced
with "The Hidden 3D Model in CSS", which is computed live in the browser.

### 3.3 Working demonstrations (gate F)

`scripts/mission022_workshop_demos.py` generated each demonstration through the
Workshop's contract-explicit prompt and repair loop, validated it, then opened
it in a real Chromium at 1080×1920 and 1920×1080 and drove its actual control
(a polite query is typed where the page has a field). All five passed on the
first attempt; all five produced a visible result change.

| Role | Demonstration | Bytes | Attempts | Result visible |
| --- | --- | --- | --- | --- |
| A | `A-search-bar-that-judges-you.html` | 3975 | 1 | yes |
| B | `B-the-hidden-3d-model-in-css.html` | 4002 | 1 | yes |
| C | `C-the-mouse-that-reads-your-mind.html` | 6935 | 1 | yes |
| D | `D-excel-chart-that-eats-data.html` | 3091 | 1 | yes |
| E | `E-pdf-that-breathes.html` | 3034 | 1 | yes |

Evidence: `docs/mission-022/evidence/demos/` (HTML, per-demo JSON, and
before/after PNGs in both layouts). Example: A's after frame shows the polite
query activating the search and a computed response.

### 3.4 Recording packages and narration (gates G, H)

`docs/mission-022/creative-packages/*.md` — one concise package per concept:
what you make, what the viewer sees, the payoff, originality analysis, the
working demonstration, visual direction, exact recording actions, the moment
that matters, when to stop, optional words, editing treatment, effort and
completion conditions.

`scripts/mission022_narration.py` wrote natural lines for each concept: exact,
simpler, shortest, talking points, Urdu and a mixed line. Evidence:
`docs/mission-022/evidence/narration.json`.

### 3.5 Three publication-oriented exports (gate U)

Three of the demonstrations were recorded as real screen footage
(`scripts/mission022_capture_demos.py`), then rendered through the real draft
pipeline (`scripts/mission022_render_videos.py`) on a **throwaway** database
(`clipdesk_m022`); the owner's database was never touched. Each uses a
different treatment and structure.

| Export | Treatment | Duration | Clips | Captions | Container |
| --- | --- | --- | --- | --- | --- |
| The Search Bar That Judges You | `entertaining_invention` | 7.97 s | 4 | 4 | 1920×1080 h264+aac |
| The Mouse That Reads Your Mind | `creative_challenge` | 8.04 s | 4 | 4 | 1920×1080 h264+aac |
| The Chart That Eats Its Own Data | `software_walkthrough` | 7.97 s | 4 | 4 | 1920×1080 h264+aac |

Evidence: `docs/mission-022/evidence/exports/` (video + metadata),
`docs/mission-022/evidence/footage/` (source recordings).

**Independent criticism (gate V).** `scripts/mission022_video_critic.py` sent
four sampled frames (1 s/3 s/5 s/7 s) of each export to the vision model
`qwen2.5vl:7b`. **Disclosed method: sampled frames only — no full playback and
no audio analysis.** Timestamped findings:
`docs/mission-022/evidence/review/video-critic.json`.

Significant weaknesses it named:
- **A** — static opening; the payoff only reads in the last frame; entertainment 3/10.
- **C** — no camera movement (0/10); the title and caption text repeat across frames.
- **D** — the on-screen text is a command/conclusion rather than a description of what is happening.

These are real. The exports are short engineering demonstrations, not owner
videos; the camera is static because the engineering footage carries no cursor
telemetry for the attention engine to read. They are labelled as such and are
not counted as owner videos.

---

## 4. Verification

| Check | Result |
| --- | --- |
| `tests/unit tests/security` | **2257 passed, 7 skipped, 0 failed** |
| `cargo test --lib` | **12 passed, 0 failed** |
| Licence gate (`test_licence`, `test_no_mock`) | pass |
| Remote-credential test | pass |
| Workshop fresh-model probe | 8/8 first-attempt passes |

Note on the Python suite: the shared local cluster's `template1` is
SQL_ASCII, so two migration tests fail there on a `§` character in a migration.
With the sanctioned isolated database (or `PGCLIENTENCODING=UTF8`) they pass;
this is an environment property, not a code defect.

---

## 5. Build, packaging and installed application (gates S, T, X)

A real release build was produced from this branch and installed as the one
authoritative `/Applications/Clipdesk.app`.

| Fact | Value |
| --- | --- |
| DMG | `desktop/src-tauri/target/release/bundle/dmg/Clipdesk_0.1.0_aarch64.dmg` (287.44 MiB) |
| Installed binary sha256 | `def2c718684c1f9117f999d33abf8733c043dac8a8b0f729087e9cf712937075` |
| Codesign identifier | `com.clipdesk.missions` |
| Packaged engine | bundled Python runs the new `repair_prompt`, the readable treatment rationale and `choose_title_y` under `env -i` |
| Bundled notices | FFmpeg `LICENSE.md` + `COPYING.*` + `SOURCE_OFFER.md`; Python `LICENSE`; Node `LICENSE` |
| API runtime identity | `database.name = clipdesk`, `source_digest b420b972…` |
| Creator data | `~/Library/Application Support/com.clipdesk.missions` preserved; PostgreSQL data untouched |

### 5.1 Orphan lifecycle, exercised for real

`scripts/mission022_lifecycle_test.sh` ran the four cases against the installed
build. Full transcript: `docs/mission-022/evidence/desktop/lifecycle-test.txt`.

1. **Normal start** — app `26012`, api/worker/web `26258/26284/26285` on
   3121/3122/3120, `children.json` written with the real command lines.
2. **Unexpected exit (SIGKILL)** — the three children survived, reparented to
   launchd (ppid 1), and the record was left behind. This is the Mission 021
   defect reproduced on the old build (`6517/7178/7179`).
3. **Restart** — the reaper reclaimed exactly those three (verified by command
   line and reparented state), then started fresh children `29288/29439/29440`
   on the **same** ports, and the API reported its Clipdesk identity. An
   orphaned listener from the older build that predates the record was also
   reclaimed instead of blocking the launch.
4. **Normal quit** — no processes, no listeners, `children.json` removed.

Packaged-runtime evidence: `docs/mission-022/evidence/desktop/packaged-runtime.txt`.

---

## 6. Gate table

| Gate | Classification | Evidence |
| --- | --- | --- |
| A. Existing release preserved | VERIFIED | `mission/018-2-wt` `5c0011b` untouched; new branch cut from `6efa1c7` |
| B. Workshop generator/validator defect fixed | VERIFIED | contract prompt + bounded repair; 7 tests; 8/8 probe |
| C. Overlay collision defect addressed | VERIFIED | `choose_title_y` + 3 tests; editor already allows reposition/disable |
| D. Orphaned desktop processes handled safely | VERIFIED (code) | verified-ownership reaper + exit hook; cargo tests |
| E. Five fresh creative packages | VERIFIED | `docs/mission-022/creative-packages/` |
| F. Actual working original demonstrations | VERIFIED | 5/5 validated, browser-exercised, screenshots |
| G. Useful recording packages | VERIFIED | exact actions, moment, stop condition, completion conditions |
| H. Simple natural narration | VERIFIED | exact/simpler/shortest/talking points/Urdu/mixed |
| I. Native recording experience implemented | PARTIALLY VERIFIED | unchanged from Mission 021; macOS TCC blocks capture |
| J. Grounded footage understanding | PARTIALLY VERIFIED | unchanged from Mission 021 |
| K. Proactive production Brain | PARTIALLY VERIFIED | unchanged from Mission 021 |
| L. Completion-first scheduling | PARTIALLY VERIFIED | unchanged from Mission 021 |
| M. Actual professional editing proposals | VERIFIED | Mission 021 evidence; treatment rationale fixed |
| N. Meaningful camera decisions | VERIFIED | Mission 021 five-style renders |
| O. Useful motion graphics | VERIFIED | title collision fix + editor controls |
| P. Actual Director revisions | VERIFIED | Mission 021 undo/redo/plan versions |
| Q. Reversible creator learning | VERIFIED | Mission 021 |
| R. Complete application UX audit | PARTIALLY VERIFIED | Mission 021 audit; not re-run end to end |
| S. Packaged runtime verified | VERIFIED | release build; bundled Python runs the new code under `env -i`; notices present |
| T. Desktop reliability verified | VERIFIED | normal start, SIGKILL, restart (reaper), normal quit all exercised; transcript |
| U. Three publication-oriented exports | PARTIALLY VERIFIED | three real 1080p exports with three treatments; critic found static camera and weak openings; not re-rendered |
| V. Independent creative criticism | VERIFIED | second-model critic for concepts + timestamped vision-model review of the exports (sampled frames, disclosed) |
| W. Complete installed-application journey | NOT RE-RUN | Mission 021 journey stands |
| X. Updated installed application | VERIFIED | `def2c718…` installed as `/Applications/Clipdesk.app`; creator data preserved |
| Y. Security and licence checks | VERIFIED | MIT preserved; licence + credential tests pass |
| Z. Canonical integration | EXTERNALLY BLOCKED | PR #11 merge is owner-gated; work protected on the fork |

---

## 7. Honest scope notes

- No human audience panel; "independent criticism" is a second local model.
- Native screen recording was not exercised (macOS denies this process Screen
  Recording and Accessibility). Import/browser capture was used, which the
  mission permits.
- Three publication-oriented videos were produced and reviewed, but the critic
  found real weaknesses (static openings, no camera movement, command-style
  captions). They are short engineering demonstrations and are labelled as such;
  they are not owner videos.
- Engineering demonstrations are labelled as such and are not counted as owner
  videos.
- The canonical merge and production deploy remain owner-gated. Nothing was
  bypassed.

---

## 8. Identities and security

| Item | Value |
| --- | --- |
| Branch | `mission/022-creative-excellence` |
| Branch tip | see `git log --oneline -1` on `mission/022-creative-excellence` |
| Remote | `fork` = `fizza04/dare-engine` (pushed) |
| Canonical | `aneebiqbal/dare-engine` · PR #11 OPEN / `MERGEABLE`, merge owner-gated |
| Installed app | `/Applications/Clipdesk.app`, binary `def2c718…`, `com.clipdesk.missions` |
| Packaged engine digest | `b420b972…` |
| Licence | MIT preserved; bundled FFmpeg/Python/Node notices verified |

**Security.** The authorized `gh` account is `fizza04`; the canonical merge is
a permission action that only the owner can perform. A GitHub credential was
observed embedded in an unrelated local Git remote during reconnaissance; it is
not printed here and should be rotated by the owner through the normal process.
No token is committed, the Workshop sandbox and CSP are unchanged, and no
arbitrary shell execution was added.

**Exact remaining blockers.**
1. Canonical merge of PR #11 (owner permission).
2. Production deploy (CI-gated on `main`).
3. The three exports lack camera movement because the engineering footage has no
   cursor telemetry; a real owner recording with telemetry would exercise it.
4. The full installed-application journey was not re-run in this pass.
