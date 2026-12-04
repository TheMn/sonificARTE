# td/: the TouchDesigner project folder

Open `sonificarte.toe` from this folder. TouchDesigner's `project.folder` is this folder, and the Script TOP loads its files relative to it.

| File | Owner | What |
|---|---|---|
| `sonificarte.toe` | Gaz | The TouchDesigner project. It is binary, so only Gaz edits it. |
| `scripts/zone_tracker.py` | Amir | Script TOP callbacks: tracking and floor zones, writes the `zone_data` table |
| `zones_config.json` | Amir | Calibration and zone sizes. TouchDesigner reloads it within a second of a change. |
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

Sector 1 is the visitor's far left and sector 4 the far right, for someone facing the painting.

**Suggested TouchDesigner wiring:**
- One looping **Audio File In CHOP** per file. All five play all the time, and only their volumes change, so the layers stay in time with each other.
- Each layer's volume = `zone{i}_vol × (1 − complete_fade)`.
- The victory track's volume = `complete_fade`. When the circle completes, the four layers cross-fade into the full composition over about 3 s, while the painting turns vivid.
- Mix everything and send it to the **Audio Device Out CHOP** (2 speakers, stereo).

The victory file is a separate track, not a mix of the four layers. Playing all four layers at full volume does not reproduce it.

**Things to fix in the audio**, for Daria (found by analysing the files on 4 Dec):
- **The files have different lengths:** 274.7 s to 279.9 s of audio, with 0.3–3 s of silence at the end. Looped separately, they will drift apart a little more on every loop, and the silent tails leave gaps. Export all five from the same project with the **same start point and the same length**, trimmed to whole bars, so they loop together.
- **`sonificarte_person2.mp3` is clipped.** About 9 % of its samples are at full scale, and it is about 15 dB louder than the other layers, so it will distort and drown the others. Re-export it at a level similar to the others.
- Larger re-exports in `.wav`/`.aif` are stored with Git LFS (see `.gitattributes`). Run `git lfs install` once on each machine before adding them.

## Painting: `images/`

The two versions of Matisse's *Dance*:
- `images/dance_pale.jpg`: the first version (*Dance (I)*, 1909), shown while the circle is incomplete.
- `images/dance_vivid.jpg`: the final, saturated red version (*Dance*, 1910).

Cross-fade between them with `complete_fade` (0 = pale, 1 = vivid), e.g. with a **Cross TOP** whose *Cross* parameter is `op('zone_chop')['complete_fade']`, where `zone_chop` stands for the DAT to CHOP that reads `zone_data`.

## Saving

Save as `sonificarte.toe` in this folder before committing. Numbered saves (`sonificarte.11.toe`) and `Backup/` are ignored by git.
