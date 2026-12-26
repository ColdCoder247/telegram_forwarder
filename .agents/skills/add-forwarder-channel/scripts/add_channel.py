#!/usr/bin/env python3
"""Create a new Telegram forwarder channel folder from General.zip and register it in run_all.py."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

EXPECTED_REMOTE_SUBSTR = "github-coldcoder:ColdCoder247/telegram_forwarder"
EXPECTED_GIT_USER = "ColdCoder247"

INVALID_WIN_CHARS = set('<>:"/\\|?*')
GROUP_ID_RE = re.compile(r"^-?\d+$")
SOURCE_GROUP_LINE_RE = re.compile(r"^([ \t]*source_group[ \t]*=[ \t]*).*?(\r?\n|$)", re.MULTILINE)
CHANNEL_LINE_RE = re.compile(r"^([ \t]*channel[ \t]*=[ \t]*).*?(\r?\n|$)", re.MULTILINE)


def configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def validate_name(name: str, label: str) -> str:
    cleaned = name.strip()
    if not cleaned:
        raise ValueError(f"{label} cannot be empty.")
    if cleaned in {".", ".."}:
        raise ValueError(f"{label} cannot be '.' or '..'.")
    bad = sorted(ch for ch in cleaned if ch in INVALID_WIN_CHARS or ord(ch) < 32)
    if bad:
        raise ValueError(f"{label} contains invalid Windows filename characters: {bad}")
    if cleaned.endswith(".") or cleaned.endswith(" "):
        raise ValueError(f"{label} cannot end with a dot or trailing space on Windows.")
    return cleaned


def validate_source_group(value: str) -> str:
    cleaned = value.strip()
    if not GROUP_ID_RE.match(cleaned):
        raise ValueError(
            f"Invalid --source-group '{value}'. Expected numeric Telegram group ID (e.g., -1003999892567)."
        )
    return cleaned


def script_filename(folder_name: str) -> str:
    return f"{folder_name}.py"


def update_python_template(content: bytes, source_group: str, channel: str, script_name: str) -> tuple[bytes, str, str]:
    text = content.decode("utf-8")

    sg_matches = list(SOURCE_GROUP_LINE_RE.finditer(text))
    if len(sg_matches) != 1:
        raise ValueError(f"Expected exactly 1 'source_group =' line in template .py, found {len(sg_matches)}.")

    ch_matches = list(CHANNEL_LINE_RE.finditer(text))
    if len(ch_matches) != 1:
        raise ValueError(f"Expected exactly 1 'channel =' line in template .py, found {len(ch_matches)}.")

    new_sg_line = f"{sg_matches[0].group(1)}'{source_group}'"
    new_ch_literal = json.dumps(channel, ensure_ascii=False)
    new_ch_line = f"{ch_matches[0].group(1)}{new_ch_literal}"

    updated = SOURCE_GROUP_LINE_RE.sub(lambda m: f"{new_sg_line}{m.group(2)}", text, count=1)
    updated = CHANNEL_LINE_RE.sub(lambda m: f"{new_ch_line}{m.group(2)}", updated, count=1)

    compile(updated, script_name, "exec")
    return updated.encode("utf-8"), new_sg_line.strip(), new_ch_line.strip()


def compute_run_all_update(run_all_text: str, rel_script_path: str) -> tuple[str, bool, str]:
    entry_literal = json.dumps(rel_script_path, ensure_ascii=False)
    entry_line = f"    {entry_literal},"

    if entry_literal in run_all_text or rel_script_path in run_all_text:
        return run_all_text, False, entry_line

    newline = "\r\n" if "\r\n" in run_all_text else "\n"
    scripts_match = re.search(r"^scripts\s*=\s*\[", run_all_text, re.MULTILINE)
    if not scripts_match:
        raise ValueError("Could not find 'scripts = [' block in run_all.py.")

    list_start = scripts_match.end()
    list_end = run_all_text.find("]", list_start)
    if list_end == -1:
        raise ValueError("Could not find closing ']' for scripts list in run_all.py.")

    list_body = run_all_text[list_start:list_end]
    with_all_match = re.search(r'^[ \t]*#?[ \t]*"With All/', list_body, re.MULTILINE)

    if with_all_match:
        insert_pos = list_start + with_all_match.start()
        updated = run_all_text[:insert_pos] + entry_line + newline + run_all_text[insert_pos:]
    else:
        prefix = run_all_text[:list_end]
        if prefix and not prefix.endswith(("\n", "\r")):
            prefix += newline
        updated = prefix + entry_line + newline + run_all_text[list_end:]

    compile(updated, "run_all.py", "exec")
    return updated, True, entry_line


def inspect_zip_entries(zip_file: zipfile.ZipFile) -> tuple[list[zipfile.ZipInfo], zipfile.ZipInfo]:
    file_entries = [info for info in zip_file.infolist() if not info.is_dir()]
    if not file_entries:
        raise ValueError("Template zip contains no files.")

    py_entries = [info for info in file_entries if info.filename.lower().endswith(".py")]
    if len(py_entries) != 1:
        raise ValueError(
            f"Expected exactly 1 .py file inside template zip, found {len(py_entries)}: "
            f"{[e.filename for e in py_entries]}"
        )

    top_dirs = {info.filename.replace("\\", "/").split("/", 1)[0] for info in file_entries}
    if len(top_dirs) != 1:
        raise ValueError(f"Expected 1 top-level folder inside template zip, found: {sorted(top_dirs)}")

    return file_entries, py_entries[0]


def find_repo_root(explicit_root: str | None) -> Path:
    if explicit_root:
        return Path(explicit_root).resolve()
    cwd = Path.cwd().resolve()
    if (cwd / "!! From laptop" / "General.zip").is_file() and (cwd / "run_all.py").is_file():
        return cwd
    script_based = Path(__file__).resolve().parents[4]
    if (script_based / "!! From laptop" / "General.zip").is_file() and (script_based / "run_all.py").is_file():
        return script_based
    return cwd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy General.zip template into !! From laptop/<folder>, update .py config, and add to run_all.py."
    )
    parser.add_argument("--input-file", default=None, help="Path to input.txt containing Folder name and Source Group ID.")
    parser.add_argument("--folder", default=None, help="New folder name inside '!! From laptop/' (also used for <folder>.py and channel name).")
    parser.add_argument("--source-group", default=None, help="Telegram source group ID (e.g., -1003999892567).")
    parser.add_argument("--repo-root", default=None, help="Path to telegram_forwarder repo root.")
    parser.add_argument("--zip-path", default=None, help="Override path to General.zip.")
    parser.add_argument("--skip-run-all", action="store_true", help="Do not modify run_all.py.")
    parser.add_argument("--push", action="store_true", help="Stage, commit, and push only the new folder and run_all.py.")
    parser.add_argument("--commit-message", default=None, help="Custom git commit message (used with --push).")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print plan without writing files.")
    return parser.parse_args()


def run_git(repo_root: Path, *git_args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *git_args],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and result.returncode != 0:
        msg = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"git {' '.join(git_args)} failed (exit {result.returncode}): {msg}")
    return result


def verify_git_identity(repo_root: Path) -> tuple[str, str]:
    remote_url = run_git(repo_root, "remote", "get-url", "origin").stdout.strip()
    if EXPECTED_REMOTE_SUBSTR not in remote_url:
        raise RuntimeError(
            f"Unexpected origin remote '{remote_url}'. Expected it to contain '{EXPECTED_REMOTE_SUBSTR}'."
        )
    user_name = run_git(repo_root, "config", "--local", "user.name", check=False).stdout.strip()
    if user_name != EXPECTED_GIT_USER:
        raise RuntimeError(
            f"Unexpected local git user.name '{user_name}'. Expected '{EXPECTED_GIT_USER}'."
        )
    return remote_url, user_name


def commit_and_push(
    repo_root: Path,
    folder_name: str,
    stage_paths: list[str],
    commit_message: str,
) -> dict[str, object]:
    verify_git_identity(repo_root)

    # Ensure nothing unrelated is already staged before we add our paths.
    pre_staged = [line for line in run_git(repo_root, "diff", "--cached", "--name-only").stdout.splitlines() if line.strip()]
    if pre_staged:
        raise RuntimeError(
            f"Refusing to commit because unrelated files are already staged: {pre_staged}"
        )

    run_git(repo_root, "add", "--", *stage_paths)
    staged_now = [line for line in run_git(repo_root, "diff", "--cached", "--name-only").stdout.splitlines() if line.strip()]
    if not staged_now:
        raise RuntimeError("No staged changes found after git add.")

    run_git(repo_root, "commit", "-m", commit_message)
    commit_hash = run_git(repo_root, "rev-parse", "--short", "HEAD").stdout.strip()

    push_result = run_git(repo_root, "push", "origin", "main", check=False)
    rebased = False
    if push_result.returncode != 0:
        err_text = (push_result.stderr or push_result.stdout or "").strip()
        if any(marker in err_text.lower() for marker in ("non-fast-forward", "fetch first", "rejected")):
            pull_result = run_git(repo_root, "pull", "--rebase", "--autostash", "origin", "main", check=False)
            if pull_result.returncode != 0:
                run_git(repo_root, "rebase", "--abort", check=False)
                pull_err = (pull_result.stderr or pull_result.stdout or "").strip()
                raise RuntimeError(
                    f"Committed locally ({commit_hash}) for '{folder_name}', but rebase failed (aborted): {pull_err}"
                )
            rebased = True
            commit_hash = run_git(repo_root, "rev-parse", "--short", "HEAD").stdout.strip()
            run_git(repo_root, "push", "origin", "main")
        else:
            raise RuntimeError(
                f"Committed locally ({commit_hash}) for '{folder_name}', but git push failed: {err_text}"
            )

    return {
        "committed": True,
        "commit_hash": commit_hash,
        "commit_message": commit_message,
        "staged_files": staged_now,
        "rebased_before_push": rebased,
        "pushed": True,
    }


def load_input_file(input_path: Path) -> dict[str, str]:
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    values: dict[str, str] = {}
    key_map = {
        "folder name": "folder",
        "folder": "folder",
        "source group id": "source_group",
        "source_group": "source_group",
        "group id": "source_group",
    }
    for raw_line in input_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"Invalid line in {input_path.name} (expected 'Key: Value'): {raw_line}")
        key, val = line.split(":", 1)
        mapped = key_map.get(key.strip().lower())
        if mapped:
            values[mapped] = val.strip()
    return values


def main() -> int:
    configure_utf8_stdio()
    args = parse_args()

    file_values: dict[str, str] = {}
    if args.input_file:
        file_values = load_input_file(Path(args.input_file).resolve())

    raw_folder = args.folder if args.folder is not None else file_values.get("folder", "")
    raw_source_group = args.source_group if args.source_group is not None else file_values.get("source_group", "")

    folder_name = validate_name(raw_folder, "--folder / Folder name")
    source_group = validate_source_group(raw_source_group)
    channel = folder_name
    script_name = script_filename(folder_name)

    repo_root = find_repo_root(args.repo_root)
    laptop_dir = repo_root / "!! From laptop"
    zip_path = Path(args.zip_path).resolve() if args.zip_path else (laptop_dir / "General.zip")
    run_all_path = repo_root / "run_all.py"
    target_dir = laptop_dir / folder_name

    if not zip_path.is_file():
        raise FileNotFoundError(f"Template zip not found: {zip_path}")
    if target_dir.exists():
        raise FileExistsError(f"Target folder already exists: {target_dir}")
    if not args.skip_run_all and not run_all_path.is_file():
        raise FileNotFoundError(f"run_all.py not found: {run_all_path}")

    # Copy General.zip into a temp workspace so the original archive is never touched.
    with tempfile.TemporaryDirectory(prefix="tg_fwd_") as tmp_dir:
        copied_zip = Path(tmp_dir) / "template_copy.zip"
        shutil.copy2(zip_path, copied_zip)

        planned_files: list[tuple[str, bytes]] = []
        sg_line = ""
        ch_line = ""

        with zipfile.ZipFile(copied_zip, "r") as zf:
            file_entries, py_entry = inspect_zip_entries(zf)
            for info in file_entries:
                raw_bytes = zf.read(info.filename)
                base_name = info.filename.replace("\\", "/").rsplit("/", 1)[-1]
                if info.filename == py_entry.filename:
                    updated_bytes, sg_line, ch_line = update_python_template(
                        raw_bytes, source_group, channel, script_name
                    )
                    planned_files.append((script_name, updated_bytes))
                else:
                    planned_files.append((base_name, raw_bytes))

        rel_script_path = f"!! From laptop/{folder_name}/{script_name}"
        run_all_changed = False
        run_all_line = ""
        updated_run_all = ""

        if not args.skip_run_all:
            with run_all_path.open("r", encoding="utf-8", newline="") as f:
                run_all_text = f.read()
            updated_run_all, run_all_changed, run_all_line = compute_run_all_update(run_all_text, rel_script_path)

        stage_paths = [f"!! From laptop/{folder_name}"] + ([] if args.skip_run_all else ["run_all.py"])
        git_info: dict[str, object] | None = None
        commit_message = args.commit_message or f"Add {folder_name} forwarder channel"

        if args.push:
            verify_git_identity(repo_root)

        if not args.dry_run:
            if args.push:
                sync_result = run_git(repo_root, "pull", "--rebase", "--autostash", "origin", "main", check=False)
                if sync_result.returncode != 0:
                    run_git(repo_root, "rebase", "--abort", check=False)
                    err = (sync_result.stderr or sync_result.stdout or "").strip()
                    raise RuntimeError(
                        f"Failed to sync latest origin/main before making changes (nothing created yet): {err}"
                    )
                if not args.skip_run_all:
                    with run_all_path.open("r", encoding="utf-8", newline="") as f:
                        run_all_text = f.read()
                    updated_run_all, run_all_changed, run_all_line = compute_run_all_update(run_all_text, rel_script_path)
            target_dir.mkdir(parents=True, exist_ok=False)
            for out_name, payload in planned_files:
                (target_dir / out_name).write_bytes(payload)
            if not args.skip_run_all and run_all_changed:
                with run_all_path.open("w", encoding="utf-8", newline="") as f:
                    f.write(updated_run_all)
            if args.push:
                git_info = commit_and_push(repo_root, folder_name, stage_paths, commit_message)

    summary = {
        "mode": "dry-run" if args.dry_run else "applied",
        "source_zip": str(zip_path),
        "target_dir": str(target_dir),
        "files": [name for name, _ in planned_files],
        "updated_lines": {
            "source_group": sg_line,
            "channel": ch_line,
        },
        "run_all_updated": run_all_changed,
        "run_all_entry": run_all_line.strip() if run_all_line else None,
        "git_stage_paths": stage_paths,
        "git": git_info if git_info is not None else {"committed": False, "pushed": False},
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
