# Working on Yeliza's MacBook

> **Since 10 Dec** the network uses `foyer_tracker` and the `control` panel, not `floor_tracker.py`. Parts 0–3 and 7 (the Mac, git, the daily routine) still apply. For starting the show, see [Running the show](../README.md#running-the-show) in the README; parts 5 and 6 describe the older tracker.

Yeliza's MacBook runs TouchDesigner for the installation. This guide is for Amir: it starts from zero on a Mac and does everything from the **Terminal**, the way you'd work in WSL. Work through parts 0–3 once, in order. Parts 5 and 6 get the camera, the tracker and the floor working. After that, part 7 is the daily routine.

## 0. How the two laptops work together

```
Your laptop (Claude sessions)        GitHub: TheMn/sonificARTE         Yeliza's MacBook (TouchDesigner)
  code, docs, tests                         main                          runs td/sonificarte.toe
  branch → pull request  ──────────►  you merge the PR  ──────────►  git pull, open, test in the room
                         ◄──────────  you merge the PR  ◄──────────  branch → push: the .toe, WAVs,
                                                                       code exported from TouchDesigner,
                                                                       the calibration (zones_config.json)
```

- **`main` on GitHub is the meeting point.** Each laptop only takes changes from `main` (`git pull`) and gives changes back through a pull request.
- **Pull before you start, on both laptops.**
- **Don't edit the same file on both laptops at the same time.** Code and docs are changed on your laptop; `td/sonificarte.toe`, the WAVs and anything exported from TouchDesigner are changed on the Mac.
- **Never leave work only on the Mac.** It's Yeliza's laptop. Finish every Mac session with a push (part 7).

## 1. Your first minutes on a Mac

**Keys.** The **Cmd** (⌘) key does what Ctrl does on Windows: Cmd + C / V / X / Z / S / A, Cmd + Q quits an app, Cmd + W closes a window, Cmd + Tab switches apps. **Option** (⌥) is Alt. The Delete key is Backspace; fn + Delete deletes forwards.

**Trackpad.** Click = press, or tap if tap-to-click is on. Right-click = click with **two fingers** (or Ctrl + click). Scroll = slide two fingers.

**Finding and opening apps.** Press **Cmd + Space** to open Spotlight, type the first letters of the app ("term" for Terminal), press Enter. This replaces the Start menu. Installed apps live in the `/Applications` folder.

**Open the Terminal now:** Cmd + Space → type `terminal` → Enter. Then right-click its icon in the **Dock** (the row of icons at the bottom of the screen) → Options → **Keep in Dock**, so it's one click away next time.

**Finder** is File Explorer. You'll rarely need it, because `open .` in the Terminal opens the current folder in Finder.

**Your keyboard layout.** If the keys don't type what's printed on them (common on European keyboards, e.g. `~`, `|`, `[`, `{` are hard to find), switch the layout: Apple menu  (top-left) → **System Settings** → **Keyboard** → *Text Input*, *Input Sources* → **Edit** → **+** → add **English → U.S.** Switch layouts with the 🌐 / fn key, or the flag in the menu bar at the top-right of the screen. Switch back to Yeliza's layout when you're done.

**The password.** When the Terminal asks for a "Password", it's the **Mac login password** (Yeliza's). As on Linux, nothing appears while you type. If Yeliza doesn't want to share it, ask them to type it in for you during part 3.

## 2. The Terminal, for a WSL user

The Mac's Terminal is a Unix shell, so almost everything you know from WSL works. The differences:

| In WSL (Ubuntu) | On the Mac |
|---|---|
| bash, `~/.bashrc` | **zsh**, `~/.zshrc` (and `~/.zprofile` for login settings) |
| `sudo apt install x` | **`brew install x`** (Homebrew, part 3), **without** `sudo` |
| `/home/amir` | `/Users/<Yeliza's user name>`. `~` still means home. |
| `explorer.exe .` / `xdg-open file` | **`open .`** / **`open file`** (opens with the right app, e.g. a `.toe` in TouchDesigner) |
| `clip.exe` | `pbcopy` (copy), `pbpaste` (paste), e.g. `cat file.txt \| pbcopy` |
| Ctrl + Shift + C / V in the terminal | **Cmd + C / Cmd + V** |
| Ctrl + C to stop a command | the same: **Ctrl + C** (Ctrl, not Cmd) |
| `clear` or Ctrl + L | the same, or **Cmd + K** |
| a new terminal tab | **Cmd + T** |
| `sed -i 's/a/b/' f` | `sed -i '' 's/a/b/' f` (macOS tools are the BSD versions) |

