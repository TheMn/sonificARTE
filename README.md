# sonificARTE

**Sonification:** turning visitors' movements into sound.

sonificARTE is an interactive installation around Henri Matisse's painting [*Dance*](https://en.wikipedia.org/wiki/Dance_(Matisse)). It is part of the **Arte Attiva** event. Visitors step onto zones taped on the floor in front of the projected painting. Each zone brings in one layer of music we composed as a contemporary interpretation of the **farandole**, the French folk dance Matisse watched at the Moulin de la Galette. The installation is meant to be explored together, not alone: the painting and the music come fully alive only when visitors cooperate.

- The first, paler version of *Dance* (1909) is projected at the start.
- The more people join and the closer they stand, the more of the music is heard.
- When all four zones are occupied, the circle is complete: the full composition plays and the painting changes to the saturated red version (1910).

The original proposal, with the room sketch and the research notes, is in [docs/reference/CWT_Project_Document.pdf](docs/reference/CWT_Project_Document.pdf).

## How it works

```
OAK-D camera ─NDI─► TouchDesigner ─┬─► tracking: who stands in which lane (1–4) and ring (1–3)
                                    │     → vol1..vol4 (by ring: 100 / 60 / 30 %) and victory
                                    ├─► music: vol{i} → person{i} track, victory → the victory track
                                    ├─► projector view of the fan with the people on it
                                    └─► painting: pale → vivid when the circle is complete (to build)
```

The working network is Gaz's ([docs/TD_NETWORK.md](docs/TD_NETWORK.md)). It tracks people by comparing the camera image with the empty floor; the repo's version of that tracker is `td/scripts/floor_tracker.py`. The repo also has a second tracker, `td/scripts/zone_tracker.py`, which finds people by body pose with MediaPipe. The room test will decide which one to keep; the comparison is in [docs/TD_NETWORK.md](docs/TD_NETWORK.md#two-trackers-which-one-to-use).

- The floor in front of the screen is a fan of **4 lanes (sectors)** and **3 rings**, marked with coloured tape. Lane 1 is on the left as seen from the screen.
- One person in a sector brings in that sector's music layer, for **up to 4 participants**.
- **The closer** a visitor stands to the painting, **the louder** their layer gets, so visitors "mix" the music by moving.
- When **all 4 lanes** are occupied, the circle is complete: the "victory" track plays and the painting turns from pale to vivid. Gaz's network requires everyone in the inner ring for this; the repo tracker only needs all 4 lanes filled. The team still has to choose.
- The music is composed by the team as separate layers, one per sector ([td/audio/](td/README.md#music-audio)).

## Setup in the room

| Item | Notes |
|---|---|
| Camera | OAK-D Pro on top of the screen, angled down at the floor, sending to TouchDesigner over NDI (RGB preset, auto exposure off). **Visitors' feet must be visible.** |
| Coloured tape | 4 sectors, the rings and 4 calibration crosses (M1–M4) on the floor |
| PC | Yeliza's MacBook, running TouchDesigner 2025 ([setup guide](docs/MAC_GUIDE.md)) |
| Projector | Shows the painting |
| 2 speakers | Play the music layers, one on each side of the screen |

Move the projection stand forward and guide visitors in front of it, so they don't see the painting before they take part. Keep strongly coloured objects and lights out of the camera view. The 30 Nov layout plan flags a blue table and a blue light ([image](docs/images/floor-layout-plan-2026-11-30.jpg)). Keep the lighting steady, because Gaz's tracker reacts to any change in the image.

## Repository layout

```
sonificARTE/
├── td/                          ← the TouchDesigner project folder: open td/sonificarte.toe
│   ├── sonificarte.toe          Gaz's project (binary, one canonical copy)
│   ├── scripts/floor_tracker.py empty-floor tracker for script1 (Script CHOP): camera → lanes → vol1..vol4
│   ├── scripts/web_view.py      projector view of the fan, people and VICTORY (Script TOP)
│   ├── scripts/zone_tracker.py  MediaPipe tracker (Script TOP): camera → people → zones → zone_data
│   ├── zones_config.json        floor layout, calibration and settings for both repo trackers
│   ├── pose_landmarker_lite.task  MediaPipe pose model
│   ├── audio/                   the composed music: 4 layers + the victory track
│   └── README.md                what lives in td/, music wiring, known audio issues
├── tools/calibrate_zones.py     click the 4 floor markers → calibrated zones_config.json
├── tests/                      tests for both trackers, no TouchDesigner needed
├── docs/
│   ├── WORKFLOW.md              who does what, sequence diagram, zone_data contract, calibration
│   ├── MAC_GUIDE.md             the Mac from the Terminal, cloning, first steps in TouchDesigner
│   ├── TD_NETWORK.md            Gaz's TouchDesigner network, and the two trackers compared
│   ├── images/                  photos and screenshots from tests
│   └── reference/               the project proposal (PDF) and Gaz's Claude chat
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
| Nov 30 | Gaz's network built: NDI camera, background-difference tracker (v4), 5-track audio mix, projector view. Floor layout planned on a camera photo, in floor-tile units ([plan](docs/images/floor-layout-plan-2026-11-30.jpg)) |
| Dec 4 | Music delivered: 4 layers + the victory track. `floor_tracker.py`: the repo's version of Gaz's v4, with tests |

**Next:**
1. **Get it running** on Yeliza's MacBook ([docs/MAC_GUIDE.md](docs/MAC_GUIDE.md), part 5): the camera into `res1`, `floor_tracker.py` into `script1`, and the MP3s into the audio players.
2. **Set up the room** (part 6): lighting, camera auto exposure off, tape the layout, capture the empty floor, record the 4 markers.
   Later, get Gaz's newest `.toe`, their v4 file and the normalised WAVs, and compare.
3. **Walk test** with 1–4 people (Mahshid), including a painting change with nobody on the floor. The checklist is in [docs/WORKFLOW.md](docs/WORKFLOW.md#7-walk-test-checklist).
4. **Choose the tracker** (empty-floor difference or the repo's MediaPipe) and the VICTORY rule ([docs/TD_NETWORK.md](docs/TD_NETWORK.md#two-trackers-which-one-to-use)). Then remove the one not used.
5. Re-export the music (Daria): all five files with the same length, and `person2` without clipping (details in [td/README.md](td/README.md#music-audio)).
6. Add the pale and vivid painting images (Aiko) and cross-fade them with the victory signal.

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
