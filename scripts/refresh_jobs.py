"""Durable local refresh jobs shared by development and production servers."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / '.runtime'
ACTIVE = ('starting', 'running', 'waiting')


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path, fallback=None):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {} if fallback is None else fallback


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(f'.{os.getpid()}.tmp')
    temporary.write_text(json.dumps(value, allow_nan=False))
    temporary.replace(path)


@contextmanager
def admission():
    RUNTIME.mkdir(exist_ok=True)
    with (RUNTIME / 'refresh-jobs.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, TypeError, ValueError):
        return False


def status(kind):
    result = read(RUNTIME / f'refresh-{kind}-status.json') or {'state': 'idle', 'completed': 0, 'total': 0}
    if result.get('state') in ACTIVE and not alive(result.get('pid')):
        result = {**result, 'state': 'interrupted', 'message': 'Worker stopped; retained data remains available.'}
    return result


def source_updated_at():
    from business_fundamentals import CACHE
    from dvm_cache import get_dvm_cache
    rows = read(CACHE).values()
    dates = [r.get('retrievedAt') or r['retrievedOn'] for r in rows if r.get('retrievedOn') and r.get('state') in ('available', 'delayed', 'stale')]
    dvm_dates = [r['fetchedAt'] for r in get_dvm_cache()['stocks'].values() if r['status'] in ('available', 'partial')]
    return {'screener': max(dates, default=None), 'dvm': max(dvm_dates, default=None)}


def legacy_running():
    return alive(read(RUNTIME / 'refresh-legacy.json').get('pid'))


def reserve_legacy():
    with admission():
        if legacy_running() or status('market').get('state') in ACTIVE or status('slow').get('state') in ACTIVE:
            return False
        write(RUNTIME / 'refresh-legacy.json', {'pid': os.getpid()})
        return True


def release_legacy():
    with admission():
        if read(RUNTIME / 'refresh-legacy.json').get('pid') == os.getpid():
            write(RUNTIME / 'refresh-legacy.json', {})


def statuses():
    from business_fundamentals import status as fundamentals_status
    from dvm_worker import collector_status
    return {'ok': True, 'market': status('market'), 'slow': {**status('slow'), 'sourceUpdatedAt': source_updated_at()},
            'sources': {'screener': fundamentals_status(), 'dvm': collector_status()}}


def start(mode):
    if mode not in ('market', 'slow', 'everything'):
        raise ValueError('Unknown refresh mode')
    with admission():
        current = statuses()
        if mode == 'everything' and any(source.get('state') in ('starting', 'running') for source in current.get('sources', {}).values()):
            return {**current, 'ok':False, 'error':'A source collection is already running; wait for it to finish before Refresh Everything.'}
        kinds = ('market', 'slow') if mode == 'everything' else (mode,)
        if legacy_running() or any(status(k).get('state') in ACTIVE for k in kinds):
            return {**statuses(), 'ok': False, 'error': 'This refresh is already running.'}
        job_id = uuid.uuid4().hex
        with (RUNTIME / 'refresh-jobs.log').open('a') as log:
            process = subprocess.Popen([sys.executable, '-u', str(Path(__file__).resolve()), mode, job_id],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        for kind in kinds:
            previous = status(kind)
            write(RUNTIME / f'refresh-{kind}-status.json', {
                'id': job_id, 'pid': process.pid, 'state': 'waiting' if kind == 'slow' and mode == 'everything' else 'starting',
                'completed': 0, 'total': 7 if kind == 'market' else 2, 'startedAt': now(),
                'lastSuccessfulAt': previous.get('lastSuccessfulAt'),
                'message': 'Waiting for market data' if kind == 'slow' and mode == 'everything' else 'Starting refresh'})
    return statuses()


def run_market(state):
    from refresh_plan import MARKET_STEPS
    from refresh_step import run_refresh_step
    payloads, steps, warnings = {}, [], []
    path = RUNTIME / 'refresh-market-status.json'
    for step, label in MARKET_STEPS:
        state.update(state='running', message=label)
        write(path, state)
        try:
            result = run_refresh_step(step)
            payloads[step] = result['payload']
            warnings.extend(result.get('warnings', []))
            steps.append({'label': label, 'ok': not result.get('error'), 'error': result.get('error')})
        except Exception as exc:
            steps.append({'label': label, 'ok': False, 'error': str(exc)})
        state.update(completed=len(steps), steps=steps, warnings=warnings)
        write(path, state)
    state.update(message='Verifying Top-Down against India RRG')
    write(path, state)
    try:
        # Run a bounded verification process; its CLI publishes atomically only after the gate passes.
        with (RUNTIME / 'refresh-top-down.log').open('w') as log:
            subprocess.run([sys.executable, '-u', str(ROOT / 'scripts/top_down.py')],
                           cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=600)
        steps.append({'label': 'Top-Down verification', 'ok': True})
    except Exception as exc:
        steps.append({'label': 'Top-Down verification', 'ok': False, 'error': str(exc)})
    write(RUNTIME / 'refresh-market-result.json', {'id': state['id'], 'datasets': list(payloads)})
    successful = all(s['ok'] for s in steps)
    state.update(state='complete' if successful else 'partial', completed=len(steps), steps=steps,
                 message='Updated with data warnings' if successful and warnings else 'Updated' if successful else 'Some updates failed; retained data is available',
                 finishedAt=now())
    if successful:
        state['lastSuccessfulAt'] = state['finishedAt']
    write(path, state)


def run_slow(state):
    from business_fundamentals import start_collection, status as business_status
    from dvm_worker import start_collector, collector_status
    path = RUNTIME / 'refresh-slow-status.json'
    sources = {}
    for key, starter in (('screener', start_collection), ('dvm', start_collector)):
        try:
            sources[key] = starter()
        except Exception as exc:
            sources[key] = {'state': 'unavailable', 'message': str(exc)}
    while True:
        for key, getter in (('screener', business_status), ('dvm', collector_status)):
            if sources[key].get('state') in ('starting', 'running'):
                sources[key] = getter()
        running = any(s.get('state') in ('starting', 'running') for s in sources.values())
        state.update(state='running', sources=sources, completed=sum(s.get('state') not in ('starting', 'running') for s in sources.values()),
                     message='Updating Screener fundamentals and Trendlyne DVM scores')
        # Successful observations only; failed attempts never advance these clocks.
        state['sourceUpdatedAt'] = source_updated_at()
        write(path, state)
        if not running:
            break
        time.sleep(2)
    successful = all(s.get('state') == 'complete' and not s.get('failures', 0) and not s.get('unresolved', 0) for s in sources.values())
    state.update(state='complete' if successful else 'partial', finishedAt=now(),
                 message='Updated' if successful else 'Some sources need attention; retained observations are available')
    if successful:
        state['lastSuccessfulAt'] = state['finishedAt']
    write(path, state)


def run(mode, job_id):
    # Parent publishes PID and reservation before this process starts working.
    with admission():
        pass
    for kind in (('market', 'slow') if mode == 'everything' else (mode,)):
        state = status(kind)
        if state.get('id') != job_id:
            return
        try:
            (run_market if kind == 'market' else run_slow)(state)
        except Exception as exc:
            state.update(state='failed', message=str(exc), finishedAt=now())
            write(RUNTIME / f'refresh-{kind}-status.json', state)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('market', 'slow', 'everything'))
    parser.add_argument('job_id')
    args = parser.parse_args()
    run(args.mode, args.job_id)
