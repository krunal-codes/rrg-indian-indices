"""Run one refresh in an owned process so hung providers can be terminated."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
STEP_IDS = ('india', 'world', 'riskRegime', 'terminal', 'stage2', 'athBreakouts')


def run_refresh_step(step_id, timeout=None):
    if step_id not in STEP_IDS:
        raise ValueError('Unknown refresh step')
    # Macro refresh includes multiple independent FRED/NSDL release histories.
    # Give this larger batch room to finish, while keeping every job bounded.
    if timeout is None:
        timeout = 600 if step_id == 'stage2' else 300 if step_id == 'terminal' else 90
    runtime = ROOT / '.runtime'
    runtime.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='refresh-', dir=runtime) as directory:
        result = Path(directory) / 'result.json'
        with (runtime / f'refresh-{step_id}.log').open('w') as log:
            process = subprocess.Popen([sys.executable, '-u', str(Path(__file__).resolve()), '--step', step_id, '--output', str(result)], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                # Kill the complete owned process group, including downloader children.
                try: os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                process.wait()
                raise RuntimeError(f'{step_id} exceeded {timeout}s; its worker was stopped. The step did not finish; cached data remains available. Retry Refresh All later.') from None
        if not result.exists():
            raise RuntimeError(f'{step_id} worker exited without a result; see .runtime/refresh-{step_id}.log')
        body = json.loads(result.read_text())
        if not body.get('ok'):
            raise RuntimeError(body.get('error', f'{step_id} refresh failed'))
        return body['result']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step', choices=STEP_IDS, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        from api_server import perform_refresh_step
        body = {'ok': True, 'result': perform_refresh_step(args.step)}
    except Exception as exc:
        body = {'ok': False, 'error': str(exc)}
    args.output.write_text(json.dumps(body, allow_nan=False))