Still the same: `pwd`, `ls -la`, `cd`, `mkdir -p`, `cp`, `mv`, `rm`, `cat`, `less`, `nano`, `grep`, `which`, Tab to complete, ↑ for history, Ctrl + R to search history, Ctrl + A / Ctrl + E for the start / end of the line.

Three zsh traps:
- **Don't paste lines that contain `# comments`.** In the interactive zsh, `#` isn't a comment by default, so the line fails with `command not found: #`.
- **Put square brackets in quotes**, e.g. `pip install "package[extra]"`. Otherwise zsh says `no matches found`.
- **The Mac's disk ignores upper/lower case by default.** `Person1.wav` and `person1.wav` are the same file. To rename only the case of a file, use `git mv`.

## 3. One-time setup, all in the Terminal

### 3.1 Check what kind of Mac it is

```bash
uname -m
```

`arm64` means Apple silicon (M1, M2, …); `x86_64` means an Intel Mac. You need this in step 3.2.

```bash
echo $SHELL
```

It should print `/bin/zsh`.

### 3.2 Install Homebrew (the Mac's `apt`)

Homebrew is the standard package manager on the Mac. It's safe and widely used, but it's Yeliza's laptop, so **ask Yeliza first**. Yeliza's account must be an administrator (most personal Macs are).

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

- It asks for the Mac password, then shows what it will install and waits for **Enter**.
- If a window asks to install the **command line developer tools**, click **Install** and wait. That's Apple's compiler and `git`.
- It takes 5–15 minutes.

**On Apple silicon (`arm64`) only**, Homebrew isn't on the `PATH` yet. At the end, the installer prints a "Next steps" section with these commands; run them:

```bash
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
```
```bash
eval "$(/opt/homebrew/bin/brew shellenv)"
```

Check:

```bash
brew --version
```

### 3.3 Install the tools

```bash
brew install git git-lfs gh python@3.11
```

- `git` and `git-lfs`: the WAVs go through Git LFS;
- `gh`: the GitHub CLI, for signing in and opening pull requests from the Terminal;
- `python@3.11`: the same Python version that TouchDesigner 2025 uses.

Turn on Git LFS once:

```bash
git lfs install
```

Check that everything is there:

```bash
git --version && gh --version && python3.11 --version
```

### 3.4 Sign in to GitHub with your own account

```bash
gh auth login
```

Answer the questions with the arrow keys and Enter:
1. *Where do you use GitHub?* → **GitHub.com**
2. *Preferred protocol for Git operations?* → **HTTPS**
3. *Authenticate Git with your GitHub credentials?* → **Yes**
4. *How would you like to authenticate?* → **Login with a web browser**
5. It shows a one-time code. Press Enter, the browser opens, sign in to **your** GitHub account and type the code.

Check:

```bash
gh auth status
```

This keeps your login in the Terminal only. Part 8 shows how to sign out before handing the laptop back.

### 3.5 Clone the repo

Put it in `~/code`, not in Documents or on the Desktop: those folders are often synced to iCloud, which doesn't cope well with a git repo and large audio files.

```bash
mkdir -p ~/code && cd ~/code
```
```bash
gh repo clone TheMn/sonificARTE
```
```bash
cd sonificARTE
```

### 3.6 Make your commits show your name, not Yeliza's

This applies to this repo only:

```bash
git config user.name "Amirhossein Mahdinejad"
```
```bash
git config user.email "TheMn@users.noreply.github.com"
```

### 3.7 The Python environment for the tests

The same as on Linux:

```bash
python3.11 -m venv .venv
```
```bash
source .venv/bin/activate
```
```bash
pip install -r requirements-dev.txt
```
```bash
python -m unittest discover tests
```

The last command should end with `OK`. `deactivate` leaves the venv. In a new Terminal window, `cd ~/code/sonificARTE && source .venv/bin/activate` brings it back.

### 3.8 Optional: an editor and Claude Code

- **VS Code**, if you want an editor next to the Terminal. Afterwards `code .` opens the repo in it:
  ```bash
  brew install --cask visual-studio-code
  ```
