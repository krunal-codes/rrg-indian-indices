"""Serve the last observed snapshot while one background worker recalculates.

UI requests never wait for a full-universe stock replay. An old snapshot is explicitly
labelled; failed recalculation never overwrites it or invents current analytics.
"""
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from threading import Lock, Thread
import time
from top_down import ROOT, build_payload, input_paths

_lock=Lock()
_payload=None
_running=False
_error=None
_last_attempt=0.
_last_signature=None


def _input_signature():
    return (datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat(),
            tuple((str(path),path.stat().st_mtime_ns,path.stat().st_size) for path in input_paths() if path.exists()))


def _recalculate():
    global _payload,_running,_error,_last_signature
    try:
        before=_input_signature()
        fresh=build_payload()
        after=_input_signature()
        with _lock:
            _payload=fresh;_error=None
            # A concurrent market refresh must trigger another pass, never a false current status.
            _last_signature=before if before==after else None
    except Exception:
        with _lock:_error='Recalculation unavailable; the last observed snapshot is retained.'
    finally:
        with _lock:_running=False


def current_payload():
    global _payload,_running,_last_attempt
    with _lock:
        if _payload is None:
            path=ROOT/'src/data/topDown.json'
            _payload=json.loads(path.read_text())
        if not _running and _input_signature()!=_last_signature and time.monotonic()-_last_attempt>=30:
            _running=True;_last_attempt=time.monotonic()
            Thread(target=_recalculate,name='top-down-recalculate',daemon=True).start()
        return {'ok':True,'payload':_payload,'recalculating':_running,'recalculationError':_error}
