# Project Montage

**A fully local, AI-assisted photo album designer.** Point it at a folder of a few
thousand event photos (a wedding, a birthday, any big shoot) and it imports, culls
duplicates/bursts, scores technical quality, understands scenes with a vision-language
model, clusters people by face, and lays the best shots out into a print-ready,
professionally designed album — spreads, styles, crops and all — that you can still
edit by hand or by typing a plain-English instruction. Everything runs on your own
machine; no photo ever leaves it.

## Why this exists

After a big event you end up with thousands of near-duplicate photos and no realistic
way to hand-pick and lay out a real printed album without paying a designer or spending
a weekend in Lightroom. Commercial "AI album" tools exist, but they're closed, cloud-
based, and not something you can point at your own model weights or trust with private
family photos.

This project started as a personal tool (September 2026) to solve that problem for one
specific event, on the premise that the whole pipeline — curation, scene understanding,
layout, and even conversational editing — can run entirely offline against small,
locally-hosted models, with the human keeping final creative control at every step. It's
released here so anyone else with the same problem (and a folder of thousands of event
photos) can use it, adapt it, or build on it.

## How it was built

Built iteratively, phase by phase, with an AI coding agent (Claude Code) doing the
implementation from a detailed product/technical brief the project owner wrote and
refined — included in this repo as [`_projectIdea.md`](_projectIdea.md), the original
vision document that every phase and design decision below traces back to (code comments
throughout `src/` cite it by section, e.g. "idea §16"). Each phase was verified against a
real ~1,800-photo dataset before moving to the next:

1. **Proof of concept** — import → burst/duplicate detection → quality scoring → Qwen3-VL
   scene understanding → proportional shortlist → chronological storyboard, with no UI at
   all, to answer one question first: can the system select and sequence photos
   intelligently? (Verified against a real 1,848-photo dataset, producing a 180-photo,
   71-section balanced storyboard.)
2. **Album engine** — the spread data model and layout grammar, intelligent
   content-aware cropping, the renderer, design styles/typography, multi-print-size
   support, preflight checks + PDF export, and face clustering. (Verified: 180 photos →
   88 styled spreads → an 88-page album PDF.)
