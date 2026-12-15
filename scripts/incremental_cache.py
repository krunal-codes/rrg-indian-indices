"""Persist observations, plan per-series deltas, and avoid rewriting unchanged caches."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import tempfile
import pandas as pd


def settled_session(india=False, now=None):
    now=now or datetime.now(timezone.utc)
    local=now.astimezone(ZoneInfo('Asia/Kolkata') if india else timezone.utc)
    day=local.date()
    # Conservative world close: all tracked exchanges have settled by 22:00 UTC.
    if local.hour < (16 if india else 22):day-=timedelta(days=1)
    while day.weekday()>4:day-=timedelta(days=1)
    return pd.Timestamp(day)


def update_start(series, initial, target, overlap_days=5):
    valid=series.dropna()
    if valid.empty:return pd.Timestamp(initial)
    latest=pd.Timestamp(valid.index.max()).tz_localize(None).normalize()
    if latest>=pd.Timestamp(target):return None
    return max(pd.Timestamp(initial),latest-pd.Timedelta(days=overlap_days))


def read_frame(path):
    if not path.exists():return pd.DataFrame()
    frame=pd.read_csv(path,index_col=0,parse_dates=True).sort_index()
    frame.index=pd.DatetimeIndex(frame.index).tz_localize(None).normalize()
    return frame.loc[~frame.index.duplicated(keep='last')]


def save_frame(path, frame):
    """Atomic, value-idempotent save; missing updates never delete prior observations."""
    frame=frame.sort_index()
    if path.exists():
        old=read_frame(path)
        try:
            pd.testing.assert_frame_equal(old,frame,check_dtype=False,check_names=False)
            return False
        except AssertionError:pass
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='.observations-',suffix='.csv.gz',dir=path.parent);os.close(fd)
    try:
        frame.to_csv(temp,compression={'method':'gzip','mtime':0});os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)
    return True


@contextmanager
def cache_lock(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.with_suffix('.refresh.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        yield


def merge_observed(old, fresh):
    if fresh.empty:return old
    return fresh.combine_first(old).sort_index()


def serialize_cache(path_getter):
    from functools import wraps
    def decorate(function):
        @wraps(function)
        def call(*args,**kwargs):
            with cache_lock(path_getter(*args,**kwargs)):
                return function(*args,**kwargs)
        return call
    return decorate