- **Claude Code**, to work with Claude in the Terminal on the Mac (part 9):
  ```bash
  curl -fsSL https://claude.ai/install.sh | bash
  ```
  Then run `claude` inside `~/code/sonificARTE`.

### 3.9 Optional: MediaPipe for TouchDesigner

Only needed to try the repo's MediaPipe tracker (`zone_tracker.py`). Gaz's network doesn't use it. The repo script adds `~/td_python_libs` to TouchDesigner's import path, so install the packages there with the Python 3.11 from step 3.3:

```bash
python3.11 -m pip install --target ~/td_python_libs mediapipe opencv-python
```

Then test in TouchDesigner's Textport (part 4), as one line:

```python
import sys, os; sys.path.append(os.path.expanduser('~/td_python_libs')); import cv2, mediapipe; print(cv2.__version__, mediapipe.__version__)
```

If `import cv2` fails with a numpy error, ask Gaz how they installed it on their Mac (it works there) and do the same.

**There are two Pythons on this Mac.** TouchDesigner has its own Python 3.11 built in, which runs the scripts inside the `.toe`. The `.venv` from step 3.7 only runs the tests and the calibration tool.

## 4. TouchDesigner in 10 minutes

TouchDesigner is already installed on the Mac. Check:

```bash
ls /Applications | grep -i touch
```

- **A project is a `.toe` file.** Open ours from the clone:
  ```bash
  open ~/code/sonificARTE/td/sonificarte.toe
  ```
  Always open the copy in the clone, not one in Downloads: the scripts load their files from the folder of the open `.toe`.
- **The network editor** is the big area with boxes. Each box is an **operator** (OP), and wires carry data from left to right. Pinch or scroll to zoom, two-finger drag to pan, and press **H** to fit the whole network in view.
- **Operator families**, by colour and type:
  - **TOP**: images and video (camera, Script TOP, compositing);
  - **CHOP**: channels of numbers and audio (volumes, audio files);
  - **DAT**: text and tables (scripts, tables);
  - **COMP**: containers and windows;
  - SOP and MAT: 3D, not used here.
- **Click an operator** to see its **parameters** in the panel on the right.
- **Tab** opens the menu for adding a new operator.
- **The Textport** is TouchDesigner's Python console, where errors and `print()` output appear: menu **Dialogs → Textport and DATs**. It runs outside the network, so give operators their full path: `op('/project1/script1')`, not `op('script1')`.
- **Errors:** a node with a problem shows a red or yellow marker. Click it, or look in the Textport.
- **Referencing a value:** a parameter can be an expression, e.g. `op('lag1')['vol1']`, which reads channel `vol1` from the CHOP called `lag1`. This is how the tracking drives the volumes.
- **The timeline** at the bottom must be **playing (▶)**, or nothing updates.
- **Saving:** Cmd + S. TouchDesigner may save a numbered copy (`sonificarte.1.toe`) and move the old one into `Backup/`. Before committing, use **File → Save As…** to save over `td/sonificarte.toe`. Git ignores the numbered copies and `Backup/`.

Gaz's network, with every operator name and what it does, is in **[TD_NETWORK.md](TD_NETWORK.md)**. In short: `ndiin1` (camera) → `res1` → `script1` (tracking) → `lag1` → the volumes of `audiofilein1..5` → `math1` → `audiodevout1`, plus `web_view` → `window1` for the projector, and `execute1`, which updates them every frame.

## 5. Get it running: camera, tracker and sound

The `td/sonificarte.toe` in the repo is an older save of Gaz's network: it still has the colour-marker tracker (`script_camera`, `area_corners`), and the audio files point to Gaz's Mac. Gaz's final tracker (v4) isn't in the repo. Instead, the repo has **`td/scripts/floor_tracker.py`**, which works the same way as v4: same commands, same output channels, so the sound keeps working. These steps put it into `script1`.

Do them in TouchDesigner with the project open (`open td/sonificarte.toe` from `~/code/sonificARTE`). Start on a branch:

```bash
cd ~/code/sonificARTE && git switch main && git pull
```
```bash
git switch -c amir/floor-tracker
```

### 5.1 The camera

**The OAK-D over NDI.** Start the program that sends the OAK-D over NDI (the one Gaz used, with the preset "Latenza minima colore · RGB 720p60"). Then click `ndiin1`, and in its parameters choose the camera in **Source Name**. The ⚠ on `ndiin1` disappears and its box shows the picture.

