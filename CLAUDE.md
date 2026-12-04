# CLAUDE.md

Guide for Claude Code sessions working in this repo. Read `README.md` for the project overview, `docs/WORKFLOW.md` for the team process and the data contract, and `docs/MAC_GUIDE.md` for working on Yeliza's MacBook with TouchDesigner.

## The project in short

sonificARTE is an interactive installation around Matisse's *Dance*, made for the Arte Attiva event by Amir (software), Gaz / Gazret (TouchDesigner), Daria (music), Aiko (digital art), Yeliza (hardware, including the MacBook that runs TouchDesigner), Laura (documentation) and Mahshid (testing). The team table is in the README. A camera above the projected painting watches a fan-shaped floor area with 4 taped sectors. Each occupied sector fades in one layer of the team's farandole-inspired music, louder the closer the visitor stands to the painting. When all 4 sectors are occupied, the circle is complete: the music cross-fades into the full "victory" track and the painting turns from the pale 1909 version to the vivid 1910 version.

The original proposal is `docs/reference/CWT_Project_Document.pdf`. The 30 Nov classroom calibration is `docs/images/calibration-2026-11-30.jpg`.

Everything runs inside **TouchDesigner 2025** (Python 3.11). There is no web app: the browser demo from November was dropped.

## Layout

- `td/`: the TouchDesigner project folder. `project.folder` points here, so `sonificarte.toe`, `zones_config.json` and `pose_landmarker_lite.task` must stay together in it.
  - `td/scripts/zone_tracker.py`: Script TOP callbacks. Pure logic at the top (`FloorMap`, `classify`, `volume_for`, `foot_point`, `ZoneState`, the drawing helpers), and the TouchDesigner side at the bottom (`onCook`, `onSetupParameters`, `onPulse`).
  - `td/zones_config.json`: calibration, zone geometry, volume, timing and tracking settings. It is merged over `DEFAULT_CONFIG` in the script.
  - `td/audio/`: `sonificarte_person{1..4}.mp3` (layer per sector) and `sonificarte_victory_all.mp3`.
- `tools/calibrate_zones.py`: offline calibration (click 4 markers on a saved frame → `image_points`).
- `tests/test_zone_tracker.py`: unittest suite, with a fake camera projection and a mocked TouchDesigner run of `onCook`.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```
```bash
.venv/bin/python -m unittest discover tests
```
```bash
.venv/bin/python tools/calibrate_zones.py calibration_frame.png --config td/zones_config.json --points "x,y x,y x,y x,y" --preview preview.png
```

The tests need only numpy and opencv. MediaPipe is imported lazily inside the TouchDesigner functions. To run real MediaPipe on Linux (`pip install mediapipe`), `libegl1` and `libgles2` are needed.

## Rules

- **Never edit `td/sonificarte.toe`.** It is a binary TouchDesigner file that only Gaz changes. Never commit numbered saves (`*.11.toe`) or `Backup/`.
- **The `zone_data` table is a contract with Gaz's network.** The channel names are `zone{i}_on`, `zone{i}_vol`, `zone{i}_ring`, `zone{i}_dist`, `zones_on`, `people`, `complete`, `complete_fade`, `calibrated`. Don't rename or remove them. If one must change, update `docs/WORKFLOW.md` section 3 in the same PR and say so in the PR description so Gaz can adapt.
- Keep `zone_tracker.py` loadable by TouchDesigner's Python 3.11. No new third-party imports beyond numpy, cv2 and mediapipe. TouchDesigner globals (`op`, `project`, `absTime`, `tableDAT`) are used only in the TouchDesigner-side functions.
- New behaviour goes into the pure-logic part with a test. Tunable numbers go into `zones_config.json`, not into the code.
- Floor coordinates are in metres. The origin is the apex in front of the painting, +x is the visitor's right, +y goes into the room. Sector 1 is the visitor's far left.
- `td/zones_config.json` has no `image_points` yet: the floor has not been calibrated with the repo tool. The `zones_config.json` Gaz has (checked 4 Dec) is the same uncalibrated default. The overlay in the 30 Nov screenshot came from a different, modified script that is probably inside the `.toe`. Reconcile that script with `td/scripts/zone_tracker.py` before trusting either one (see `docs/MAC_GUIDE.md`, part 4).
- Large media: `.wav/.aif/.flac/.mov/.mp4` go through Git LFS (`.gitattributes`). MP3s are committed normally.
- Docs are written in plain English. Use the team's names as in the README (Gaz, not Gazret, in running text). Use "they" for people.

## Git

- `main` stays clean and always works in TouchDesigner. Work on a branch and open a PR.
- Commit Gaz's files (the `.toe`, the config, the media) into their proper folders. Never put them at the repo root.

## Open items

These are tracked in the README's "Next" list and `docs/WORKFLOW.md` §6:
- reconciling the script inside the `.toe` with `td/scripts/zone_tracker.py`, and calibrating with the repo tool;
- which `.toe` is newest: the repo copy (12 KB, from `sonificarte.10.toe`) or the 13.7 KB `sonificarte.toe` sent over WhatsApp on 4 Dec. Gaz has the newest file on their Mac;
- the audio re-export (equal lengths, person2 clipping);
- the TouchDesigner audio and painting wiring;
- the painting images;
- the walk test.
