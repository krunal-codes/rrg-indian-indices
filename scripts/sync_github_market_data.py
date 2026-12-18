#!/usr/bin/env python3
"""Safely sync market-data updates committed by GitHub Actions on origin/main."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME_DIR = ROOT / ".runtime"
STATUS_FILE = RUNTIME_DIR / "refresh-market-status.json"
SYNC_STATE_FILE = RUNTIME_DIR / "last-github-data-sync.json"

DATA_PATHS = [
    "rrg-indian-indices/data/processed",
    "world-rrg/data/processed",
    "data/india-rrg",
    "data/monthly_cash_fii_dii_history.csv",
    "data/nsdl_daily_fpi_history.csv",
    "data/nse_fii_dii_history.csv",
    "src/data",
]


def run_git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=check,
    )


def local_refresh_running() -> bool:
    if not STATUS_FILE.exists():
        return False
    try:
        data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
        return data.get("state") == "running"
    except Exception:
        return False


def existing_remote_paths(ref: str) -> list[str]:
    valid: list[str] = []
    for rel in DATA_PATHS:
        res = run_git("cat-file", "-e", f"{ref}:{rel}", check=False)
        if res.returncode == 0:
            valid.append(rel)
    return valid


def sync(dry_run: bool = False) -> int:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    if local_refresh_running():
        print("Skipping sync: local market refresh is currently running.")
        return 0

    run_git("fetch", "origin", "main", "--quiet")
    remote_sha = run_git("rev-parse", "origin/main").stdout.strip()

    if SYNC_STATE_FILE.exists():
        try:
            prev = json.loads(SYNC_STATE_FILE.read_text(encoding="utf-8"))
            if prev.get("remoteSha") == remote_sha:
                print(f"Already synced to origin/main ({remote_sha[:8]}).")
                return 0
        except Exception:
            pass

    branch = run_git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    dirty = bool(run_git("status", "--porcelain").stdout.strip())
    paths = existing_remote_paths("origin/main")

    if dry_run:
        mode = "git pull --ff-only origin main" if (branch == "main" and not dirty) else f"git checkout origin/main -- {len(paths)} data paths"
        print(f"[dry-run] Would sync origin/main ({remote_sha[:8]}) via: {mode}")
        return 0

    if branch == "main" and not dirty:
        run_git("pull", "--ff-only", "origin", "main")
        mode = "ff-only-pull"
    elif paths:
        run_git("checkout", "origin/main", "--", *paths)
        mode = "data-paths-checkout"
    else:
        print("No matching market data paths found on origin/main.")
        return 0

    SYNC_STATE_FILE.write_text(
        json.dumps(
            {
                "remoteSha": remote_sha,
                "syncedAt": datetime.now(timezone.utc).isoformat(),
                "branch": branch,
                "mode": mode,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Synced market data from origin/main ({remote_sha[:8]}) via {mode}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print sync plan without modifying files.")
    args = parser.parse_args()
    try:
        return sync(dry_run=args.dry_run)
    except subprocess.CalledProcessError as exc:
        print(f"Sync failed: {exc.stderr or exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
