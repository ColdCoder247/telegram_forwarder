# Add Forwarder Channel — Usage Guide

This guide explains how to use the **`add-forwarder-channel`** skill and `add_channel.py` helper script to add a new Telegram forwarder channel folder from `!! From laptop/General.zip`, register it in `run_all.py`, and automatically commit and push only those changes to `ColdCoder247/telegram_forwarder` via the `github-coldcoder` SSH remote.

---

## Folder Structure

```text
telegram_forwarder/
├── !! From laptop/
│   ├── General.zip                    # Master template (never modified)
│   └── <New Channel Folder>/          # Created by this script (5 files)
│       ├── <New Channel Folder>.py    # Renamed to match folder (source_group + channel updated)
│       ├── duplicates_log.txt         # Copied verbatim
│       ├── forwarded_hashes.txt       # Copied verbatim
│       ├── forward_log.txt            # Copied verbatim
│       └── last_message_id.txt        # Copied verbatim (contains "0")
├── run_all.py                         # Updated with new script path
└── .agents/
    └── skills/
        └── add-forwarder-channel/
            ├── SKILL.md               # Agent skill instructions
            ├── input.txt              # Editable 2-line input template
            ├── add_channel.bat        # One-click Windows launcher
            └── scripts/
                ├── add_channel.py     # Automation script
                └── README.md          # This guide
```

> **Note:** `.agents/` stays local (untracked) and is never staged or pushed to GitHub.

---

## Prerequisites

- **Python 3** available as `python` on PowerShell (tested with Python 3.14.8).
- **Git** installed and authenticated via SSH host `github-coldcoder`.
- Repository settings verified automatically when using `--push`:
  - `origin` remote: `git@github-coldcoder:ColdCoder247/telegram_forwarder.git`
  - Local `user.name`: `ColdCoder247`
- Template archive exists at `!! From laptop/General.zip` containing:
  - 1 top-level folder
  - 1 `.py` file (with one `source_group = ...` line and one `channel = ...` line)
  - 4 `.txt` files (`duplicates_log.txt`, `forwarded_hashes.txt`, `forward_log.txt`, `last_message_id.txt`)

---

## How to Use

### Option 1: One-Click Batch File (Windows Explorer)

1. Open [input.txt](../input.txt), fill in `Folder name:` and `Source Group ID:`, and save.
2. Double-click [add_channel.bat](../add_channel.bat).
   - It automatically finds the repo root, sets UTF-8, runs `add_channel.py --input-file input.txt --push`, shows `[SUCCESS]` or `[FAILED]`, and waits for a keypress so you can read the output.
   - Works from any location (you can even right-click `add_channel.bat` → **Send to → Desktop (create shortcut)**).

---

### Option 2: Via Chat (Skill Automation)

Just send the required details in chat:

```text
Add a new forwarder channel:
- Folder name: My New Movies
- Source Group ID: -1001234567890
```

Both the Python script (**`My New Movies.py`**) and `channel = "My New Movies"` automatically use the exact same name as **Folder name**.

What happens automatically:
1. The agent activates the `add-forwarder-channel` skill.
2. Runs a `--dry-run` preview to validate inputs and paths.
3. Creates the new folder inside `!! From laptop/`, updates the `.py` file, and adds its path to `run_all.py`.
4. Stages **only** the new folder + `run_all.py`, commits, and pushes to `origin main` on `ColdCoder247/telegram_forwarder`.
5. Reports the created files, changed lines, `run_all.py` entry, commit hash, and push status.

> If you want to inspect locally without pushing, add **"don't push"** or **"dry run only"** to your message.

---

### Option 3: Directly from PowerShell

Run from the repo root (`c:\Users\ONYX\Documents\telegram_forwarder`):

#### 1. Preview only (no files modified, no push)
```powershell
python .agents/skills/add-forwarder-channel/scripts/add_channel.py `
  --folder "My New Movies" `
  --source-group "-1001234567890" `
  --dry-run
```

#### 2. Create folder + update `run_all.py` only (no commit/push)
```powershell
python .agents/skills/add-forwarder-channel/scripts/add_channel.py `
  --folder "My New Movies" `
  --source-group "-1001234567890"
```

#### 3. Full automatic run (create + update `run_all.py` + commit + push)
```powershell
python .agents/skills/add-forwarder-channel/scripts/add_channel.py `
  --folder "My New Movies" `
  --source-group "-1001234567890" `
  --push
```

#### 4. Custom commit message
```powershell
python .agents/skills/add-forwarder-channel/scripts/add_channel.py `
  --folder "My New Movies™ 🇮🇳" `
  --source-group "-1001234567890" `
  --commit-message "Add My New Movies channel" `
  --push
```

---

## CLI Options Reference