**If you can't get NDI working yet**, use any camera the Mac sees: a USB webcam, or an iPhone as a webcam (Continuity Camera, on the same Apple ID as the Mac). Mount it high, looking down at the floor.
1. Press **Tab** in the network, choose **TOP → Video Device In**, and click to place it.
2. In its parameters, choose the camera in **Device**.
3. Drag a wire from its right edge to the left edge of `res1`. That replaces `ndiin1` as `res1`'s input.

Either way, `res1` must show the camera picture: the tracker reads `res1`.

### 5.2 Put the tracker into `script1`

1. In the Terminal, copy the tracker's code:
   ```bash
   pbcopy < td/scripts/floor_tracker.py
   ```
2. In TouchDesigner: **Dialogs → Textport and DATs**, then click the **`script1_callbacks`** tab.
3. Click inside the code, press **Cmd + A** (select all), then **Cmd + V** (paste). The first lines should now read `sonificARTE - floor tracker`.
4. Click the **`execute1`** tab. Scroll to `def onFrameStart(frame):`. In the line under it, change `op('script_camera')` to `op('script1')`, so it reads:
   ```python
   op('script1').cook(force=True)
   ```
   Keep the 4 spaces at the start of the line. If there's also a line for `web_view`, leave it.
5. Close the window. In the network, delete the old tracker: click `script_camera` and press the **Delete** key. Do the same for `script_camera_callbacks` and `area_corners`. If `web_view` (the projector drawing) shows errors, step 5.3 fixes them.
6. Click `script1`. In its parameters, on the **Script** page, press **Setup Parameters**. A new **sonificARTE** page appears with buttons: *Capture empty floor*, *Save camera frame*, *Reset lanes*.
7. Check that it runs. In the Textport tab:
   ```python
   print([(c.name, round(c.eval(), 2)) for c in op('/project1/script1').chans()])
   ```
   You should see `vol1` … `vol4`, `victory`, `count`, `p1lane` …, `changed`, `calibrated` and `background`. `calibrated` and `background` are 0 until part 6.

### 5.3 The projector view: `web_view`

The `web_view` code in the old `.toe` reads `script_camera`, which you just deleted. The repo's version, `td/scripts/web_view.py`, reads `script1` and the same `zones_config.json` as the tracker.

1. In the Terminal:
   ```bash
   pbcopy < td/scripts/web_view.py
   ```
2. In **Dialogs → Textport and DATs**, open the **`web_view_callbacks`** tab, click inside, press **Cmd + A**, then **Cmd + V**.
3. Click `web_view` in the network. If its **Callbacks DAT** field is empty, type `web_view_callbacks` and press Enter.
4. The `web_view` box shows the fan: 4 lanes in faint colours. When someone stands in a lane, their cell lights up with a dot at their feet; on VICTORY the inner ring flashes gold.

Lane 1 is drawn on the left of the picture. For visitors facing the screen that's their left, while lane 1 is on their right on the floor. To flip the picture like a mirror, set `"mirror": true` under `web_view` in `td/zones_config.json`. Try both in the walk test.

### 5.4 A debug view

This shows what the tracker sees: the camera in grey, changes in red, the fan in yellow, and a dot on each person's feet.
1. **Tab → TOP → Script**, and place it. Double-click its name and rename it `debug_view`. Its callbacks DAT is renamed `debug_view_callbacks` with it.
2. Give it its code. In the Textport tab, as one line:
   ```python
   op('/project1/debug_view_callbacks').text = "def onCook(scriptOp):\n    scriptOp.copyNumpyArray(mod('script1_callbacks').debug_image())\n    return\n"
   ```
3. Make it redraw every frame. A Script TOP only runs when something asks it to, so `execute1` must cook it, the same way it cooks `web_view`:
   ```python
   e = op('/project1/execute1'); e.text = e.text.replace("op('web_view').cook(force=True)", "op('web_view').cook(force=True)\n    op('debug_view').cook(force=True)")
   ```
   `print('debug_view' in op('/project1/execute1').text)` should print `True`.
4. To see it bigger: right-click `debug_view` → **View…**. Until the empty floor is captured (part 6), it shows only the grey camera picture, without red.

### 5.5 Sound for testing

Until the normalised WAVs are in the repo, use the MP3s. Click each `audiofilein` and set **File**:

