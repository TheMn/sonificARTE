# CLAUDE.md

Guide for Claude Code sessions working in this repo. Read these first:
- `README.md`: overview, status and the "Next" list;
- `docs/TD_NETWORK.md`: what is actually built in TouchDesigner;
- `docs/WORKFLOW.md`: team process, data contract and the walk test;
- `docs/MAC_GUIDE.md`: working on Yeliza's MacBook, from the Terminal.

## How Amir works

Amir uses two laptops at once. On their own laptop, Claude sessions change code and docs on a branch and open pull requests. On Yeliza's MacBook, Amir pulls `main`, runs TouchDesigner, and pushes only the `.toe`, audio, code exported from TouchDesigner and the calibration in `td/zones_config.json` (see `docs/MAC_GUIDE.md` part 0). Amir is new to macOS but used to WSL: give Mac instructions as Terminal commands (zsh, Homebrew, `gh`), one command per block, with no `# comments` inside commands.

## The project in short

sonificARTE is an interactive installation around Matisse's *Dance* for the Arte Attiva event. The team: Amir (software), Gaz / Gazret (TouchDesigner), Daria (music), Aiko (digital art), Yeliza (hardware, including the MacBook that runs TouchDesigner), Laura (documentation) and Mahshid (testing). The team table is in the README.

An OAK-D Pro camera on top of the screen sends video over NDI to TouchDesigner and watches a taped, fan-shaped floor: 4 lanes (sectors) and 3 rings. Someone in lane *i* plays music layer `person{i}`, louder in rings nearer the screen (100 / 60 / 30 %). When all 4 lanes are filled, the circle is complete: the "victory" track plays and the painting turns from the pale 1909 version to the vivid 1910 version.

Everything runs inside **TouchDesigner 2025** (Python 3.11). There is no web app: the browser demo from November was dropped.

Sources: the proposal is `docs/reference/CWT_Project_Document.pdf`. Gaz's Claude chat, mostly in Russian, is `docs/reference/gaz-claude-chat.txt`, summarised in `docs/TD_NETWORK.md`.

## Two trackers exist (the team hasn't chosen yet)

1. **Background difference: Gaz's v4, and the repo's `td/scripts/floor_tracker.py`.** Gaz's v4 file isn't in the repo (the `.toe` in the repo is an older save), so `floor_tracker.py` is the repo's version of it, with the same commands and channels.
   - It runs as the callbacks of `script1`, a Script CHOP that reads `res1` by name. It compares each frame with the empty floor, and the lane is the person.
   - It outputs `vol1..vol4`, `victory`, `count`, `p{i}lane`, `p{i}ring`, `p{i}fx`, `p{i}fy` and `changed` (plus `calibrated` and `background`), which go to `lag1`. The `audiofilein1..5` volumes and `web_view` read those channels.
   - It is the only approach wired end to end. Commands: `capture_background()`, `record_point(n, x, y)`, `debug_image()`.
2. **The repo's `td/scripts/zone_tracker.py`** is a Script TOP that uses MediaPipe pose and the feet.
   - It writes the `zone_data` table: `zone{i}_on`, `zone{i}_vol`, `zone{i}_ring`, `zone{i}_dist`, `zones_on`, `people`, `complete`, `complete_fade`, `calibrated`.
   - It can feed `lag1` through DAT to CHOP → Rename CHOP. See `docs/TD_NETWORK.md`.

Don't rename either set of channels. Gaz's audio, the `web_view` network and the docs depend on them. If one must change, update `docs/TD_NETWORK.md` / `docs/WORKFLOW.md` §3 in the same PR and say so in the PR description.

## Layout

