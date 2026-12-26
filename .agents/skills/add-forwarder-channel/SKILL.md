---
name: add-forwarder-channel
description: >-
  Creates a new Telegram forwarder channel folder inside `!! From laptop/` from
  the `General.zip` template, renames the template Python script, updates its
  `source_group` ID and `channel` name, registers the script in `run_all.py`,
  and automatically commits and pushes only those changes to
  `ColdCoder247/telegram_forwarder` via the `github-coldcoder` SSH remote. Use
  when the user asks to add a new Telegram forwarder folder/channel/group from
  `General.zip` to this repo.
---

# Add Forwarder Channel

Automates adding a new channel folder under `!! From laptop/` from `!! From laptop/General.zip`, renaming the Python script to `<FOLDER_NAME>.py`, registering only its GitHub-style relative path (`"!! From laptop/<FOLDER_NAME>/<FOLDER_NAME>.py",`) in `run_all.py`, and automatically committing + pushing to `ColdCoder247/telegram_forwarder` (`github-coldcoder`).

## Required Inputs

Before running the script, make sure you have:

1. **Folder name** (`--folder`): Exact name for the new directory inside `!! From laptop/` — also automatically used for the Python filename (`<FOLDER_NAME>.py`) and `channel = "<FOLDER_NAME>"`.
2. **Source group ID** (`--source-group`): Numeric Telegram group ID (typically starts with `-100`, e.g., `-1003999892567`).

If either value is missing, ask the user before making changes.

## Hard Rules

- **Never** modify, rename, move, or delete `!! From laptop/General.zip`.
- **Never** modify the 4 `.txt` files extracted from `General.zip` (`duplicates_log.txt`, `forwarded_hashes.txt`, `forward_log.txt`, `last_message_id.txt`).
- **Always** rename the `.py` file to `<FOLDER_NAME>.py` and set `channel = "<FOLDER_NAME>"` (same name as the folder).
- **Only** change `source_group` and `channel` lines (plus the `.py` filename) in the new Python script.
- **Only** add the repo-relative forward-slash path `"!! From laptop/<FOLDER_NAME>/<FOLDER_NAME>.py",` to `scripts = [...]` in `run_all.py` (matching the existing entries on GitHub, right before `"With All/...`).
- **Never** stage or commit unrelated files (such as `General.zip`, `General/`, `.agents/`, or pre-existing modified/deleted log files).
- **Do** push automatically once the user has provided the required inputs (unless the user explicitly asks for dry-run / local-only).

## Steps

### 1. Preview Changes (Dry Run)

Run [add_channel.py](./scripts/add_channel.py) with `--dry-run` first to verify paths, edits, and the `run_all.py` line:

```powershell
python .agents/skills/add-forwarder-channel/scripts/add_channel.py `
  --folder "<FOLDER_NAME>" `
  --source-group "<SOURCE_GROUP_ID>" `
  --dry-run
```

### 2. Apply, Commit, and Push Automatically

Apply the file changes first (inside the sandbox), then commit & push — OR run with `--push` in one step (note: `git push` over SSH needs network access outside the sandbox if blocked):

```powershell
python .agents/skills/add-forwarder-channel/scripts/add_channel.py `
  --folder "<FOLDER_NAME>" `
  --source-group "<SOURCE_GROUP_ID>" `
  --push
```

What `--push` does automatically:
- Verifies `origin` remote contains `github-coldcoder:ColdCoder247/telegram_forwarder` and local `user.name` is `ColdCoder247`.
- Refuses to proceed if any unrelated files are already staged.
- Copies `General.zip` to a temp directory before extracting (leaving the original untouched).
- Creates `!! From laptop/<FOLDER_NAME>/` (aborts if it already exists).
- Copies all 4 `.txt` files byte-for-byte.
- Renames the `.py` file to `<FOLDER_NAME>.py`, replaces only `source_group = '...'` and `channel = "..."`, and syntax-checks it with `compile()`.
- Adds `"!! From laptop/<FOLDER_NAME>/<FOLDER_NAME>.py",` into `scripts = [...]` in `run_all.py` right before `"With All/...` (preserving CRLF line endings) and syntax-checks `run_all.py`.
- Stages **only** `!! From laptop/<FOLDER_NAME>` and `run_all.py` using `git add --`.
- Commits with `"Add <FOLDER_NAME> forwarder channel"` and pushes to `origin main`.
- If GitHub Actions pushed `"Auto update progress"` commits since the last pull (non-fast-forward rejection), automatically runs `git pull --rebase --autostash origin main` and retries the push once; on conflict, aborts the rebase cleanly and reports the error.

### 3. Fallback When Sandbox Separates File Edits and SSH Push

If running in a sandboxed environment:
1. Run `add_channel.py` **without** `--push` inside the sandbox (creates folder + updates `run_all.py`).
2. Verify `git status -s` and `git diff run_all.py`.
3. Stage and commit locally inside the sandbox:
   ```powershell
   git add -- "!! From laptop/<FOLDER_NAME>" "run_all.py"
   git diff --cached --stat
   git commit -m "Add <FOLDER_NAME> forwarder channel"
   ```
4. Run `git push origin main` (with `BypassSandbox: true` if SSH network access requires it). If rejected due to newer remote commits, run `git pull --rebase --autostash origin main` and retry `git push origin main`.

### 4. Final Report

Report:
- Created folder path and all 5 files
- Renamed `.py` file and exact updated `source_group` and `channel` lines
- Exact line inserted into `run_all.py`
- Commit hash and GitHub push result (confirming `General.zip`, `General/`, `.agents/`, and unrelated files were not committed)
