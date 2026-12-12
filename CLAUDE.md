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

An OAK-D Pro camera on top of the screen sends video over NDI (from its host box at `192.168.50.1`, settings page on port 8080) to TouchDesigner. The floor is a taped half circle: 4 lanes, arcs at 2 / 3 / 4 / 5 floor tiles. Someone in lane *i* plays music layer `person{i}`, louder nearer the screen, and turns their dancer in the painting from the pale 1909 version to the vivid 1910 version. When all 4 lanes are in their inner ring (VICTORY), the "victory" track plays and the whole painting turns vivid.

Everything runs inside **TouchDesigner 2025** (Python 3.11). There is no web app: the browser demo from November was dropped.

Sources: the proposal is `docs/reference/CWT_Project_Document.pdf`. Gaz's Claude chat, mostly in Russian, is `docs/reference/gaz-claude-chat.txt`, summarised in `docs/TD_NETWORK.md`.

## The network (since 10 Dec)

`ndiin1` → `foyer_tracker` (a helper's Container COMP, `td/components/foyer_tracker.tox`, binary: ONNX person detector on the CPU, one draggable ROI per lane, output `out_zones`: `presence`, `s0..s3`) → `filter1` (Filter CHOP, 4 s) → `control`.

- **`control`** (Base COMP, built by `td/scripts/setup_show.py`) is the one place to run the show: per person *Camera* or *Manual* (Away / Outer / Middle / Inner ring), *Victory* auto / on / off, master volume, resync, projector window. Its `out` CHOP (`s0..s3`, `victory`) drives `audiofilein1..5` and the painting. The expressions are tested in `tests/test_control_panel.py`.
- **The painting** is a GLSL TOP `painting` (`td/scripts/painting_reveal.frag`) with exactly 3 inputs: `painting_pale`, `painting_vivid`, `painting_masks` (the 4 dancer masks packed 2×2 in `td/images/masks/masks.png`, because some builds give a GLSL TOP only 3 input slots). Masks come from `tools/make_painting_masks.py`.
- The older trackers (`floor_tracker.py` in `script1` with `web_view`, and `zone_tracker.py`) are still in the repo and the `.toe`, switched off. Don't rename their channels while they are kept (`docs/TD_NETWORK.md` has the history).
- Wiring from Python in TouchDesigner: for multi-input operators, `inputConnectors` may not grow past what exists; check with `print([n.name for n in op.inputs])` and prefer designs with few inputs. Setup scripts are run from the Textport with `exec(open(project.folder + '/scripts/<name>.py').read())`, must be safe to run again, and print what they did.

## Layout

- `td/`: the TouchDesigner project folder. `project.folder` points here; paths in setup scripts and file parameters are relative to it.
  - `td/scripts/setup_show.py`: builds `control`, the painting and the audio settings (pure expression builders at the top, TouchDesigner side below; importable by the tests). `td/scripts/setup_painting.py` is its old name and just runs it.
  - `td/images/`: `dance_pale.jpg`, `dance_vivid.jpg` (1280×720, the Non-Commercial licence limit) and `masks/`.
  - `td/scripts/zone_tracker.py`: pure logic at the top (`FloorMap`, `classify`, `volume_for`, `foot_point`, `ZoneState`, the drawing helpers), and the TouchDesigner side at the bottom (`onCook`, `onSetupParameters`, `onPulse`).
  - `td/scripts/floor_tracker.py`: the same layout (pure logic on top: `homography`, `FloorGeometry`, `change_mask`, `foot_edges`, `foot_blobs`, `detect_lanes`, `LaneState`, `output_channels`; TouchDesigner side at the bottom). numpy only.
  - `td/scripts/web_view.py`: the projector view (Script TOP `web_view`). It reads the fan shape from `floor_tracker.current_config()` and positions from `script1`. Gaz's original is in `td/scripts/from_toe/web_view_callbacks.py`.
  - `td/zones_config.json`: settings for both repo trackers (`background` and `victory` are for `floor_tracker.py`; `record_point()` writes `calibration.recorded` and `image_points`). It is merged over `DEFAULT_CONFIG`. Its floor layout matches Gaz's: tile units, sectors −60..60° in 30° steps, rings `[0, 1.3, 2.7, 4.0]`, markers (±2, 1) and (±2, 3), ring volumes 1.0 / 0.6 / 0.3. `image_points` is still empty (not calibrated).
  - `td/audio/`: the WAVs the network plays (Git LFS, re-exported 11 Dec) and the older MP3s. LFS uploads may be blocked from cloud sessions; then Amir pushes WAVs from their laptop.
  - `td/scripts/from_toe/` (once exported): Gaz's DAT code. Clean it up into proper files in `td/scripts/`.
- `tools/calibrate_zones.py`: offline calibration for the repo tracker.
- `tests/`: unittest suites: `test_control_panel.py`, `test_painting_masks.py`, and the older trackers (`test_zone_tracker.py`, `test_floor_tracker.py`, `test_web_view.py`).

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

- **Never edit `td/sonificarte.toe`.** It is binary and only the team changes it in TouchDesigner (a teammate's save may be committed as it is when Amir asks). Never commit numbered saves (`*.11.toe`) or `Backup/`.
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
- room test with the camera, speakers and projector (redraw the lane ROIs, walk test, VICTORY, empty floor);
- an event machine with enough GPU memory;
- music: `person2` still louder, lengths differ;
- afterwards, remove the older trackers from the network and the repo.