- `td/`: the TouchDesigner project folder. `project.folder` points here, so `sonificarte.toe`, `zones_config.json` and `pose_landmarker_lite.task` stay together.
  - `td/scripts/zone_tracker.py`: pure logic at the top (`FloorMap`, `classify`, `volume_for`, `foot_point`, `ZoneState`, the drawing helpers), and the TouchDesigner side at the bottom (`onCook`, `onSetupParameters`, `onPulse`).
  - `td/scripts/floor_tracker.py`: the same layout (pure logic on top: `homography`, `FloorGeometry`, `change_mask`, `foot_edges`, `foot_blobs`, `detect_lanes`, `LaneState`, `output_channels`; TouchDesigner side at the bottom). numpy only.
  - `td/scripts/web_view.py`: the projector view (Script TOP `web_view`). It reads the fan shape from `floor_tracker.current_config()` and positions from `script1`. Gaz's original is in `td/scripts/from_toe/web_view_callbacks.py`.
  - `td/zones_config.json`: settings for both repo trackers (`background` and `victory` are for `floor_tracker.py`; `record_point()` writes `calibration.recorded` and `image_points`). It is merged over `DEFAULT_CONFIG`. Its floor layout matches Gaz's: tile units, sectors −60..60° in 30° steps, rings `[0, 1.3, 2.7, 4.0]`, markers (±2, 1) and (±2, 3), ring volumes 1.0 / 0.6 / 0.3. `image_points` is still empty (not calibrated).
  - `td/audio/`: the original MP3s from Daria. Gaz's network uses loudness-matched WAVs, not yet in the repo (they go through Git LFS).
  - `td/scripts/from_toe/` (once exported): Gaz's DAT code. Clean it up into proper files in `td/scripts/`.
- `tools/calibrate_zones.py`: offline calibration for the repo tracker.
- `tests/test_zone_tracker.py`, `tests/test_floor_tracker.py`, `tests/test_web_view.py`: unittest suites, with fake cameras and mocked TouchDesigner callbacks.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```
```bash
.venv/bin/python -m unittest discover tests
```
```bash
.venv/bin/python tools/calibrate_zones.py td/calibration_frame.png --config td/zones_config.json --points "x,y x,y x,y x,y" --preview preview.png
```

The tests need only numpy and opencv. MediaPipe is imported lazily inside the TouchDesigner functions. To run real MediaPipe on Linux, `libegl1` and `libgles2` are needed.

## Rules

- **Never edit `td/sonificarte.toe`.** It is binary and only Gaz changes it in TouchDesigner. Never commit numbered saves (`*.11.toe`) or `Backup/`.
- **Floor coordinates:** any unit, used consistently. The current layout uses floor tiles (1 unit = the distance between neighbouring white diamonds). The origin is the apex C in front of the screen. +x is right as seen from the screen (the visitor's left), +y goes into the room. **Lane/sector 1 is on the left as seen from the screen**, the same as Gaz's numbering.
- Keep `zone_tracker.py`, `floor_tracker.py` and any script meant for TouchDesigner loadable by its Python 3.11. Don't add third-party imports beyond numpy, cv2 and mediapipe. TouchDesigner globals (`op`, `project`, `absTime`, `tableDAT`, `mod`) are used only in TouchDesigner-side functions.
- New behaviour goes into pure, testable functions with a test. Tunable numbers go into config, not into the code.
- Large media: `.wav/.aif/.flac/.mov/.mp4` go through Git LFS (`.gitattributes`). MP3s are committed normally.
- Docs are written in plain English. Use the team's names as in the README (Gaz, not Gazret, in running text). Use "they" for people.

## Git

- `main` stays clean and always works in TouchDesigner. Work on a branch and open a PR.
- Gaz's files (`.toe`, scripts, media) go into their proper folders, never the repo root.

## Open items

These are tracked in the README's "Next" list:
- put `floor_tracker.py` into `script1` on Yeliza's MacBook (MAC_GUIDE part 5); later, get Gaz's newest `.toe`, v4 file and WAVs and compare;
- set up the room and calibrate;
- walk test, including a painting change with nobody on the floor;
- choose the tracker and the VICTORY rule (any ring vs inner ring);
- the music re-export (equal lengths, person2 clipping);
- the painting images and their cross-fade.
