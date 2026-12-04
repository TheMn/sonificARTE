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

6. **MediaPipe and OpenCV for TouchDesigner.** The script adds `~/td_python_libs` to TouchDesigner's import path. That folder exists on Gaz's Mac, but probably not on Yeliza's, so install it once:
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

Our network, as on 27 Nov:

```
videodevin1 / ndiin1 (camera) → null17 → script1 (Script TOP) ──► image with zones drawn on it
                                             │  callbacks: script1_callbacks (Text DAT = the Python code)
                                             └─► zone_data (Table DAT: zone1_on, zone1_vol, … complete_fade)
```

On the 30 Nov screenshot the camera came in through **ndiin1**, an NDI In TOP (a network video source, e.g. a phone camera app). The names in the newest file may differ.

## 4. First session: sync the `.toe` with the repo

The zones in the 30 Nov screenshot were drawn by a different script from the repo's `zone_tracker.py`: filled sectors, white lines, "R1–R3" and "C (0,0)" labels. That script, and any calibration numbers in it, probably live **inside the `.toe`**. Do this once:

1. **Get Gaz's newest project file.** It's on Gaz's Mac, not Yeliza's. Ask Gaz to save it and send it (AirDrop or WhatsApp). On Gaz's Mac it can be found with:
   ```bash
   mdfind -name sonificarte | grep "\.toe$"
   ```
   Put the received file in the clone as `td/sonificarte.toe`, replacing the one there.
2. Open `td/sonificarte.toe` from the clone.
3. **Save the script that's inside the `.toe` to a file**, so it can be compared. In the Textport, type the following line, using the actual path of the callbacks DAT (shown at the top of the network editor, e.g. `/project1`):
   ```python
   op('/project1/script1_callbacks').save(project.folder + '/scripts/from_toe_callbacks.py')
   ```
4. **Compare** it with the repo version in Terminal:
   ```bash
   git diff --no-index td/scripts/zone_tracker.py td/scripts/from_toe_callbacks.py
   ```
   If they differ, don't merge them by hand. Commit `from_toe_callbacks.py` on a branch and ask Claude (see part 7) to merge its changes and any calibration numbers into `zone_tracker.py` and `zones_config.json`.
5. **Link the Script TOP to the repo file** so it always runs the version in git. Click `script1_callbacks` and, in its parameters, set **File** to `scripts/zone_tracker.py` and turn on **Sync to File**. Then click `script1` and press **Setup Parameters**.
6. Check that the *sonificARTE* parameter page has 4 buttons, that skeletons appear, and that `zone_data` → `people` counts you.
7. **File → Save As…** → `td/sonificarte.toe`, then commit the file (part 6).

## 5. Calibrating the floor

The full steps are in [WORKFLOW.md §4](WORKFLOW.md#calibration-in-5-steps). On the Mac:

1. Tape the 4 crosses and enter their positions in metres into `td/zones_config.json` → `floor_points_m` (M1, M2, M3, M4). On 30 Nov they were at (−2, 1), (2, 1), (2, 3), (−2, 3), which is already in the file.
2. With the floor empty, press **Save calibration frame** on `script1`. It writes `td/calibration_frame.png`, which git ignores.
3. In Terminal, from the repo folder:
   ```bash
   .venv/bin/python tools/calibrate_zones.py td/calibration_frame.png --config td/zones_config.json
   ```
   Click M1 → M4 in order, check the yellow lines lie on the tape, and press **s** to save. TouchDesigner reloads the config by itself: the red "NOT CALIBRATED" text disappears.
4. Walk the [checklist](WORKFLOW.md#7-walk-test-checklist), then commit `td/zones_config.json`.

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
- "I saved the script from the .toe as td/scripts/from_toe_callbacks.py. Merge its changes into zone_tracker.py and zones_config.json, keep the zone_data contract, and run the tests."
- "Help me wire zone1_vol … zone4_vol and complete_fade to the audio files in TouchDesigner, step by step."
