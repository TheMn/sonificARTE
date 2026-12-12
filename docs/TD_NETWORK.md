# The TouchDesigner network

## Current network (since 10 Dec)

```
ndiin1 (NDI In TOP) ── OAK-D Pro over NDI from its host box (192.168.50.1; settings page on port 8080)
  └► foyer_tracker (Container COMP, td/components/foyer_tracker.tox) ── person detector (ONNX, CPU),
  │     one draggable area (ROI) per lane; output CHOP out_zones: presence, s0..s3
  └► filter1 (Filter CHOP, Gaussian, 4 s)
control (Base COMP, the control panel) ── reads filter1 s0..s3; per person Camera or Manual
  │     (Away / Outer / Middle / Inner ring), Victory auto / on / off, master volume, buttons
  │     inside: levels → smooth (Lag), victory_raw → victory (Lag) → out (s0..s3, victory)
  ├► audiofilein1..4 volume = control/out s0..s3; audiofilein5 volume = control/out victory
  │     (WAVs in td/audio, Git LFS) → audiodevout1 (volume = control's Master volume)
  └► painting (GLSL TOP, scripts/painting_reveal.frag) ← painting_pale, painting_vivid, painting_masks
        uLevels = s0..s3, uVictory = victory ► window1 (the projector)
```

