# sonificARTE: how Software and TouchDesigner work together

> **Update (Dec):** this workflow was written around the repo's MediaPipe tracker. Meanwhile Gaz built a complete network with a different tracker. See **[TD_NETWORK.md](TD_NETWORK.md)** for what exists and which tracker to test first. The file flow (§5) and the walk test (§7) apply to both.

**Amir: Software.** Tracking, floor zones, calibration and the data contract.
**Gaz: TouchDesigner.** The TD network, camera, music layers, painting, projection and the final preview.

The rest of the team: **Daria** (music), **Aiko** (digital art and painting visuals), **Yeliza** (hardware: the MacBook, cameras, projector, speakers), **Laura** (documentation) and **Mahshid** (testing). See the [README](../README.md#team).

Amir's code runs **inside** Gaz's TouchDesigner project as a Script TOP, so there is only one program at the show. Amir never edits the `.toe` file, and Gaz never edits the Python code. They exchange files through this GitHub repo.

## 1. Who owns what

| | Amir (Software) | Gaz (TouchDesigner) |
|---|---|---|
| Files | `td/scripts/zone_tracker.py`, `td/zones_config.json`, `tools/`, `tests/`, this document | the `.toe` / `.tox` files, music stems, painting images |
| Camera → people | MediaPipe pose detection, finding each person's feet | camera hardware, mounting, the Camera TOP |
| People → zones | floor calibration, sector/ring geometry, debouncing, volume curve | taping the real floor, measuring the marker positions |
| Zones → experience | delivers the `zone_data` table (the contract below) | maps `zone_data` to music layer volumes and the pale → vivid painting fade |
| Show | tuning `zones_config.json` on site | projector, speakers, final preview / recording |

## 2. Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    participant A as Amir<br/>(Software)
    participant R as GitHub repo<br/>sonificARTE
    participant G as Gaz<br/>(TouchDesigner)

    Note over A,G: Phase 1: agree on the contract
    A->>G: Proposal: zone_data outputs + floor coordinate system (this document)
    G-->>A: Node names (camera TOP, Script TOP), camera resolution,<br/>which music layer belongs to which sector

    Note over A,G: Phase 2: floor setup
    G->>G: Mount camera above the painting, tape 4 sectors + rings,<br/>stick 4 marker crosses (M1–M4) at measured spots
    G-->>A: Measurements (floor units): apex point, marker positions,<br/>sector angles, ring radii + a phone photo of the floor

    Note over A,G: Phase 3: first code drop
    A->>R: push zone_tracker.py, zones_config.json (measurements, not calibrated yet), model file
    R-->>G: pull the td/ folder
    G->>G: Paste the script into the Script TOP, wire the camera,<br/>put the .task + .json next to the .toe, press "Setup Parameters"
    G-->>A: calibration_frame.png ("Save calibration frame" button, empty floor)

    Note over A,G: Phase 4: calibration
    A->>A: tools/calibrate_zones.py: click M1–M4,<br/>check the yellow lines sit on the tape
    A->>R: push calibrated zones_config.json
    R-->>G: replace zones_config.json (TD reloads it by itself, no restart)

    Note over A,G: Phase 5: live, every frame inside TouchDesigner
    loop every frame
        G->>G: Camera TOP → Script TOP (Amir's code)
        Note over G: Amir's code writes the zone_data table<br/>+ an overlay image (zones, skeletons, feet)
        G->>G: DAT to CHOP → zoneN_vol drives music layer N,<br/>complete_fade drives the pale → vivid painting
    end

    Note over A,G: Phase 6: test and tune (repeat)
    G-->>A: screen recording of the overlay + zone_data, problems found<br/>(wrong zone, flicker, someone not detected)
    A->>R: tuned zones_config.json or script fix (tagged version, e.g. v0.2)
    R-->>G: pull and replace

    Note over A,G: Phase 7: final preview
    G->>G: Compose the preview: painting output + music<br/>+ Amir's overlay as a small inset for the demo
    G-->>A: preview recording (Movie File Out) + the music stems / painting versions used
    A->>A: Check against the spec: 1–4 people, closer = louder,<br/>4 sectors full = circle complete
    A-->>G: sign-off, or final fixes through the repo
```

## 3. The contract: what Gaz gets from Amir's code

### Inputs Amir's code expects from Gaz

| Input | Where | Notes |
|---|---|---|
| Camera image | Script TOP input 1 (or the TOP named in `CAMERA_TOP`, default `null17`) | camera above the painting, angled down at the floor. Visitors' **feet must be visible**. |
| `pose_landmarker_lite.task` | next to the `.toe` file | the MediaPipe model, already in `td/` |
| `zones_config.json` | next to the `.toe` file | written by Amir. Gaz only copies it. |

### Outputs Gaz gets from Amir's code

1. **The Script TOP image:** the camera picture with the real floor zones, skeletons and feet drawn on it. It can be switched off with the *Show zones overlay* toggle.
2. **The `zone_data` Table DAT**, created next to the Script TOP. Turn it into channels with a **DAT to CHOP** (*Output: Channel per Row*, *First Column is Names*).

| Channel (i = 1..4) | Range | Use it for |
|---|---|---|
| `zone{i}_on` | 0 / 1 | layer i plays (someone is standing in sector i) |
| `zone{i}_vol` | 0 … 1 | layer i volume. Closer to the painting = louder. Already smoothed, 0 when empty. |
| `zone{i}_ring` | 0, 1, 2, 3 | which ring the nearest person stands in (1 = nearest the painting, 0 = empty) |
| `zone{i}_dist` | floor units | distance of that person from the apex point |
| `zones_on` | 0 … 4 | how many layers are playing |
| `people` | int | how many people the camera sees, inside or outside the zones |
| `complete` | 0 / 1 | all 4 sectors are occupied: the circle is complete |
| `complete_fade` | 0 … 1 | ramps up over 3 s while complete and back down when not. Feed it into the cross-fade from the pale to the vivid painting. |
| `calibrated` | 0 / 1 | 0 means the zones are not calibrated yet, so no layer will play |

For compatibility, the script also keeps the previous `scriptOp.store('zones', [...])` list of 4 booleans.

### Buttons on the Script TOP (*sonificARTE* page, after "Setup Parameters")

- **Show zones overlay:** draw the zones on the image, or not.
- **Save calibration frame:** writes `calibration_frame.png` next to the `.toe`. Send this file to Amir.
- **Reload zones_config.json:** forces a reload. The script also reloads the file automatically when it changes.
- **Reset zone state:** sets all zones to off.

## 4. Floor zones: real floor units instead of image lines

The first script drew a fixed fan of lines on the **camera image**. Because the camera looks at the floor at an angle, those lines don't match the tape on the floor, and a step towards the painting doesn't cover the same number of pixels everywhere.

Now the zones are defined **on the floor**, in floor units (floor tiles in the current layout). Four taped calibration markers tell the script how the camera image maps onto the floor.

```
                  PAINTING (wall)          camera above it, looking down at the floor
   ───────────────────●───────────────────
                     apex C (0, 0)
            sector 1 / sector 2 | sector 3 \ sector 4      +x → right, as seen from the screen
                    /  ring 1   |   ring 1  \              +y ↓ into the room
                   /   ring 2   |   ring 2   \
                  /    ring 3   |   ring 3    \
     M4 ✚ (-2, 3)                         M3 ✚ (2, 3)
     M1 ✚ (-2, 1)                         M2 ✚ (2, 1)       (floor tiles, from the 30 Nov plan)
```

![Floor layout plan drawn on a camera photo, 30 Nov](images/floor-layout-plan-2026-11-30.jpg)

- **Origin C:** the apex point on the floor in front of the painting.
- **Units:** floor tiles, where 1 unit is the distance between neighbouring white diamonds. Any unit works if the markers and rings use the same one.
- **x:** to the right as seen from the screen (the visitor's left). **y:** away from the screen.
- **Sector 1** is on the left as seen from the screen and in the camera image. For a visitor facing the painting, that is their right. This matches Gaz's lane numbering.
- `zones.sector_edges_deg`: 5 angles give 4 sectors. 0° is straight out from the painting. Now `[-60, -30, 0, 30, 60]`.
- `zones.ring_edges_m`: distances from the apex. Now `[0.0, 1.3, 2.7, 4.0]`, which gives 3 rings, as in Gaz's layout.
- `volume`: now `rings`, with `ring_levels` 100 / 60 / 30 % as in Gaz's network. `continuous` fades smoothly from `near` to `far` instead.

### Calibration in 5 steps

1. **Gaz** sticks 4 crosses of coloured tape on the floor, spread wide across the area and **visible to the camera**, not in a straight line. Measure each one from the apex: *x* sideways and *y* away from the screen. Floor tiles work as the unit.
2. **Gaz** sends the 4 measurements to Amir, who puts them in `calibration.floor_points_m` in the order M1, M2, M3, M4.
3. **Gaz** clears the floor and presses **Save calibration frame**, then sends `calibration_frame.png`.
4. **Amir** runs (after `pip install -r requirements-dev.txt`):
   ```bash
   python tools/calibrate_zones.py calibration_frame.png --config td/zones_config.json
   ```
   Then **Amir** clicks M1 to M4, checks that the yellow lines lie on the tape, and presses `s` to save. The tool can also run without a window: `--points "x,y x,y x,y x,y" --preview preview.png`.
5. **Amir** commits `td/zones_config.json`. Because the `.toe` sits in the same `td/` folder, TouchDesigner picks it up within a second.

If the camera moves, only steps 3–5 need repeating. The tape and the measurements stay the same. When the installation moves to another room, all 5 steps are needed.

## 5. How files move

- **The repo is the source of truth.** `main` always holds a version that works in TouchDesigner.
- Gaz works in TouchDesigner and sends Amir the saved project, together with any `zones_config.json`, audio or image changes. **Amir commits them** on a branch and opens a pull request. Gaz can also commit directly with GitHub Desktop.
- Before sending the project, Gaz saves it as `sonificarte.toe` (no number) so the repo keeps one project file. Numbered saves and `Backup/` are ignored.
- Amir changes `td/scripts/zone_tracker.py` and `td/zones_config.json` the same way: branch → pull request → `main`. If the callbacks DAT is synced to `scripts/zone_tracker.py`, Gaz gets code updates just by pulling or copying the `td/` folder.
- Amir tags versions that work in the room (`v0.1`, `v0.2`, …).
- **The `zone_data` channel names are a contract.** Renaming or removing a channel breaks Gaz's network. Change them only together, and update section 3 in the same pull request.
- Problems go into GitHub issues, with a screenshot of the overlay and the `zone_data` table.
- Tests run without TouchDesigner:
  ```bash
  python -m unittest discover tests
  ```

## 6. Open questions

- Layer mapping: the files are named `person1`–`person4`. Now layer *i* belongs to sector *i*. The alternative is arrival order (the first visitor always hears `person1`), which would need a small change in the script. See `td/README.md`.
- Volume steps: the proposal sketch has bands at 100 / 75 / 50 / 25 % and 0 % outside. The config now fades smoothly from 100 % to 25 %. Set `volume.mode` to `rings` (with `ring_levels`) to match the sketch.
- Two people in one sector: now the nearest one sets the volume and the layer just plays.
- A 5th visitor: the script tracks up to `tracking.num_poses` = 4 people, so a 5th may push someone out. It can be raised to 5 or 6 at some cost in frame rate.
- The ceiling option from the project brief: MediaPipe Pose needs to see people from the side, so a straight-down ceiling camera would need a different detector (blob or person detection). We use the angled camera above the painting.
- Frame rate: MediaPipe inside TouchDesigner gave about 43 FPS on Gaz's laptop. If it drops much lower in the room, the tracking can move to a separate process that sends the same `zone_data` values over OSC, with no change for Gaz.

## 7. Walk-test checklist

Mahshid runs this test in the room and reports problems as GitHub issues, with a screenshot of the overlay and the `zone_data` table. Watch the `zone_data` table while people walk through the zones:

- [ ] `calibrated` = 1, and the yellow lines lie on the tape.
- [ ] One person in each lane turns on the right layer (lane 1 = left as seen from the screen).
- [ ] Switching the painting from pale to vivid with nobody on the floor turns nothing on (this matters most for Gaz's tracker).
- [ ] Walking towards the painting raises `zone{i}_vol`, and walking away lowers it.
- [ ] Stepping out of the fan turns the zone off after about 1 second, with no flicker while standing still.
- [ ] Two people in one sector: the layer stays on and follows the nearer person.
- [ ] All 4 sectors full sets `complete` = 1, `complete_fade` rises to 1 over about 3 s, and the painting turns vivid.
- [ ] Someone leaves: `complete_fade` falls back and the painting turns pale again.
- [ ] Feet hidden behind another person: check how often it happens with 4 people and whether the 1 s hold covers it.

## References

- Gaz's TouchDesigner sessions with Claude: <https://claude.ai/share/d1e20dd0-8d79-4685-ad2f-2275f142c8cc>
- MediaPipe Pose Landmarker: <https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker>
