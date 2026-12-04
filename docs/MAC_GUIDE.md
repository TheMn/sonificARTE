# Working on Yeliza's MacBook

Yeliza's MacBook runs TouchDesigner for the installation. A guide for Amir: moving from Windows to the Mac, cloning the repo, and the first steps in TouchDesigner for this project. Work through it once in order. After that, part 6 is the daily routine.

## 1. Mac basics for a Windows user

| Windows | Mac |
|---|---|
| Ctrl + C / V / S / Z | **Cmd** + C / V / S / Z |
| Alt | **Option** (⌥) |
| Backspace | Delete |
| Delete | fn + Delete |
| Right-click | two-finger click on the trackpad, or Ctrl + click |
| Start menu / search | **Cmd + Space** (Spotlight), then type the app name |
| File Explorer | **Finder** |
| `C:\Users\Amir\Documents` | `/Users/<name>/Documents`, or `~/Documents` (`~` = home folder) |
| Show hidden files | in Finder: **Cmd + Shift + .** |
| Type a folder path | in Finder: **Cmd + Shift + G** |
| Screenshot | **Cmd + Shift + 4** (area) or **Cmd + Shift + 5** (options). Screenshots go to the Desktop. |
| PowerShell / cmd | **Terminal** (Cmd + Space → "Terminal") |

Useful Terminal commands: `pwd` (where am I), `ls -la` (list files), `cd folder`, `cd ..`, `open .` (open the current folder in Finder), `open file.toe` (open a file with its app).

## 2. One-time setup

Open Terminal.

1. **Git.** Check whether it's installed:
   ```bash
   git --version
   ```
   If macOS offers to install the "command line developer tools", accept. That installs `git` and `python3`.

2. **Signing in to GitHub.** It's Yeliza's laptop, so keep your account separate:
   - Easiest: install **GitHub Desktop** (desktop.github.com), sign in with *your* account, and clone with it (File → Clone Repository → `TheMn/sonificARTE`). Sign out again at the end (GitHub Desktop → Settings → Accounts).
   - Or use Terminal with HTTPS. When `git push` asks for a password, paste a **personal access token** (GitHub → Settings → Developer settings → Personal access tokens), not your password. macOS saves the token in the keychain. Remove it at the end in **Keychain Access** (search "github.com").

3. **Clone the repo** (skip this if you cloned with GitHub Desktop):
   ```bash
   cd ~/Documents
   ```
   ```bash
   git clone https://github.com/TheMn/sonificARTE.git
   ```
   ```bash
   cd sonificARTE
   ```

4. **Make your commits show your name, not Yeliza's.** This applies to this repo only:
   ```bash
   git config user.name "Amirhossein Mahdinejad"
   ```
   ```bash
   git config user.email "TheMn@users.noreply.github.com"
   ```

5. **The Python environment for the tests and the calibration tool.** This is separate from TouchDesigner's own Python:
   ```bash
   python3 -m venv .venv
   ```
   ```bash
   .venv/bin/pip install -r requirements-dev.txt
   ```
   ```bash
   .venv/bin/python -m unittest discover tests
   ```
   The last command should end with `OK`.