| Option | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `--input-file` | No | — | Path to `input.txt` (`Folder name:` and `Source Group ID:`). |
| `--folder` | Yes* | — | New directory name inside `!! From laptop/` (also used for `<folder>.py` and `channel`). |
| `--source-group` | Yes* | — | Numeric Telegram group ID (e.g., `-1003999892567`). |
| `--push` | No | Off | Verifies remote/user, stages only the new folder + `run_all.py`, commits, and pushes to `origin main`. |
| `--commit-message` | No | `Add <folder> forwarder channel` | Custom git commit message (used with `--push`). |
| `--dry-run` | No | Off | Validates everything and prints the JSON plan without writing or pushing. |
| `--skip-run-all` | No | Off | Skips editing `run_all.py`. |
| `--repo-root` | No | Auto-detected | Path to the `telegram_forwarder` repository root. |
| `--zip-path` | No | `!! From laptop/General.zip` | Custom path to the template zip file. |

---

## Exact Changes Made

### 1. New Python Script (`!! From laptop/<folder>/<folder>.py`)

Only these **two lines** are changed (UTF-8 and emojis are preserved):

```diff
-source_group = 'SOURCE_GROUP_ID'
+source_group = '-1001234567890'
-channel = "𝐑𝐉 𝐌𝐨𝐯𝐢𝐞 & 𝐒𝐞𝐫𝐢𝐞𝐬 𝐒𝐭𝐮𝐝𝐢𝐨™ 🇮🇳"
+channel = "My New Movies"
```

### 2. The 4 `.txt` Files

Copied byte-for-byte from `General.zip` without any modification:
- `duplicates_log.txt`
- `forwarded_hashes.txt`
- `forward_log.txt`
- `last_message_id.txt` (starts at `0`)

### 3. `run_all.py`

Inserts only the GitHub-style repo-relative path (forward slashes, 4-space indent) right before `"With All/...`, preserving CRLF line endings:

```diff
     "!! From laptop/𝙿𝚒𝚁𝙰𝙲𝚈 𝚁𝚊𝙲𝚔𝚎𝚃 V6/piracy.py",
+    "!! From laptop/My New Movies/My New Movies.py",
     "With All/Lossless Community ❤️🔥/Lossless Community ❤️🔥.py",
```

Both the generated `.py` file and the updated `run_all.py` are syntax-checked with Python's `compile()` before finishing.

---

## Safety Guarantees

- **Never touches `!! From laptop/General.zip`** — copies the archive to a temporary directory before reading/extracting.
- **Never overwrites an existing folder** — stops if `!! From laptop/<folder>` already exists.
- **Never stages unrelated files** — only runs `git add -- "!! From laptop/<folder>" "run_all.py"`, so `General.zip`, `General/`, `.agents/`, and any modified/deleted log files stay untouched.
- **Refuses to commit if unrelated files are already staged** — prevents accidentally bundling other changes into the commit.
- **Checks remote & user before modifying files** when `--push` is passed.

---

## How Auto-Push Handles GitHub Actions Commits

Because GitHub Actions runs 3 times daily (06:00 AM, 02:00 PM, 10:00 PM IST) and pushes `"Auto update progress"` commits to `main`, your local branch can occasionally be behind `origin/main`.

When `--push` runs:
1. Tries `git push origin main`.
2. If rejected due to newer remote commits (`non-fast-forward` / `fetch first`), automatically runs:
   ```powershell
   git pull --rebase --autostash origin main
   ```
   and retries `git push origin main` once.
3. If a merge conflict occurs during rebase, it automatically runs `git rebase --abort` and reports the error cleanly without corrupting the repo.

---

## Troubleshooting

| Error | Cause & Fix |
| :--- | :--- |
| `Invalid --source-group` | Must contain digits only (optional leading `-`), e.g. `-1003999892567`. |
| `Target folder already exists` | A folder with that name is already inside `!! From laptop/`. Pick a new name or inspect the existing folder. |
| `invalid Windows filename characters` | Remove `< > : " / \ | ? *` or trailing dots/spaces from `--folder`. |
| `Unexpected origin remote` | Verify `git remote get-url origin` returns `git@github-coldcoder:ColdCoder247/telegram_forwarder.git`. |
| `Unexpected local git user.name` | Run `git config --local user.name ColdCoder247`. |
| `unrelated files are already staged` | Unstage them first with `git reset` (your edits stay on disk), then re-run. |
| `rebase failed (aborted)` | Your commit is safely saved locally. Run `git pull --rebase --autostash origin main`, resolve the conflict, and run `git push origin main`. |
| `git push` fails over SSH | Confirm your SSH alias `github-coldcoder` works with `ssh -T git@github-coldcoder`. |

---

## Verify After Pushing

```powershell
git log -n 1 --stat
git status -s
```

You should see:
- Latest commit contains **only** the 5 files inside `!! From laptop/<folder>/` and `run_all.py`.
- `General.zip`, `General/`, `.agents/`, and any pre-existing dirty files remain untracked/unstaged.
