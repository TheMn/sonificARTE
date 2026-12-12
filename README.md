# sonificARTE

**Sonification:** turning visitors' movements into sound.

sonificARTE is an interactive installation around Henri Matisse's painting [*Dance*](https://en.wikipedia.org/wiki/Dance_(Matisse)). It is part of the **Arte Attiva** event. Visitors step onto zones taped on the floor in front of the projected painting. Each zone brings in one layer of music we composed as a contemporary interpretation of the **farandole**, the French folk dance Matisse watched at the Moulin de la Galette. The installation is meant to be explored together, not alone: the painting and the music come fully alive only when visitors cooperate.

- The first, paler version of *Dance* (1909) is projected at the start.
- The more people join and the closer they stand, the more of the music is heard.
- When all four zones are occupied, the circle is complete: the full composition plays and the painting changes to the saturated red version (1910).

The original proposal, with the room sketch and the research notes, is in [docs/reference/CWT_Project_Document.pdf](docs/reference/CWT_Project_Document.pdf).

## How it works

```
OAK-D camera ─NDI─► ndiin1 ─► foyer_tracker ─► filter1 (4 s) ─► control ─┬─► music: s{i} → person{i} track, victory → the victory track
                                (lanes s0..s3)                (camera or ├─► painting: each dancer turns vivid with their lane,
                                                               manual)   │     VICTORY turns the whole painting vivid
                                                                         └─► window1: the painting on the projector
```

- The floor in front of the screen is a half circle of **4 lanes**, with arcs at 2 / 3 / 4 / 5 floor tiles from the apex, marked with tape. Lane 1 (orange) is on the left in the camera picture.
- `foyer_tracker` (`td/components/foyer_tracker.tox`) finds people with a person detector on the CPU and gives each lane a level `s0..s3`: 1.0 in the inner ring, about 0.78 and 0.45 further out, 0 at the outer edge. `filter1` smooths it over 4 s.
- **The closer** a visitor stands to the painting, **the louder** their layer, and the more their dancer in the painting turns from the pale 1909 version to the vivid 1910 version.
- **VICTORY:** when all 4 lanes are in their inner ring, the victory track plays and the whole painting turns vivid.
- **`control`** is one node with a parameter panel: each person can follow the camera or be set by hand (Away / Outer / Middle / Inner ring), VICTORY can be forced on or off, plus master volume, music resync and the projector window. If the camera fails during the event, the show can be run from there. Details: [td/README.md](td/README.md#the-control-panel-control).
- The music is composed by the team as separate layers, one per lane ([td/audio/](td/README.md#music-audio)), played as WAVs (Git LFS).

## Running the show

1. `git pull` on `main`, then `git lfs pull` (the WAVs). Open `td/sonificarte.toe`.
2. Camera: the OAK-D box at `192.168.50.1` sends NDI; its settings page is `http://192.168.50.1:8080/`. On Windows, set its network adapter to *Private* so NDI gets through. Pick the source on `ndiin1`.
3. Set `audiodevout1` to the speakers. On `control`, click *Open projector* (set `window1`'s Monitor to the projector first).
4. If anything is missing or broken, rebuild from the Textport: `exec(open(project.folder + '/scripts/setup_show.py').read())`.

## Setup in the room

| Item | Notes |
|---|---|
| Camera | OAK-D Pro on top of the screen, angled down at the floor, through its small host box (`192.168.50.1`) to TouchDesigner over NDI. **Visitors must be fully visible in their lanes.** |
| Coloured tape | The half circle: 4 lanes and the arcs at 2 / 3 / 4 / 5 tiles |
| PC | A Mac or Windows laptop running TouchDesigner 2025, with a real graphics card for the event |
| Projector | Shows the painting |
| 2 speakers | Play the music layers, one on each side of the screen |

Move the projection stand forward and guide visitors in front of it, so they don't see the painting before they take part. Keep strongly coloured objects and lights out of the camera view. The 30 Nov layout plan flags a blue table and a blue light ([image](docs/images/floor-layout-plan-2026-11-30.jpg)).

## Repository layout

```
sonificARTE/
├── td/                          ← the TouchDesigner project folder: open td/sonificarte.toe
│   ├── sonificarte.toe          the project (binary, one canonical copy)
│   ├── components/foyer_tracker.tox  the person tracker used in the room: camera → s0..s3
│   ├── scripts/setup_show.py    builds the control panel, the painting and the audio from the Textport
│   ├── scripts/painting_reveal.frag  the painting shader (GLSL TOP `painting`)
│   ├── images/                  the two paintings and the dancer masks
│   ├── scripts/floor_tracker.py older empty-floor tracker (switched off in the network)
│   ├── scripts/web_view.py      projector view of the fan, people and VICTORY (Script TOP)
│   ├── scripts/zone_tracker.py  older MediaPipe tracker (not in the network)
│   ├── zones_config.json        layout and settings for the two older trackers
│   ├── pose_landmarker_lite.task  MediaPipe pose model
│   ├── audio/                   the composed music: 4 layers + the victory track (WAV via Git LFS, older MP3s)
│   └── README.md                what lives in td/, music wiring, known audio issues
├── tools/make_painting_masks.py  the dancer masks and a preview of the reveal
├── tools/calibrate_zones.py     calibration for the older floor_tracker
├── tests/                      tests (control panel, masks, older trackers), no TouchDesigner needed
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
| Dec 9–10 | Room setup: new half-circle layout taped. A helper's `foyer_tracker` replaced the older trackers; each lane plays its layer, louder ring by ring. VICTORY = all 4 in the inner ring |
| Dec 11–12 | Re-exported WAVs, painting revealed dancer by dancer, and the `control` panel to run the show by camera or by hand. Tested at home without the camera |

**Next:**
1. **Room test** with the camera, speakers and projector: redraw the lane areas in `foyer_tracker`, walk each lane, VICTORY with 4 people, an empty floor staying silent. Checklist: [td/README.md](td/README.md#the-control-panel-control) and [docs/WORKFLOW.md](docs/WORKFLOW.md#7-walk-test-checklist).
2. **Event machine** with enough GPU memory (Amir's laptop runs TouchDesigner on a 256 MB integrated chip).
3. **Music** (Daria): `person2` is still about 10 dB louder than the others, and the five files differ in length by up to 6 s ([td/README.md](td/README.md#music-audio)).
4. After the event setup is final: remove the older trackers (`floor_tracker.py`, `zone_tracker.py`, `web_view.py`) from the network and the repo.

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
