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
| `images/` | Aiko | Painting versions (to add) |

## Music: `audio/`

Composed by Daria. All files are MP3, 320 kbps, 48 kHz, stereo.

| File | Plays when | Driven by | Length |
|---|---|---|---|
| `sonificarte_person1.mp3` | someone stands in sector 1 | `zone1_vol` | 4:40 |
| `sonificarte_person2.mp3` | someone stands in sector 2 | `zone2_vol` | 4:35 |
| `sonificarte_person3.mp3` | someone stands in sector 3 | `zone3_vol` | 4:36 |
| `sonificarte_person4.mp3` | someone stands in sector 4 | `zone4_vol` | 4:36 |
| `sonificarte_victory_all.mp3` | the circle is complete (all 4 sectors) | `complete_fade` | 4:35 |

Sector (lane) 1 is on the left as seen from the screen, which is the visitor's right.

**How Gaz's network plays them** (details in [docs/TD_NETWORK.md](../docs/TD_NETWORK.md)):
- One **Audio File In CHOP** per file (`audiofilein1..5`): Play On, Play Mode Sequential, Repeat On (= loop), Fade In/Out On. All five play all the time, and only their volumes change.
- *Volume* is an expression: `op('lag1')['vol1']` … `op('lag1')['vol4']`, and `op('lag1')['victory']` for the victory track.
- `math1` (Combine CHOPs = Add, Multiply = 0.5) → `audiodevout1`.
- If the tracks drift apart, select all five and pulse *Cue* together.
- Gaz uses loudness-matched WAV copies (`person1.wav` … `victory_all.wav`) made by their Claude. Add them here through Git LFS, and set each *File* to a path relative to this folder, e.g. `audio/person1.wav`.

The victory file is a separate track, not a mix of the four layers. Playing all four layers at full volume does not reproduce it.

**Things to fix in the audio**, for Daria (found by analysing the files on 4 Dec):
- **The files have different lengths:** 274.7 s to 279.9 s of audio, with 0.3–3 s of silence at the end. Looped separately, they will drift apart a little more on every loop, and the silent tails leave gaps. Export all five from the same project with the **same start point and the same length**, trimmed to whole bars, so they loop together.
- **`sonificarte_person2.mp3` is clipped.** About 9 % of its samples are at full scale, and it is about 15 dB louder than the other layers, so it will distort and drown the others. Re-export it at a level similar to the others.
- Larger re-exports in `.wav`/`.aif` are stored with Git LFS (see `.gitattributes`). Run `git lfs install` once on each machine before adding them.

## Painting: `images/`

The two versions of Matisse's *Dance*, both letterboxed to 1280×720 with the painting at the same place and size (1080×720). 1280 is the largest size the free Non-Commercial licence allows, so they cross-fade cleanly:
- `images/dance_pale.jpg`: the first version (*Dance (I)*, 1909), shown while the circle is incomplete.
- `images/dance_vivid.jpg`: the final, saturated red version (*Dance*, 1910).

`scripts/setup_painting.py` builds the cross-fade. Run it once from the Textport:

```python
exec(open(project.folder + '/scripts/setup_painting.py').read())
```

It makes `victory_raw` (1 while all 4 lanes are in their inner ring, from `filter1`) → `victory` (Lag CHOP: 1.5 s in, 3 s out), and `painting_pale` + `painting_vivid` → `painting` (Cross TOP, Cross = `victory`). It also points `audiofilein5` (the victory track) and `window1` (the projector) at them.

## Saving

Save as `sonificarte.toe` in this folder before committing. Numbered saves (`sonificarte.11.toe`) and `Backup/` are ignored by git.
