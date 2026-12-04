# Working on Yeliza's MacBook

Yeliza's MacBook runs TouchDesigner for the installation. This guide is for Amir: it starts from zero on a Mac and does everything from the **Terminal**, the way you'd work in WSL. Work through parts 0–3 once, in order. After that, part 7 is the daily routine.

## 0. How the two laptops work together

```
Your laptop (Claude sessions)        GitHub: TheMn/sonificARTE         Yeliza's MacBook (TouchDesigner)
  code, docs, tests                         main                          runs td/sonificarte.toe
  branch → pull request  ──────────►  you merge the PR  ──────────►  git pull, open, test in the room
                         ◄──────────  you merge the PR  ◄──────────  branch → push: the .toe, WAVs,
                                                                       code exported from TouchDesigner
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
- **The Textport** is TouchDesigner's Python console, where errors and `print()` output appear: menu **Dialogs → Textport and DATs**.
- **Errors:** a node with a problem shows a red or yellow marker. Click it, or look in the Textport.
- **Referencing a value:** a parameter can be an expression, e.g. `op('lag1')['vol1']`, which reads channel `vol1` from the CHOP called `lag1`. This is how the tracking drives the volumes.
- **The timeline** at the bottom must be **playing (▶)**, or nothing updates.
- **Saving:** Cmd + S. TouchDesigner may save a numbered copy (`sonificarte.1.toe`) and move the old one into `Backup/`. Before committing, use **File → Save As…** to save over `td/sonificarte.toe`. Git ignores the numbered copies and `Backup/`.

Gaz's network, with every operator name and what it does, is in **[TD_NETWORK.md](TD_NETWORK.md)**. In short: `ndiin1` (camera) → `res1` → `script1` (tracking) → `lag1` → the volumes of `audiofilein1..5` → `math1` → `audiodevout1`, plus `web_view` → `window1` for the projector, and `execute1`, which updates them every frame.

## 5. First session: bring Gaz's network into the repo

Gaz built the working network with their own tracker (see [TD_NETWORK.md](TD_NETWORK.md)). Its code lives inside the `.toe`, so the first job is to get it into git.

1. **Get the files from Gaz** by AirDrop or WhatsApp. They land in `~/Downloads`:
   - the newest `.toe`;
   - the normalised WAVs (`sonificarte_normalized.zip`);
   - if Gaz still has them, the `.py` files their Claude made.

   See what arrived, newest first:
   ```bash
   ls -lt ~/Downloads | head
   ```
2. **Start a branch:**
   ```bash
   cd ~/code/sonificARTE && git switch main && git pull
   ```
   ```bash
   git switch -c amir/gaz-network
   ```
3. **Copy the `.toe` into the clone.** Use the real file name from step 1:
   ```bash
   cp ~/Downloads/sonificarte.12.toe td/sonificarte.toe
   ```
4. **Unpack the WAVs and copy them in:**
   ```bash
   unzip ~/Downloads/sonificarte_normalized.zip -d ~/Downloads/normalized
   ```
   ```bash
   find ~/Downloads/normalized -name "*.wav"
   ```
   ```bash
   cp ~/Downloads/normalized/*.wav td/audio/
   ```
   If the WAVs are inside a subfolder, use the path that `find` printed.
5. **Open the project** and export the code from every DAT to `td/scripts/from_toe/`:
   ```bash
   open td/sonificarte.toe
   ```
   In the Textport, as one line:
   ```python
   import os; d0 = project.folder + '/scripts/from_toe'; os.makedirs(d0, exist_ok=True); [d.save(d0 + '/' + d.name + ('.tsv' if d.isTable else '.py')) for d in op('/project1').findChildren(type=DAT, depth=1)]
   ```
   If the network isn't at `/project1`, use the path shown at the top of the network editor. If the line fails, open each DAT (right-click → Edit Contents), copy everything, and paste it into a file in that folder. Check in the Terminal:
   ```bash
   ls td/scripts/from_toe
   ```
6. **Fix the audio paths.** In each `audiofilein1..5`, set *File* to the file in `audio/`, e.g. `audio/person1.wav`. Paths from Gaz's Mac (`/Users/…`) don't exist on Yeliza's MacBook.
7. **Check that it runs.** Press ▶ on the timeline. `ndiin1` shows the camera (when the OAK-D is connected), `web_view` shows the fan, and the `lag1` channels change when someone walks in. With no camera connected, a **Video Device In TOP** with the Mac's own camera can stand in for `ndiin1`.
8. **File → Save As…** → `td/sonificarte.toe`, then commit and push:
   ```bash
   git add td/sonificarte.toe td/audio td/scripts/from_toe
   ```
   ```bash
   git lfs ls-files
   ```
   The WAVs must be listed by `git lfs ls-files`. If they aren't, stop and ask Claude before committing.
   ```bash
   git status
   ```
   ```bash
   git commit -m "Add Gaz's network, exported DAT code and normalised WAVs"
   ```
   ```bash
   git push -u origin amir/gaz-network
   ```
   ```bash
   gh pr create --fill
   ```
9. Merge the pull request on GitHub. Then, on your laptop, ask Claude to turn `td/scripts/from_toe/` into clean files in `td/scripts/` and to tell you how to link each DAT to its file with *Sync to File*.

## 6. Setting up in the room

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
- "I exported Gaz's DATs to td/scripts/from_toe/. Read docs/TD_NETWORK.md, turn them into clean files in td/scripts/ and tell me how to link each DAT with Sync to File."
- "v4 misfires when the painting changes. Help me feed lag1 from the repo's MediaPipe tracker instead, as described in docs/TD_NETWORK.md."
