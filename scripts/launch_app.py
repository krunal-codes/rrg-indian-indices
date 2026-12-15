#!/usr/bin/env python3
"""Start this checkout's local services and open its dashboard from Finder."""
from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / '.runtime'
STATE_FILE = RUNTIME / 'services.json'


def find_program(name):
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f'{name} was not found. Install {name} and double-click RRG again.')
    return path


def owns_process(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        result = subprocess.run(['/usr/sbin/lsof', '-a', '-p', str(pid), '-d', 'cwd', '-Fn'], capture_output=True, text=True)
        return f'n{ROOT}' in result.stdout.splitlines()
    except (OSError, ValueError):
        return False


def healthy(url, api=False):
    try:
        with urlopen(url, timeout=2) as response:
            body = response.read()
            return bool(json.loads(body).get('ok')) if api else b'id="root"' in body
    except (OSError, URLError, ValueError):
        return False


def available_port(preferred):
    for port in range(preferred, preferred + 20):
        with socket.socket() as sock:
            try:
                sock.bind(('127.0.0.1', port))
                return port
            except OSError:
                continue
    raise RuntimeError(f'No free local port near {preferred}. Close an unused local server and try again.')


def start(command, log_name, env):
    with (RUNTIME / log_name).open('a') as log:
        process = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return process


def wait_ready(process, url, log_name, api=False, timeout=180):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if process.poll() is not None:
            raise RuntimeError(f'Service stopped during startup. Details: {RUNTIME / log_name}')
        if healthy(url, api):
            return
        time.sleep(.5)
    raise RuntimeError(f'Service is taking longer than expected. Details: {RUNTIME / log_name}')


def save_state(state):
    temporary = STATE_FILE.with_suffix('.tmp')
    temporary.write_text(json.dumps(state, indent=2))
    temporary.replace(STATE_FILE)


def open_browser_url(url, prefer_chrome=True):
    chrome = Path('/Applications/Google Chrome.app')
    if prefer_chrome and chrome.exists():
        subprocess.run(['/usr/bin/open', '-a', 'Google Chrome', url], check=True)
    else:
        subprocess.run(['/usr/bin/open', url], check=True)


def launch(open_browser=True):
    RUNTIME.mkdir(exist_ok=True)
    with (RUNTIME / 'launcher.lock').open('w') as lock:
        # Multiple double-clicks join the same startup, then reuse the running services.
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            state = json.loads(STATE_FILE.read_text())
        except (OSError, ValueError):
            state = {}
        env = os.environ.copy()
        env['PATH'] = os.pathsep.join([str(Path.home() / '.local/bin'), '/opt/homebrew/bin', '/usr/local/bin', env.get('PATH', ''), '/usr/bin', '/bin', '/usr/sbin', '/sbin'])
        os.environ['PATH'] = env['PATH']
        backend_port = state.get('backend_port', 8788)
        api_url = f'http://127.0.0.1:{backend_port}'
        if not (owns_process(state.get('backend_pid')) and healthy(api_url + '/api/health', api=True)):
            backend_port = available_port(backend_port)
            api_url = f'http://127.0.0.1:{backend_port}'
            env['RRG_API_PORT'] = str(backend_port)
            print('Starting backend (first startup may prepare dependencies)…', flush=True)
            process = start([find_program('uv'), 'run', '--python', '3.12', '--with-requirements', 'requirements-api.txt', 'python', '-u', 'scripts/api_server.py'], 'backend.log', env)
            state.update(backend_pid=process.pid, backend_port=backend_port)
            save_state(state)
            wait_ready(process, api_url + '/api/health', 'backend.log', api=True)
        else:
            print('Backend is already running.', flush=True)

        frontend_port = state.get('frontend_port', 5175)
        app_url = f'http://127.0.0.1:{frontend_port}/dashboard'
        if not (state.get('frontend_api_port') == backend_port and owns_process(state.get('frontend_pid')) and healthy(app_url)):
            npm = find_program('npm')
            if not (ROOT / 'node_modules/vite').exists():
                print('Preparing frontend dependencies…', flush=True)
                subprocess.run([npm, 'ci'], cwd=ROOT, env=env, check=True)
            frontend_port = available_port(frontend_port)
            app_url = f'http://127.0.0.1:{frontend_port}/dashboard'
            env['RRG_API_TARGET'] = api_url
            print('Starting frontend…', flush=True)
            process = start([npm, 'run', 'dev', '--', '--host', '127.0.0.1', '--port', str(frontend_port), '--strictPort'], 'frontend.log', env)
            state.update(frontend_pid=process.pid, frontend_port=frontend_port, frontend_api_port=backend_port)
            save_state(state)
            wait_ready(process, app_url, 'frontend.log', timeout=60)
        else:
            print('Frontend is already running.', flush=True)
        print(f'RRG is ready: {app_url}', flush=True)
        if open_browser:
            open_browser_url(app_url)
        print('You can close this window. The app will keep running.', flush=True)
        return app_url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-open', action='store_true', help='Start/check services without opening a browser')
    args = parser.parse_args()
    try:
        launch(open_browser=not args.no_open)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f'RRG could not start: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
