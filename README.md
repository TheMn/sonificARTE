# sonificARTE

**Sonification:** turning visitors' movements into sound.

sonificARTE is an interactive installation around Henri Matisse's painting [*Dance*](https://en.wikipedia.org/wiki/Dance_(Matisse)). It is part of the **Arte Attiva** event. Visitors step onto zones taped on the floor in front of the projected painting. Each zone brings in one layer of music we composed as a contemporary interpretation of the **farandole**, the French folk dance Matisse watched at the Moulin de la Galette. The installation is meant to be explored together, not alone: the painting and the music come fully alive only when visitors cooperate.

- The first, paler version of *Dance* (1909) is projected at the start.
- The more people join and the closer they stand, the more of the music is heard.
- When all four zones are occupied, the circle is complete: the full composition plays and the painting changes to the saturated red version (1910).

The original proposal, with the room sketch and the research notes, is in [docs/reference/CWT_Project_Document.pdf](docs/reference/CWT_Project_Document.pdf).

## How it works

```
camera ──► TouchDesigner ─┬─► Script TOP: td/scripts/zone_tracker.py
                          │     MediaPipe finds each person's feet
                          │     → real floor position in metres
                          │     → which sector (1–4) and ring they stand in
                          │     → zone_data table
                          ├─► music: zone{1..4}_vol → volume of layer 1..4,
                          │          complete_fade → the victory track
                          └─► painting: complete_fade → pale → vivid cross-fade
```