| Operator | File |
|---|---|
| `audiofilein1` | `audio/sonificarte_person1.mp3` |
| `audiofilein2` | `audio/sonificarte_person2.mp3` |
| `audiofilein3` | `audio/sonificarte_person3.mp3` |
| `audiofilein4` | `audio/sonificarte_person4.mp3` |
| `audiofilein5` | `audio/sonificarte_victory_all.mp3` |

The red error marks go away. Their *Volume* is already `op('lag1')['vol1']` and so on, so they stay silent until someone stands in a lane. (`person2` is clipped and louder; that's a known issue for Daria.)

### 5.6 Save and push

**File → Save As…** → `td/sonificarte.toe` (replace it). Then:

```bash
git status
```
```bash
git add td/sonificarte.toe
```
```bash
git commit -m "Use the repo floor tracker in script1 and the MP3s for testing"
```
```bash
git push -u origin amir/floor-tracker
```
```bash
gh pr create --fill
```

**Later, when Gaz sends their newest `.toe` and the WAVs:** compare their `script1_callbacks` with `floor_tracker.py` before replacing anything. Export it first with this Textport line, then ask Claude to compare:
```python
op('/project1/script1_callbacks').save(project.folder + '/scripts/from_toe/script1_callbacks.py')
```

## 6. Setting up in the room

Do these in this order: the empty floor must be captured **after** the tape is down, and the markers recorded after that.

### 6.1 Prepare the room and the camera

- Fix the camera so it can't move, looking down at the floor in front of the screen. The **bottom of the picture** should be the floor just in front of the screen.
- Light the zone evenly. Switch off or cover blinking or coloured lights, and remove blue objects (see the [layout plan](images/floor-layout-plan-2026-11-30.jpg)).
- In the OAK-D program, turn **off** auto exposure and auto white balance. Otherwise the picture keeps changing by itself.
- Turn the projector on, showing what visitors will see at the start.

### 6.2 Tape the floor

The units are **floor tiles**: 1 unit = the distance between neighbouring white diamonds on the floor, so you count diamonds instead of measuring. (If your floor has no tile pattern, use 50 cm as 1 unit.)

**Directions:** stand at the apex with your **back to the screen**, facing the room. Then **+x is your right**, −x is your left, and **+y is straight ahead** into the room. Lane 1 is on your **left**.

![Floor layout plan](images/floor-layout-plan-2026-11-30.jpg)

1. **Apex C (0, 0):** a diamond near the screen, in the middle of the camera picture, where the camera first sees the floor. Mark it with an X.
2. **5 lines from C**, as far as these end points (x, y):

   | Line | End point | Between |
   |---|---|---|
   | leftmost | (−3.5, 2) | left edge of lane 1 |
   | | (−2, 3.5) | lanes 1 and 2 |
   | centre | (0, 4): 4 diamonds straight ahead | lanes 2 and 3 |
   | | (2, 3.5) | lanes 3 and 4 |
   | rightmost | (3.5, 2) | right edge of lane 4 |

3. **3 arcs** around C, at **1.3, 2.7 and 4** tiles. Tie a string to a pen or a piece of tape at C, mark the three lengths on it, and walk it round. Put short pieces of tape on the arc every 30–40 cm; a full curve isn't needed.
4. **4 calibration crosses**, a small + each:

   | Marker | (x, y) | from C, back to the screen |
   |---|---|---|
   | M1 | (−2, 1) | 2 left, 1 ahead |
   | M2 | (2, 1) | 2 right, 1 ahead |
   | M3 | (2, 3) | 2 right, 3 ahead |
   | M4 | (−2, 3) | 2 left, 3 ahead |

   M1 and M2 are just outside the fan. That's fine: they're only for calibration.

All tape and markers must be **inside the camera picture**. Check `ndiin1` or the debug view while you tape.

### 6.3 Capture the empty floor

Everyone leaves the camera picture, then press **Capture empty floor** on `script1`'s sonificARTE page, or type in the Textport:

```python
op('/project1/script1_callbacks').module.capture_background()
```

It's saved in `td/background_floor.npy` (not in git), so it survives a restart. Capture again whenever the camera, the light or anything on the floor has moved.

### 6.4 Record the 4 markers

One person stands on each cross in turn, **facing the screen, with the tips of their shoes on the centre of the cross**. Everyone else stays out of the picture. For each marker, type the matching line in the Textport:

```python
op('/project1/script1_callbacks').module.record_point(1, -2, 1)
```
```python
op('/project1/script1_callbacks').module.record_point(2, 2, 1)
```
```python
op('/project1/script1_callbacks').module.record_point(3, 2, 3)
```
```python
op('/project1/script1_callbacks').module.record_point(4, -2, 3)
```

Each line prints where it found the person. After the 4th it prints `All markers recorded, zones are live.` The yellow fan in the debug view should now lie on top of the tape. If it doesn't, check that the person stood on the right cross, then record that marker again.

The calibration is saved in `td/zones_config.json`. Commit it (part 7), so it's kept.

### 6.5 Check

- **Empty floor:** `changed` is close to 0 and `count` is 0. If the empty floor shows red patches in the debug view, raise `diff_threshold` in `td/zones_config.json` (e.g. 0.18). The tracker reloads the file within a second.
- **One person** walks through each lane and ring: `p{lane}lane` and `p{lane}ring` follow them, and that layer gets louder nearer the screen. If people are missed, lower `diff_threshold` (e.g. 0.08).
- **4 people** in the inner ring: `victory` = 1 and the victory track plays. (`victory.rule` in `zones_config.json` can be `inner_ring`, as in Gaz's v4, or `any_ring`.)
- **Light change:** with nobody on the floor, change the projected image (later: the painting from pale to vivid). `count` must stay 0.

Then do the full walk test with Mahshid ([checklist](WORKFLOW.md#7-walk-test-checklist)).

**Known limits:** one person per lane is seen (the nearest). A bag or chair left in a lane looks like a person until you capture the empty floor again. If arms or shadows switch on a neighbouring lane, raise `min_foot_pixels`. If none of the tuning helps, the repo's MediaPipe tracker can be tried on the same tape ([TD_NETWORK.md](TD_NETWORK.md#two-trackers-which-one-to-use)).

## 7. Daily routine

**On the Mac, at the start:**

```bash
cd ~/code/sonificARTE
```
```bash
git switch main && git pull
```

If you're only going to run and test, that's all: open `td/sonificarte.toe` and work.

**If you'll change something on the Mac** (the `.toe`, audio, files exported from TouchDesigner), make a branch first:

```bash
git switch -c amir/short-topic-name
```

Work, then save the project with **File → Save As…** → `td/sonificarte.toe`. Then:

```bash
git status
```

Check the list: the only `.toe` should be `td/sonificarte.toe`, and there should be no `Backup/`, no `calibration_frame.png` and no `.venv`.

```bash
git add -A
```
```bash
git commit -m "Say what changed"
```
```bash
git push -u origin amir/short-topic-name
```
```bash
gh pr create --fill
```

Merge the pull request on GitHub (or with `gh pr merge --merge`). Then go back to `main`:

```bash
git switch main && git pull
```

**On your laptop:** when a Claude session has opened a pull request, merge it on GitHub, then run `git pull` on the Mac to get it.

**If Gaz changes the project on their own**, ask them to send the newest `.toe`, copy it over `td/sonificarte.toe` on a branch, and commit it as above.

**If `git pull` refuses** because of local changes, see what changed with `git status`. Changes you want to keep go on a branch and get pushed (above). To throw away an accidental change to one file: `git restore <file>`.

## 8. Before you hand the laptop back

```bash
cd ~/code/sonificARTE && git status
```

It should say `nothing to commit, working tree clean`. If not, push your work (part 7).

Sign out of GitHub in the Terminal:

```bash
gh auth logout
```

If you signed in to github.com in Safari or Chrome, sign out there too. Switch the keyboard back to Yeliza's layout if you changed it (part 1). The clone in `~/code/sonificARTE` can stay; next time, `gh auth login` again and `git pull`.

## 9. Working with Claude Code on the Mac

Start a session in the repo folder:

```bash
cd ~/code/sonificARTE && claude
```

Claude reads `CLAUDE.md` first, which explains the project, the rules (e.g. never edit the `.toe`) and the open items. Helpful first prompts:
- "Read CLAUDE.md and the README Next list. What should I do today?"
- "I'm on the Mac and `git pull` fails with this message: … What do I do?"
- "The debug view shows red patches on the empty floor. Here's a screenshot. What should I change in zones_config.json?"
- "Gaz sent their newest .toe. I exported script1_callbacks to td/scripts/from_toe/. Compare it with floor_tracker.py."
