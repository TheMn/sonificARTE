# td/: the TouchDesigner project folder

Open `sonificarte.toe` from this folder. TouchDesigner's `project.folder` is this folder, and the Script TOP loads its files relative to it.

| File | Owner | What |
|---|---|---|
| `sonificarte.toe` | Gaz | The TouchDesigner project. It is binary, so only Gaz edits it. |
| `scripts/floor_tracker.py` | Amir | Empty-floor tracker for `script1` (the repo's version of Gaz's v4): writes `vol1..vol4`, `victory` and the other channels `lag1` reads. See [docs/TD_NETWORK.md](../docs/TD_NETWORK.md). |
| `scripts/web_view.py` | Amir | The projector view of the fan (Script TOP `web_view`), reading `script1`. |
| `scripts/from_toe/` | Gaz | Code exported from the `.toe`, kept as a reference. |
| `scripts/zone_tracker.py` | Amir | The repo's MediaPipe tracker (Script TOP), writes the `zone_data` table. Gaz's own tracker is still inside the `.toe` (see [docs/TD_NETWORK.md](../docs/TD_NETWORK.md)). |
| `zones_config.json` | Amir | Floor layout, calibration and tracker settings. TouchDesigner reloads it within a second of a change. |
| `background_floor.npy` | | The captured empty floor, made in the room. Not in git. |
| `pose_landmarker_lite.task` | | MediaPipe pose model (lite) |
| `audio/` | Daria | The composed music (below) |
| `components/foyer_tracker.tox` | (helper) | The person tracker used in the room: ONNX detector, draggable ROI per lane, outputs `presence`, `s0..s3` |
| `images/` | Aiko | The two paintings and the four dancer masks |

## Music: `audio/`

Composed by Daria. The network plays the **WAVs** (48 kHz, 16-bit, stereo, re-exported on 11 Dec, stored with Git LFS); the MP3s are the older originals, kept as a fallback.

| File | Plays when | Volume | Length |
|---|---|---|---|
| `sonificarte_person1.wav` | someone is in lane 1 (orange) | `op('filter1')['s0']` | 4:41 |
| `sonificarte_person2.wav` | someone is in lane 2 | `op('filter1')['s1']` | 4:35 |
| `sonificarte_person3.wav` | someone is in lane 3 | `op('filter1')['s2']` | 4:36 |
| `sonificarte_person4.wav` | someone is in lane 4 (pink) | `op('filter1')['s3']` | 4:36 |
| `sonificarte_victory_all.wav` | all 4 lanes in their inner ring | `op('victory')['victory']` | 4:35 |

To get the WAVs after cloning: `git lfs install` once per machine, then `git lfs pull`. Without them, Git leaves ~130-byte pointer files and `scripts/setup_painting.py` falls back to the MP3s.

**How the network plays them:**
- One **Audio File In CHOP** per file (`audiofilein1..5`): Play On, Repeat On (= loop). All five play all the time, and only their volumes change.
- `foyer_tracker` → `filter1` (Filter CHOP, 4 s) gives `s0..s3`: 1.0 in the inner ring, about 0.78, 0.45 and 0 further out.
- If the tracks drift apart, select all five and pulse *Cue* together.

The victory file is a separate track, not a mix of the four layers. Playing all four layers at full volume does not reproduce it.

**Still to check in the audio**, for Daria (measured on the 11 Dec WAVs):
- **Lengths still differ:** 274.6 s to 280.6 s. Looped separately, the layers drift apart a little more on every loop. Exporting all five with the same start and the same length, trimmed to whole bars, keeps them together.
- **`person2` is no longer clipped** (peak 0.96), but it is still louder: RMS −12 dBFS against −22 to −28 dBFS for the others. If it drowns the other layers in the room, lower `audiofilein2`'s volume (for example `op('filter1')['s1'] * 0.4`) or re-export it.

## Painting: `images/`

The two versions of Matisse's *Dance*, both letterboxed to 1280×720 with the painting at the same place and size (1080×720). 1280 is the largest size the free Non-Commercial licence allows.
- `images/dance_pale.jpg`: the first version (*Dance (I)*, 1909), shown while nobody plays.
- `images/dance_vivid.jpg`: the final, saturated red version (*Dance*, 1910).
- `images/masks/mask_person1..4.png`: one soft greyscale mask per dancer (white = that dancer, in both versions). Person 1 is the dancer on the left, person 4 the one on the right, as in the team's guide. The fifth dancer, at the front, belongs to VICTORY.

**Person by person:** each visitor turns their own dancer vivid, gradually as they walk in (fully vivid in the inner ring). When all four are in their inner rings, VICTORY turns the whole painting vivid, including the fifth dancer, the sky and the hill.

`scripts/setup_painting.py` builds it. Run it from the Textport (again after any change; it reuses the nodes):

```python
exec(open(project.folder + '/scripts/setup_painting.py').read())
```

It makes:
- `victory_raw` (1 while all 4 lanes are in their inner ring, from `filter1`) → `victory` (Lag CHOP: 1.5 s in, 3 s out);
- `painting_pale`, `painting_vivid`, `mask_person1..4` → `painting`, a GLSL TOP running `scripts/painting_reveal.frag` (copied into the `painting_shader` DAT) with the uniforms `uLevels` = `s0..s3` and `uVictory` = `victory`;
- `audiofilein5` (the victory track) follows `victory`, `audiofilein1..5` play the WAVs, and `window1` (the projector) shows `painting`.

To change a dancer's region, repaint its mask in any image editor (1280×720, greyscale), or edit the polygons in `tools/make_painting_masks.py` and run it. `--preview preview.jpg` writes the reveal in steps.

## Saving

Save as `sonificarte.toe` in this folder before committing. Numbered saves (`sonificarte.11.toe`) and `Backup/` are ignored by git.