6. **MediaPipe and OpenCV for TouchDesigner (only needed to try the repo's MediaPipe tracker).** Gaz's network (part 4) doesn't use MediaPipe. The repo script adds `~/td_python_libs` to TouchDesigner's import path. That folder exists on Gaz's Mac, but probably not on Yeliza's, so install it once:
   1. In TouchDesigner, open the Textport (**Dialogs → Textport and DATs**) and check the version with `import sys; print(sys.version)`. TouchDesigner 2025 uses 3.11.
   2. If `python3.11 --version` doesn't work in Terminal, install Python 3.11 from python.org (macOS installer).
   3. Install the packages into that folder:
      ```bash
      python3.11 -m pip install --target ~/td_python_libs mediapipe opencv-python
      ```
   4. Restart TouchDesigner and test in the Textport:
      ```python
      import sys, os; sys.path.append(os.path.expanduser('~/td_python_libs')); import cv2, mediapipe; print(cv2.__version__, mediapipe.__version__)
      ```
   If `import cv2` fails with a numpy error, ask Gaz how they installed it on their Mac (it works there) and do the same.

**There are two Pythons on this Mac.** TouchDesigner has its own Python 3.11 built in, which runs `zone_tracker.py` inside the Script TOP, using the packages from step 6. The `.venv` from step 5 only runs the tests and the calibration tool.

## 3. TouchDesigner in 10 minutes

- **A project is a `.toe` file.** Open ours from the clone: `open td/sonificarte.toe`, or double-click it in Finder. Open it from the clone and not from a copy elsewhere: the script loads `zones_config.json` and the model from the folder of the open `.toe`.
- **The network editor** is the big area with boxes. Each box is an **operator** (OP), and wires carry data from left to right. Scroll or pinch to zoom, two-finger drag to pan, and press **H** to fit the whole network in view.
- **Operator families**, by colour and type:
  - **TOP**: images and video (camera, Script TOP, compositing);
  - **CHOP**: channels of numbers and audio (volumes, audio files);
  - **DAT**: text and tables (our script, the `zone_data` table);
  - **COMP**: containers;
  - SOP and MAT: 3D, not used here.
- **Click an operator** to see its **parameters** in the panel on the right.
- **Tab** opens the menu for adding a new operator.
- **Errors:** a node with a problem shows a red or yellow marker. Python errors and `print()` output appear in the **Textport**: menu **Dialogs → Textport and DATs**.
- **Referencing a value:** a parameter can be an expression, e.g. `op('zone_chop')['zone1_vol']`, which reads channel `zone1_vol` from the CHOP called `zone_chop`. This is how the zones drive volumes and the painting.
- **Saving:** Cmd + S. TouchDesigner may save a numbered copy (`sonificarte.1.toe`) and move the old one into `Backup/`. Before committing, use **File → Save As…** to save over `td/sonificarte.toe`. Git ignores the numbered copies and `Backup/`.

Gaz's network, with every operator name and what it does, is described in **[TD_NETWORK.md](TD_NETWORK.md)**. In short: `ndiin1` (camera) → `res1` → `script1` (tracking) → `lag1` → the volumes of `audiofilein1..5` → `math1` → `audiodevout1`, plus `web_view` → `window1` for the projector, and `execute1`, which updates them every frame. The timeline at the bottom must be **playing (▶)**, or nothing updates.

## 4. First session: bring Gaz's network into the repo

Gaz built the working network with their own tracker (see [TD_NETWORK.md](TD_NETWORK.md)). Its code lives inside the `.toe`, so the first job is to get it into git.

1. **Get the files from Gaz** (AirDrop or WhatsApp):
   - the newest `.toe`;
   - the normalised WAVs (`sonificarte_normalized.zip`);
   - if Gaz still has them, the `.py` files their Claude made.
2. Put the `.toe` in the clone as `td/sonificarte.toe` and the WAVs in `td/audio/`. The WAVs go through Git LFS. GitHub Desktop handles that by itself; in Terminal, run `git lfs install` once.
3. Open `td/sonificarte.toe` from the clone.
4. **Export the code from every DAT** to `td/scripts/from_toe/`. In the Textport, as one line:
   ```python
   import os; d0 = project.folder + '/scripts/from_toe'; os.makedirs(d0, exist_ok=True); [d.save(d0 + '/' + d.name + ('.tsv' if d.isTable else '.py')) for d in op('/project1').findChildren(type=DAT, depth=1)]
   ```
   If the network isn't at `/project1`, use the path shown at the top of the network editor. If the line fails, open each DAT (right-click → Edit Contents), copy everything, and paste it into a file in that folder.
5. **Fix the audio paths.** In each `audiofilein1..5`, set *File* to the file in `audio/`, e.g. `audio/person1.wav`. Paths from Gaz's Mac (`/Users/…`) don't exist on Yeliza's MacBook.
6. **Check that it runs.** Press ▶ on the timeline. `ndiin1` shows the camera (when the OAK-D is connected), `web_view` shows the fan, and the `lag1` channels change when someone walks in. With no camera connected, a Video Device In TOP with the Mac's camera can stand in for `ndiin1`.
7. **File → Save As…** → `td/sonificarte.toe`. Then commit the `.toe`, `td/scripts/from_toe/` and the WAVs on a branch (part 6). After that, ask Claude (part 7) to turn the exported scripts into clean files in `td/scripts/` and link the DATs to them with *Sync to File*.

## 5. Setting up in the room

The full reasoning is in [TD_NETWORK.md](TD_NETWORK.md). The order:

1. **Prepare the room and the camera:**
   - light the zone;
   - remove the blue table and switch off the blue light;
   - in the OAK-D app, choose the RGB preset "Latenza minima colore · RGB 720p60" and turn **off** auto exposure and auto white balance.
2. **Tape the floor** as in the [layout plan](images/floor-layout-plan-2026-11-30.jpg). The units are floor tiles:
   - apex C;
   - 5 lines from −60° to +60°;
   - arcs at 1.3, 2.7 and 4 tiles;
   - markers M1 (−2, 1), M2 (2, 1), M3 (2, 3), M4 (−2, 3).
3. **Capture the empty floor.** Everyone leaves the camera view, then type in the Textport:
   ```python
   mod('script1_callbacks').capture_background()
   ```
4. **Calibrate.** One person stands on each marker in turn, with everyone else out of view:
   ```python
   mod('script1_callbacks').record_point(1, -2, 1)
   ```
   Then `record_point(2, 2, 1)`, `record_point(3, 2, 3)` and `record_point(4, -2, 3)`.
5. **Check:**
   - `script1`'s `changed` channel is close to 0 on the empty floor;
   - `p1lane` and `p1ring` match where someone stands.
   - If the empty floor reads as changed, raise `DIFF_THRESHOLD`.
6. **Walk test** with Mahshid ([checklist](WORKFLOW.md#7-walk-test-checklist)). Also switch the painting from pale to vivid with nobody on the floor, and check that no lane turns on.

If v4 can't be made reliable, try the repo's MediaPipe tracker on the same tape. The steps are in [TD_NETWORK.md](TD_NETWORK.md#two-trackers-which-one-to-use) and its calibration in [WORKFLOW.md §4](WORKFLOW.md#calibration-in-5-steps).

## 6. Daily routine

```bash
cd ~/Documents/sonificARTE
```
```bash
git switch main && git pull
```
```bash
git switch -c amir/short-topic-name
```

Then work in TouchDesigner and the code. Save the project as `td/sonificarte.toe`, and run the tests:
```bash
.venv/bin/python -m unittest discover tests
```

Commit and push:
```bash
git add -A && git status
```
```bash
git commit -m "Say what changed"
```
```bash
git push -u origin amir/short-topic-name
```

Then open a pull request on github.com/TheMn/sonificARTE and merge it into `main`.

- Check `git status` before committing. The only `.toe` should be `td/sonificarte.toe`, and there should be no `Backup/` folder, no `calibration_frame.png` and no `.venv`.
- If Gaz changes the project on their own, ask them to send the newest `.toe`. Then copy it over `td/sonificarte.toe` and commit.
- At the end of the day: sign out of GitHub (part 2) if you used your account on Yeliza's laptop.

## 7. Working with Claude Code on the Mac

Start a session in the repo folder. Claude reads `CLAUDE.md` first, which explains the project, the rules (e.g. never edit the `.toe`) and the open items. Helpful first prompts:
- "Read CLAUDE.md and the README Next list. What should I do today?"
- "I exported Gaz's DATs to td/scripts/from_toe/. Read docs/TD_NETWORK.md, turn them into clean files in td/scripts/ and tell me how to link each DAT with Sync to File."
- "v4 misfires when the painting changes. Help me feed lag1 from the repo's MediaPipe tracker instead, as described in docs/TD_NETWORK.md."
- "Help me wire zone1_vol … zone4_vol and complete_fade to the audio files in TouchDesigner, step by step."