3. **Desktop application** — a real browser UI over all of the above: project/pipeline
   management, drag-and-drop storyboard reordering, people labeling, and a spread editor
   with lock/regenerate. Originally four separate local web tools on four ports;
   consolidated into one process/one port with a shared design system, then rebuilt again
   (2026-09-01) into a guided step-by-step wizard (Setup → Storyboard → People → Spread
   Editor → Export) that pauses the pipeline for review at the right points instead of
   running straight through to export (see [Architecture](#architecture)).
4. **Advanced AI (in progress)** — conversational spread editing ("give the bride
   portrait more prominence") is implemented; face-relationship inference, richer
   emotional scoring, video support, and learned style preferences are not yet built.
5. **Generative tools (not started)** — background generation/extension/cleanup, always
   on copies only, never on the originals.

See [Roadmap](#roadmap--current-status) for exactly what's done vs. planned.

## Features

- **Fully local.** No photo, face, or crop ever leaves your machine — every model
  (vision-language, face detection, quality scoring) runs on local weights.
- **Smart curation.** Perceptual-hash burst/duplicate grouping, technical quality scoring
  (sharpness, exposure), and a vision-language model's judgment of which photos actually
  deserve a place in the album — not just the sharpest ones.
- **People clustering.** Faces are detected and grouped into people automatically; a
  browser UI lets you name, merge, or deprioritize clusters.
- **Automatic storyboard + spread layout.** Event/story detection sequences photos
  chronologically by section; a layout grammar assigns hero/supporting slots per spread.
- **Faces are never cropped out.** Content-aware cropping only ever trims background
  *around* a detected face (never the face region itself), and the renderer fits each
  photo into its slot preserving its own aspect ratio (contain-fit, not crop-to-fill) —
  so a photo's natural proportions are respected instead of being force-cropped to match
  a fixed slot shape.
- **Multiple design styles** (modern minimal, luxury wedding, editorial, documentary),
  separate from layout, so changing style never touches slot geometry.
- **Editable, not a black box.** Every spread can be locked, regenerated individually or
  in bulk, or hand-edited slot by slot — automation proposes, you decide.
- **Duplicate marking.** Flag a near-identical repeat from the spread editor's photo
  picker; marked duplicates are excluded from future shortlist/spread-planning runs, so
  re-running those stages produces an album without it.
- **Conversational editing on every screen.** Type a plain-English instruction and a local
  VLM proposes a small, reviewable set of changes you approve or discard before anything
  is applied — it never touches pixels directly. Scoped per screen: slot swaps on the
  Spread Editor ("use fewer photos here"), print size/orientation on Setup, cluster
  rename/merge/remove on People, and whole-spread reordering on Storyboard.
- **Print production, not a demo.** Ten print sizes (8×8 through 12×36) in either
  landscape or portrait orientation, 300 DPI target, preflight checks (resolution, missing
  assets) before you export — a native Save As dialog lets you name the PDF and pick where
  it goes, and the working project data clears automatically after a successful export so
  the next project starts fresh.
- **One app, one browser tab.** A single process serves the whole UI; the heavy AI model
  only loads on demand (running a pipeline stage, or first use of chat editing) — never
  at startup, and it's released again right after each conversational-editing reply.

## Architecture

```
                         Browser (http://127.0.0.1:8000/)
                                     │
                              src/app.py  (single public port)
                          reverse-proxies by path prefix
   ┌─────────┬──────────────┬──────────────┬───────────────┬────────────┐
   │          │               │              │               │            │
 Setup    Storyboard       People      Spread Editor       Export
project_app  reorder_     label_people  spread_editor    export_app.py
 .py         spreads_app   _app.py      _app.py           (preflight +
(pipeline    .py           (face                           save-as PDF
 runner)                    clusters)                       export)
```

Each screen above is its own `http.server`-based app (stdlib only, no web framework), run
on its own internal-only localhost port as a background thread inside the single `app.py`
process; `app.py` is the only port exposed to the browser, and forwards each request to
the right section. This replaced four/five separate processes on separate ports
(`project_app.py --port 8002`, etc.) with one double-click launcher
(`run_album_studio.bat`). All five screens share one design system (`src/web_theme.py`): a
light theme, a horizontal step bar (not a persistent sidebar) that presents the app as a
guided wizard — Setup → Storyboard → People → Spread Editor → Export — with steps locked
until their data actually exists, a Back/Continue footer, and a live AI-engine status
indicator. Laid out fluidly so it works at any browser window width.

There is no separate "Dashboard" screen and no single pipeline-wide Start button. Each
processing stage lives on the step screen it belongs to and has its own Start/Pause
button, so you work through the app screen by screen rather than watching one long list:

```
Setup:          import → burst/duplicate detection → quality scoring
                → Qwen2.5-VL understanding → shortlist
Storyboard:     spread layout planning
People:         face detection → people clustering
Spread Editor:  intelligent cropping → render spreads
Export:         preflight check → save-as PDF export (always manual, never a "stage")
```

Only one stage subprocess can run at a time across the whole app; starting a stage while
another is running is rejected. A global "Stop & Clear Project" control (also labeled "New
Project" when nothing is running) is available from every screen's top bar — it terminates
whatever's running and wipes the project's database and exports back to empty, so you can
always get back to a clean slate without leaving whatever screen you're on. This is
destructive and irreversible (confirmed via a JS prompt) — your source photo folder is
never touched.

Every stage reads/writes a single local SQLite database (`cache/project_full.db`) plus a
couple of JSON files (`exports/spreads.json`, `exports/crops.json`) that describe the
current storyboard and crop choices — nothing is baked into rendered pixels until the
render step, so re-ordering, re-styling, or re-cropping never means starting over. The app
wipes the database and exports folder on every launch, so it always starts from a clean
slate (your source photo folder is never touched) — the same "Stop & Clear Project"
control available from any screen mid-session does the same wipe on demand. If chosen
print size/orientation ever drifts out of sync with what was actually rendered (e.g. size
changed after rendering, without re-rendering), Export's preflight check reports which
spreads are stale and tells you to re-render before it will let you export.

## Components / tech stack

| Component | What it does | Tech |
|---|---|---|
| Import | Ingests photos, extracts EXIF | Pillow |
| Burst/duplicate detection | Groups near-identical shots taken in a short window | ImageHash (perceptual hashing) |
| Quality scoring | Ranks shots within a burst by sharpness/exposure | OpenCV |
| Scene understanding | Judges album-worthiness, tags each shot's event/moment | **Qwen2.5-VL 3B** (local, via `llama.cpp`'s `llama-server`) |
| Face detection + clustering | Detects faces, groups them into people | **InsightFace** (`buffalo_l` model pack) |
| Layout + cropping | Assigns spread layouts, computes a face-safe crop region (never crops into a detected face) | Custom layout grammar + Pillow |
| Rendering | Contain-fits each photo into its slot (preserves its aspect ratio, no forced crop-to-fill) and composites final spread images | Pillow |
| Conversational editing | Turns a plain-English instruction into slot-swap proposals | Qwen2.5-VL 3B (text-only prompt against the same `llama-server`) |
| Web UI | Single-process local app, five screens | Python stdlib `http.server` (no framework) |
| PDF export | Preflight checks + multi-page PDF assembly | Pillow |

## Getting started

### 1. Clone and set up Python

```bash
git clone https://github.com/vsd9992/Project-Montage.git
cd Project-Montage
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

Built and verified on Windows with Python 3.13. It should run on macOS/Linux with the
same dependencies, with two known Windows-only spots — see
[Known limitations](#known-limitations).

### 2. Models

Model weights are **not** included in this repo (they're multiple gigabytes). Download
them yourself and place them exactly as below — the paths are also overridable with
environment variables if you'd rather keep them elsewhere.

| Model | Used for | Where to get it | Expected path |
|---|---|---|---|
| Qwen2.5-VL 3B Instruct (GGUF, Q4_K_M) + matching mmproj (F16) | Scene understanding, conversational editing | Search "Qwen2.5-VL 3B Instruct GGUF" on Hugging Face | Model default: `E:\models\Qwen2.5-VL-3B-Instruct-mmproj-f16.gguf\Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf`; mmproj default: `E:\models\Qwen2.5-VL-3B-Instruct-mmproj-f16.gguf\Qwen2.5-VL-3B-Instruct-mmproj-f16.gguf`. Override with `ALBUM_STUDIO_QWEN_MODEL`/`ALBUM_STUDIO_QWEN_MMPROJ`. Server context defaults to 2048 tokens (`ALBUM_STUDIO_QWEN_CONTEXT_SIZE`); GPU offload defaults to 12 layers (`ALBUM_STUDIO_QWEN_GPU_LAYERS`) |
| `llama.cpp`'s CUDA-enabled `llama-server` executable | Serves the Qwen2.5-VL model locally over HTTP with GPU offload | Built from https://github.com/ggml-org/llama.cpp with CUDA for the GTX 1650 | `E:\Repository\llama.cpp\build-cuda\bin\Release\llama-server.exe`, or set `ALBUM_STUDIO_LLAMA_SERVER` |
| InsightFace `buffalo_l` | Face detection + embeddings for people clustering | Auto-downloads on first run via the `insightface` Python package (needs internet the first time only) | `models/insightface/` (created automatically) |

`models/siglip2` (SigLIP2) was downloaded during early planning as a candidate for
duplicate/similarity detection but isn't wired into any pipeline stage — burst/duplicate
detection currently uses perceptual hashing instead. You don't need it.

Pick a GGUF quantization that fits your GPU/CPU memory; Q4_K_M is what this project was
built and tested against, as a reasonable quality/size tradeoff.

### Qwen runtime and progress

Qwen analyzes candidates one photo at a time. It selects the highest-quality photo in
each detected moment plus every photo not assigned to a moment, so projects with many
singletons can still send nearly every photo through the model. This is the slowest
pipeline stage.

As a rough hardware-specific reference, a Qwen2.5-VL 3B Q4_K_M run on a 4 GB GTX 1650
processed its first 50 candidates in about 15 minutes, including model startup. Image
complexity, GPU load, and server startup affect the rate; several hundred candidates can
take hours. Use the live stage progress and ETA in the app for the current run. ETA is an
estimate and can change as more photos are processed.

For a small inference check, run the Qwen stage with `--limit 5`:

```bash
.venv\Scripts\python.exe src\qwen_stage.py --db cache\project_full.db --limit 5
```

This only analyzes five candidates; it is not a full album run. Reducing the candidate set
can save time but may omit unique moments or useful photos. Lowering image resolution can
also speed up vision processing at some cost to detail. More GPU layers are not always
faster and may exceed available VRAM; change `ALBUM_STUDIO_QWEN_GPU_LAYERS` cautiously and
test on a small run.

### 3. Run the pipeline on your photos

Launch the app, then work through the step screens, starting each stage from its own
Start button:

```bash
run_album_studio.bat
```

or from any shell:

```bash
.venv\Scripts\python.exe src\app.py --db cache\project_full.db --exports exports ^
  --spreads exports\spreads.json --crops exports\crops.json ^
  --rendered-dir exports\rendered_spreads --out-pdf exports\album.pdf
```

This opens `http://127.0.0.1:8000/` in your browser at the Setup screen. Use "Choose
Folder…" to pick your event's photo folder (opens a native OS dialog), choose a print size
and orientation from the dropdowns, then start the Setup-stage buttons in order (Import →
Burst → Quality → Qwen2.5-VL → Shortlist). No AI model loads until the Qwen2.5-VL stage
actually runs, or you open the conversational-editing chat.

Each stage is also runnable standalone from the CLI (`python src/import_stage.py --help`,
etc.) if you want to script the pipeline instead of using the web UI.

### 4. Review, edit, export

Move to the next step screen once its stage(s) are ready, starting each one from its own
Start button (a screen is greyed out in the step bar until its data exists):

- **Storyboard** — start "Spread layout planning", then drag spreads into a different
  order once it finishes.
- **People** — start "Face detection" then "People clustering", then name or merge the
  resulting face clusters.
- **Spread Editor** — start "Intelligent cropping" then "Render spreads", then swap a
  slot's photo via a photo-picker (click a same-event candidate's thumbnail, no typing
  filenames), mark a candidate as a duplicate right from the picker, lock a spread,
  regenerate one or all unlocked spreads, or type a plain-English instruction in the chat
  panel. To remove a duplicate (or any unwanted photo) from the album entirely: mark it,
  then re-run Shortlist (Setup) → Spread layout planning (Storyboard) → Face detection/
  People clustering (People) → Cropping/Render (Spread Editor) — each screen's own Start
  button re-runs just its stage(s) against the updated shortlist. Note this regenerates
  `spreads.json` wholesale, so any manual reordering/locks made since the last generation
  are lost along with it.
- Every screen above also has its own chat box — type a plain-English request scoped to
  what that screen controls (e.g. "use 12x24 landscape" on Setup, "merge person 5 and
  person 8 as Groom" on People, "move spread 4 to the end" on Storyboard) and approve or
  discard what it proposes before it's applied.
- **Export** — check the preflight results (resolution, missing assets), then click Export:
  a native Save As dialog lets you name the PDF and choose where it goes. After a
  successful export, the working project database and exports folder are wiped
  automatically so the next project starts clean — your source photos are never touched.

Only one stage can run at a time; if a Start button is disabled, another stage is already
running (its badge and log are visible on whichever screen it belongs to — Pause stops it).
Each running stage card also shows processed/total, remaining work, elapsed time, and an
estimated time to completion. Export reports preflight/page progress in its status area.

## Project structure

```
src/                   All application code (stdlib http.server web app + pipeline stages)
  app.py                Single entry point / reverse proxy (start here)
  web_theme.py           Shared design system for the web UI
  project_app.py         Setup screen + shared per-stage controls widget used by every screen
  label_people_app.py    People screen
  reorder_spreads_app.py Storyboard screen
  spread_editor_app.py   Spread Editor screen + conversational editing
  export_app.py          Export screen
  import_stage.py, burst_stage.py, quality_stage.py, qwen_stage.py,
  shortlist_stage.py, spread_stage.py, face_stage.py, person_cluster_stage.py,
  crop_stage.py, render_stage.py, export_pdf.py
                          The pipeline stages, each also runnable standalone
  progress.py             Shared progress counts, elapsed-time, ETA reporting
  conversation_stage.py  Qwen-VL prompt building + op validation for chat editing
  layout_geometry.py, style_stage.py
                          Layout grammar and design styles
  db.py                  SQLite schema/connection helper
run_album_studio.bat    Double-click launcher
requirements.txt        Python dependencies
```

Not included in this repo (see `.gitignore`): your source photos, the generated
SQLite database/exports, model weights, and this project's own AI-agent working notes.

## Roadmap / current status

| Phase | Status |
|---|---|
| 1. Proof of concept | Complete |
| 2. Album engine | Complete |
| 3. Desktop application | Complete (consolidated into a single app + shared design system) |
| 4. Advanced AI | In progress — conversational editing done; face relationships, richer emotional scoring, video, learned style preferences not started |
| 5. Generative tools | Not started |

## Known limitations

- **Windows-only font paths.** `style_stage.py` looks up caption fonts from
  `C:\Windows\Fonts`; on macOS/Linux you'll need to point it at your system's font
  directory (or embed fonts) before styles render captions correctly.
- **Single fixed canvas size per run.** Print size, orientation, and style are chosen on
  the Setup screen before the pipeline runs (or via `--size`/`--orientation`/`--style`
  flags), not editable per-spread after rendering — changing them means re-rendering.
- **No undo when going back a wizard step.** Going back to an earlier screen doesn't
  revert what later steps already produced — that needs a project-state snapshot/
  versioning mechanism, deferred to Phase 5 rather than half-built (see
  [Roadmap](#roadmap--current-status)).
- **Conversational editing is deliberately narrow, per screen.** On the Spread Editor it
  can only swap which photo fills an existing slot, from same-event candidates the model
  is explicitly shown — it cannot change a spread's layout, slot count, or move a photo to
  a different spread. On Setup it can only set print size/orientation; on People only
  rename/merge/remove clusters; on Storyboard only reorder whole spreads. Anything outside
  those specific actions remains a manual, hands-on-keyboard edit by design (see
  `_projectIdea.md` §18: "It shouldn't directly manipulate pixels").
- **Not mobile-responsive by design.** The UI is fluid across desktop browser window
  widths, not built for phone-sized screens.

## Contributing

Issues and pull requests are welcome. If you build a new pipeline stage or UI screen,
please follow the existing pattern: stdlib-only web code, one stage = one independently
resumable script, and keep layout geometry and visual style decoupled (see
`style_stage.py`'s docstring for why).

## License

Licensed under **AGPL-3.0 with the Commons Clause** — see [`LICENSE`](LICENSE) for the
full text. In plain terms:

- **Personal / non-commercial use is fully permitted**, including modifying it, running
  your own copy, and self-hosting it for yourself.
- **If you modify and distribute it, or run a modified version as a network service
  others interact with, you must share your source code** under this same license (the
  AGPL-3.0 copyleft condition).
- **You may not sell it, or sell any product or service whose value comes substantially
  from it** — this project or a fork of it — under the Commons Clause condition layered
  on top of AGPL-3.0. That covers selling the software itself, selling access to a
  hosted version of it, and selling paid support/consulting built around it.

## Acknowledgments

Built on [Qwen2.5-VL](https://github.com/QwenLM/Qwen2.5-VL), [llama.cpp](https://github.com/ggml-org/llama.cpp),
[InsightFace](https://github.com/deepinsight/insightface), and Pillow/OpenCV/ImageHash.
Implementation assisted by [Claude Code](https://claude.com/claude-code).
