"""Import a rendered Trendlyne screen through a normal, isolated reader browser."""
import json
import os
import signal
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parents[1]


def validate_trendlyne_url(value):
    parts = urlsplit(value)
    if parts.scheme != 'https' or parts.netloc not in ('trendlyne.com','www.trendlyne.com') or not re.fullmatch(r'/fundamentals/stock-screener/\d+/[A-Za-z0-9_-]+/',parts.path):
        raise ValueError('Use a Trendlyne stock-screener results link')
    return value


def import_trendlyne_screen(url):
    validate_trendlyne_url(url)
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node.js is required to read Trendlyne screen links')
    process = subprocess.Popen([node,str(ROOT/'scripts/import_trendlyne_screen.mjs'),url],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
    try:
        stdout, _ = process.communicate(timeout=240)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid,signal.SIGTERM)
        try: process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL)
            process.communicate()
        raise RuntimeError('Trendlyne list import timed out; no partial list was imported.')

    try:
        data=json.loads(stdout.strip().splitlines()[-1])
    except (ValueError,IndexError):
        raise RuntimeError('Trendlyne reader could not start. Try importing its CSV export instead.')
    if process.returncode or not data.get('ok'):
        raise RuntimeError(data.get('error','Trendlyne screen import failed'))
    return data


def analyze_imported_screen(symbols, screen_url=None):
    from generate_stage2_stocks import analyze_custom_symbols
    if screen_url and 'trendlyne.com' in screen_url:
        imported = import_trendlyne_screen(screen_url)
        if not imported['symbols']:
            raise ValueError('This Trendlyne screen currently has no matching stocks')
        if len(imported['symbols']) > 500:
            raise ValueError('This screen exceeds the 500-stock import limit. Narrow the Trendlyne screen first; no partial list was imported.')
        observed=imported.get('scores',[])
        if observed:
            from dvm_cache import merge_dvm_rows
            merge_dvm_rows(observed)
        payload = analyze_custom_symbols(symbols=imported['symbols'])
        return {**payload, 'listSource':'Trendlyne', 'listSourceUrl':imported['sourceUrl'],
                'listTitle':imported['title'], 'listImportedAt':imported['importedAt'], 'listImportedCount':imported['total'], 'listDvmCount':sum(row.get('status')=='available' for row in observed)}
    payload = analyze_custom_symbols(symbols=symbols, screener_url=screen_url)
    return {**payload, 'listSource':'Screener.in' if screen_url else 'Custom symbols', 'listSourceUrl':screen_url}


def start_trendlyne_login(url):
    validate_trendlyne_url(url)
    node = shutil.which('node')
    if not node:
        raise RuntimeError('Node.js is required for the Trendlyne reader')
    runtime = ROOT / '.runtime'
    runtime.mkdir(exist_ok=True)
    lock = runtime / 'trendlyne-import.lock'
    if lock.exists():
        try:
            os.kill(int(lock.read_text()),0)
            raise RuntimeError('Close the existing Trendlyne reader window before opening another one.')
        except (ProcessLookupError, ValueError): pass
    with (runtime / 'trendlyne-import-login.log').open('a') as log:
        process = subprocess.Popen([node,str(ROOT/'scripts/import_trendlyne_screen.mjs'),url,'--login'],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    _wait_reader_window(process,runtime / 'trendlyne-import-window.json')
    return {'started':True,'pid':process.pid}


def _wait_reader_window(process, path, timeout=35):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if process.poll() is not None:
            raise RuntimeError('The Trendlyne sign-in browser did not open. Check the reader browser installation and try again.')
        try:
            state=json.loads(path.read_text())
            if state.get('pid')==process.pid and state.get('state')=='open':
                return
        except (OSError,ValueError): pass
        time.sleep(.2)
    raise RuntimeError('The Trendlyne sign-in window is taking longer than expected. Check for a separate Chromium window before retrying.')