`td/scripts/setup_show.py` builds `control`, the painting and the audio settings; see [td/README.md](../td/README.md#the-control-panel-control). The older trackers below are still in the `.toe` but switched off: `execute1` inactive, `script1`, `debug_view` and `web_view` bypassed.

The rest of this page is the history: Gaz's network from late Nov – early Dec.

---

## What Gaz built in TouchDesigner (late Nov – early Dec)

This summarises Gaz's sessions with Claude (late Nov – early Dec). The full chat, mostly in Russian, is in [reference/gaz-claude-chat.txt](reference/gaz-claude-chat.txt). Gaz built a **complete network of their own**: camera, tracking, audio and a projector view. It does **not** use the repo's `zone_tracker.py`. The script files Gaz's Claude made are not in the repo yet; they live inside Gaz's `.toe` and on Gaz's Mac. The `.toe` in the repo is an older save, with the colour-marker tracker. So the repo has its own version of v4, [`td/scripts/floor_tracker.py`](../td/scripts/floor_tracker.py) (below).

## The network (final version in the chat: "v4, no markers")

```
ndiin1 (NDI In TOP) ── OAK-D Pro camera over NDI, RGB preset "Latenza minima colore · RGB 720p60"
  └► res1 (Resolution TOP, 320 × 180)
script1 (Script CHOP) ── script1_callbacks = script1_nomarker_v4.py, reads res1 by name (no input wire)
  │   uses calib_points (Table DAT, filled by the script)
  │   outputs vol1 vol2 vol3 vol4 victory count, p{i}lane p{i}ring p{i}fx p{i}fy, changed
  └► lag1 (Lag CHOP, Lag 0.5 / 0.5) ── smooth fades
audiofilein1..5 (Audio File In CHOP) ── person1.wav … person4.wav, victory_all.wav
  │   Play On, Play Mode Sequential, Repeat On (= loop), Fade In/Out On
  │   Volume (expression): op('lag1')['vol1'] … op('lag1')['vol4'], op('lag1')['victory']
  └► math1 (Math CHOP: Combine CHOPs = Add, Multiply = 0.5) ► audiodevout1 (Audio Device Out CHOP)
web_view (Script TOP, web_view_callbacks = web_view_script_top.py; repo version: td/scripts/web_view.py) ── live fan drawing for the projector:
  │   lanes in 4 colours, a dot per person, the occupied cell lit, the inner ring flashing gold on VICTORY
  └► window1 (Window COMP: Operator = web_view, Monitor = projector, Borders Off)
execute1 (Execute DAT, Frame Start On) ── onFrameStart: op('script1').cook(force=True); op('web_view').cook(force=True)
```

Earlier versions in the chat (v1 colour markers with `script_camera`, v2 `area_corners`, v3 colour markers + fan) were replaced by v4. If `script_camera`, `script_camera_callbacks` or `area_corners` are still in the `.toe`, they are leftovers.

## How v4 tracks people

- **Empty floor first.** `op('/project1/script1_callbacks').module.capture_background()` stores the empty floor. Every frame is compared with it, and pixels that changed mean someone is there.
- **The lane is the person.** The fan has 4 lanes. Whoever stands in lane *i* plays `person{i}`, so nobody needs a marker or an identity. The foot position is the lowest changed point in the lane.
- **The ring sets the volume:** inner ring 100 %, middle 60 %, outer 30 %.
- **VICTORY:** all 4 lanes have someone in the **inner** ring.
- **Calibration.** One person stands on each floor marker in turn, with everyone else out of view, and the script records each point. Example for M1–M4:
  ```python
  op('/project1/script1_callbacks').module.record_point(1, -2, 1)
  ```
  Then `record_point(2, 2, 1)`, `record_point(3, 2, 3)` and `record_point(4, -2, 3)`.
- **Tuning:**
  - `DIFF_THRESHOLD`: raise it (e.g. 0.18) if the empty floor shows changes, lower it (e.g. 0.08) if people are missed;
  - `RING_RADII = [1.3, 2.7, 4.0]`;
  - lane angles from −60° to +60° in 30° steps.
- **Debugging:** a `debug_view` Script TOP that runs `mod('script1_callbacks').debug_image()` shows changed pixels in red and the feet in green.
- **Requirements:**
  - turn off auto exposure and auto white balance in the OAK-D app;
  - after `capture_background()`, don't move the camera, the lights or any objects in the zone, or capture again;
  - only one person per lane is seen.
- **Status at the end of the chat:** tested only on a simulated camera, not yet with the real camera and people.

## The floor layout (the 30 Nov image)

[`images/floor-layout-plan-2026-11-30.jpg`](images/floor-layout-plan-2026-11-30.jpg) is a **plan** that Gaz's Claude drew on a camera photo. It is not a live calibration. It shows where to put the tape.

- **Units are floor tiles.** 1 unit = the distance between neighbouring white diamonds on the floor, so no tape measure is needed.
- **Apex C (0, 0)** is the diamond in the bottom row, in the middle of the camera image. The camera can't see the floor right under the screen, so the apex sits where the floor becomes visible.
- **5 lines from C**, ending at (−3.5, 2), (−2, 3.5), (0, 4), (2, 3.5), (3.5, 2). That is −60° to +60° in 30° steps.
- **3 arcs** at 1.3, 2.7 and 4 tiles. The outer arc reaches almost to the first row of tables.
- **Markers:** M1 (−2, 1), M2 (2, 1), M3 (2, 3), M4 (−2, 3), all on diamonds.
- **Lane 1 is on the left as seen from the screen** (the camera image's left), which is the visitor's right.
- **Before capturing the empty floor:**
  - remove the blue table on the left;
  - switch off or cover the blue light on the right;
  - turn off the camera's auto exposure.

`td/zones_config.json` uses the same layout, so both trackers can be tested on the same tape.

## Audio

Gaz's Claude made loudness-matched WAV copies of the five tracks (`sonificarte_normalized.zip`), and the network uses those. The MP3s in `td/audio/` are the originals. Normalising doesn't undo the clipping in `person2`; that needs a re-export from Daria.

## The repo's version of v4: `floor_tracker.py`

The v4 code itself isn't in the shared chat ("Files hidden when shared"), so the repo has its own version, built from the chat's description. It goes into `script1_callbacks` in place of v4 ([MAC_GUIDE.md](MAC_GUIDE.md) part 5).

- **The same commands:** `capture_background()`, `record_point(n, x, y)`, `debug_image()`.
- **The same output channels:** `vol1..vol4`, `victory`, `count`, `p{i}lane`, `p{i}ring`, `p{i}fx`, `p{i}fy`, `changed`, plus `calibrated` and `background`.
- **The same idea:** compare with the empty floor; the lane is the person; the ring sets the volume.
- **What's different:**
  - It reads its settings and calibration from `td/zones_config.json`, shared with `zone_tracker.py`.
  - It saves the empty floor to `td/background_floor.npy`.
  - It evens out overall brightness before comparing, so a change in the projected colour doesn't look like people.
  - Feet that straddle a lane line count in one lane only.
  - It needs only numpy.
- **Tests:** `tests/test_floor_tracker.py`, with a simulated camera, including a person on a lane line and a global change in light.

## Two trackers: which one to use

| | Background difference (Gaz's v4, `floor_tracker.py`) | Repo `zone_tracker.py` (MediaPipe pose) |
|---|---|---|
| State | Wired to the audio (`script1` → `lag1`) and the projector view. Not yet tried with the real camera and people. | Ran inside TouchDesigner on 27 Nov (skeleton and `people` count). Not wired to the audio. |
| Finds people by | pixels that differ from the empty floor | body pose, using the feet |
| Strong points | light on CPU, no extra Python packages | ignores changes in light and shadows; several people in one sector |
| Weak points | **changes in light**: projector spill, shadows, the painting changing colour; objects moved; one person per lane | dim light and small, far-away people; uses more CPU (43 FPS on Gaz's Mac); feet must be visible |
| VICTORY | all 4 lanes in the inner ring | all 4 sectors occupied, any ring |
| Volume | 100 / 60 / 30 % by ring | the same steps (`volume.mode = rings` in the config) |

**The main risk for v4:** when the painting turns from pale to vivid red, the projector's light on the floor and on people changes too, and that can look like movement. Test this first in the room.

**Recommended plan:**
1. Keep Gaz's network as the base. It's the only one wired end to end. Run `floor_tracker.py` in `script1` until Gaz's v4 file is in the repo.
2. In the room, test it with the checklist in [WORKFLOW.md §7](WORKFLOW.md#7-walk-test-checklist), including a painting change with no one on the floor.
3. If it misfires, feed `lag1` from the repo tracker instead, and leave everything after `lag1` unchanged:
   1. Add the repo Script TOP (`zone_tracker.py`) next to the network. It needs its own name, since `script1` is taken.
   2. Read its `zone_data` table with a **DAT to CHOP**.
   3. Rename the channels with a **Rename CHOP**: `zone1_vol … zone4_vol` → `vol1 … vol4`, and `complete` → `victory`.
   4. Connect the result to `lag1`.

   `web_view` reads `p{i}lane`, `p{i}ring` and `p{i}fx`/`p{i}fy` from `script1`, so it would need a small change. The repo tracker's own overlay image can stand in meanwhile.
4. Agree on VICTORY as a team: "everyone is in" (any ring) or "everyone came close" (inner ring).

## To collect from Gaz

- [ ] The newest `.toe`. It holds all the DAT code.
- [ ] The script files: `script1_nomarker_v4.py`, `web_view_script_top.py` and the `execute1` code. Exporting the DATs from the `.toe` also works (see [MAC_GUIDE.md](MAC_GUIDE.md) part 5).
- [ ] The normalised WAVs from `sonificarte_normalized.zip`. Commit them to `td/audio/` through Git LFS.
- [ ] How MediaPipe/OpenCV were installed on Gaz's Mac, in case the repo tracker is tested on Yeliza's MacBook.

On Yeliza's MacBook, point every `audiofilein` *File* parameter to `audio/…`, a path relative to `td/`. Paths from Gaz's Mac (`/Users/…`) won't exist there.