- The floor in front of the painting is a fan of **4 sectors**, marked with coloured tape, plus distance **rings**.
- One person in a sector brings in that sector's music layer, for **up to 4 participants**.
- **The closer** a visitor stands to the painting, **the louder** their layer gets, so visitors "mix" the music by moving.
- When **all 4 sectors** are occupied, the circle is complete: the four layers cross-fade into the full "victory" track and the painting fades from pale to vivid.
- The music is composed by the team as separate layers, one per sector ([td/audio/](td/README.md#music-audio)).

## Setup in the room

| Item | Notes |
|---|---|
| Camera | Mounted above the painting, angled down at the floor. **Visitors' feet must be visible**, because the tracking uses the feet. In the demo it came in through an NDI In TOP. |
| Coloured tape | 4 sectors, the rings and 4 calibration crosses (M1–M4) on the floor |
| PC | Yeliza's MacBook, running TouchDesigner 2025 with MediaPipe installed (see below) |
| Projector | Shows the painting |
| 2 speakers | Play the music layers, one on each side of the screen |

Move the projection stand forward and guide visitors in front of it, so they don't see the painting before they take part. Keep strongly coloured objects and lights out of the camera view. The 30 Nov test flagged a blue table and a blue light ([screenshot](docs/images/calibration-2026-11-30.jpg)).

## Repository layout

```
sonificARTE/
├── td/                          ← the TouchDesigner project folder: open td/sonificarte.toe
│   ├── sonificarte.toe          Gaz's project (binary, one canonical copy)
│   ├── scripts/zone_tracker.py  Script TOP code: camera → people → zones → zone_data
│   ├── zones_config.json        floor calibration + zone sizes, reloaded live by TD
│   ├── pose_landmarker_lite.task  MediaPipe pose model
│   ├── audio/                   the composed music: 4 layers + the victory track
│   └── README.md                what lives in td/, music wiring, known audio issues
├── tools/calibrate_zones.py     click the 4 floor markers → calibrated zones_config.json
├── tests/test_zone_tracker.py   tests for the zone logic, no TouchDesigner needed
├── docs/
│   ├── WORKFLOW.md              who does what, sequence diagram, zone_data contract, calibration
│   ├── MAC_GUIDE.md             Windows → Mac, cloning, first steps in TouchDesigner
│   ├── images/                  photos and screenshots from tests
│   └── reference/               the original project proposal (PDF)
├── CLAUDE.md                    guide for Claude Code sessions working on this repo
└── requirements-dev.txt         numpy + opencv for the tests and calibration tool
```

`zone_tracker.py` loads the model and `zones_config.json` from the folder of the open `.toe`. Keep these three files together in `td/`.

## Getting started

Working on the Mac for the first time, or new to TouchDesigner? Start with **[docs/MAC_GUIDE.md](docs/MAC_GUIDE.md)**.

### TouchDesigner (Gaz)

1. Install **TouchDesigner 2025**.
2. Make MediaPipe and OpenCV importable from TouchDesigner's Python. The script adds `~/td_python_libs` to its import path. Install the packages there with a Python 3.11, the same version TouchDesigner 2025 uses:
   ```bash
   python3.11 -m pip install --target ~/td_python_libs mediapipe opencv-python
   ```
3. Open `td/sonificarte.toe`.
4. Before handing the project back, save it as **`td/sonificarte.toe`**. TouchDesigner's incremental saves (`sonificarte.11.toe`, …) and its `Backup/` folder are ignored by git.

### Software (Amir)

```bash
python3 -m venv .venv
```
```bash
.venv/bin/pip install -r requirements-dev.txt
```
```bash
.venv/bin/python -m unittest discover tests
```

To calibrate the floor from a frame saved in TouchDesigner:
```bash
.venv/bin/python tools/calibrate_zones.py calibration_frame.png --config td/zones_config.json
```

The full calibration procedure, the `zone_data` channels and the team workflow are in **[docs/WORKFLOW.md](docs/WORKFLOW.md)**.

## Status

| Done | |
|---|---|
| Nov 13 | Concept, room layout and equipment (see the proposal) |
| Nov 20 | Title and camera position chosen. Floor-zone tracker, calibration tool, tests, team workflow |
| Nov 27 | Script running inside TouchDesigner: skeletons, sonificARTE page, `zone_data` table |
| Nov 30 | Floor taped and calibrated in the classroom. Markers at (±2, 1) and (±2, 3) m ([screenshot](docs/images/calibration-2026-11-30.jpg)) |
| Dec 4 | Music delivered: 4 layers + the victory track |

**Next:**
1. **Sync the TouchDesigner project with the repo** on Yeliza's MacBook ([docs/MAC_GUIDE.md](docs/MAC_GUIDE.md), part 4). The overlay in the 30 Nov screenshot was not drawn by this repo's `zone_tracker.py`, so the `.toe` probably contains a modified script with its own calibration. Check it, then link the Script TOP to `scripts/zone_tracker.py`.
2. **Calibrate with the repo tool.** `td/zones_config.json` has the measured marker positions but no `image_points` yet, so it shows "NOT CALIBRATED" until then.
3. Re-export the music (Daria): all five files with the same length, and `person2` without clipping (details in [td/README.md](td/README.md#music-audio)).
4. Wire the music in TouchDesigner: `zone{1..4}_vol` → layer volumes, `complete_fade` → victory track.
5. Add the pale and vivid painting images (Aiko) and drive the cross-fade with `complete_fade`.
6. Walk-test with 1–4 people (Mahshid). The checklist is in [docs/WORKFLOW.md](docs/WORKFLOW.md#7-walk-test-checklist).
7. Clear the camera view of the blue table and the blue light.

## Team

| | Role | In this repo |
|---|---|---|
| **Amir** (Amirhossein Mahdinejad) | Software: tracking, floor zones, calibration, data contract | `td/scripts/`, `td/zones_config.json`, `tools/`, `tests/`, docs |
| **Gaz** (Gazret) | TouchDesigner: network, camera input, audio and painting wiring, projection, final preview | `td/sonificarte.toe` |
| **Daria** | Musician: composes and exports the music layers and the victory track | `td/audio/` |
| **Aiko** | Digital artist: the visuals, including the pale and vivid painting versions | `td/images/` |
| **Yeliza** | Hardware: the MacBook running TouchDesigner, and the cameras, projector and speakers arranged with the organisers | [Setup in the room](#setup-in-the-room) |
| **Laura** | Documentation: the project document and the record of the work | `docs/` |
| **Mahshid** | Testing: walk tests in the room, reporting what breaks | [walk-test checklist](docs/WORKFLOW.md#7-walk-test-checklist), GitHub issues |

## License

[MIT](LICENSE)
