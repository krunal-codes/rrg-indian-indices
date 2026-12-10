"""Start and report a single local Playwright DVM collector; no account secrets."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from threading import Lock

ROOT = Path(__file__).resolve().parents[1]
STATUS_PATH = ROOT / '.runtime' / 'dvm-status.json'
_LOCK = Lock()


def collector_status():
    if not STATUS_PATH.exists():
        return {'state': 'idle', 'message': 'Fetch missing or stale DVM scores. Saved and Stage 2 stocks are prioritized.'}
    data = json.loads(STATUS_PATH.read_text())
    if data.get('state') in ('starting', 'running', 'needs_login'):
        try:
            os.kill(int(data['pid']), 0)
        except (OSError, ValueError, KeyError):
            data = {**data, 'state': 'interrupted', 'message': 'Collector stopped; cached scores are preserved. Resume to continue the queue.'}
    return data


def start_collector(login=False):
    with _LOCK:
        current = collector_status()
        if current.get('state') in ('starting', 'running', 'needs_login'):
            return current
        node = shutil.which('node')
        if not node:
            raise RuntimeError('Node.js is required for the DVM collector')
        runtime = STATUS_PATH.parent
        runtime.mkdir(exist_ok=True)
        args = [node, str(ROOT / 'scripts' / 'collect_dvm.mjs')]
        if login:
            args.append('--login')
        with (runtime / 'dvm-collector.log').open('a') as log:
            process = subprocess.Popen(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        # The worker writes atomic progress after launching. Keep the starter in
        # memory/status so repeated clicks cannot launch another process first.
        from datetime import datetime, timezone
        state = {'state': 'starting', 'pid': process.pid, 'total': 0, 'completed': 0,
                 'updatedAt': datetime.now(timezone.utc).isoformat(), 'message': 'Starting collector browser' if login else 'Starting missing/stale DVM collection'}
        # Do not overwrite progress if the worker already wrote it.
        if collector_status().get('pid') != process.pid:
            temp = STATUS_PATH.with_suffix('.starting.tmp')
            temp.write_text(json.dumps(state))
            temp.replace(STATUS_PATH)
        return state
