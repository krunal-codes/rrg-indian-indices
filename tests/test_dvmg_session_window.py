"""Synthetic fixtures for calendar coverage and explicitly local identity matches."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dvmg_session_window as window
from dvmg_store import EvidenceStore

FIRST='2026-12-11T10:00:00Z';LATER='2026-12-12T10:00:00Z'


def test_calendar_holiday_weekends_and_explicit_special_opening_are_distinct():
    grid=window.calendar_grid('2026-06-15','2026-06-30',{'2026-06-26':'Synthetic holiday'})
    assert sum(c['calendar_status']=='planned_open' for c in grid)==11
    assert sum(c['calendar_status']=='weekend' for c in grid)==4
    assert next(c for c in grid if c['date']=='2026-06-26')['calendar_status']=='declared_holiday'
    assert window.calendar_grid('2026-06-20','2026-06-20',{},['2026-06-20'])[0]['calendar_status']=='planned_open'
    with pytest.raises(ValueError):window.calendar_grid('2026-06-20','2026-06-20',{'2026-06-20':'closed'},['2026-06-20'])
    with pytest.raises(ValueError):window.calendar_grid('2026-01-01','2026-12-31',{})


def source(store,tmp_path):
    p=tmp_path/'raw.txt';p.write_text('Synthetic calendar and daily evidence')
    return store.source('fixture',{},artifact_sha=store.artifact(p.name))


def add_session(store,src,day,series):
    store.observe('event','pilot:VAML',day,{'record_type':'identity_session_observation','session_date':day,
        'observation_status':'observed','series':series,'observed_rows':[{'symbol':'VAML','isin':window.ISIN,'series':series}]},
        links=[(src,'original')],quality=[])


def add_calendar(store,src):
    grid=window.calendar_grid(window.START,window.END,{'2026-06-26':'Synthetic holiday'})
    store.observe('event','calendar:NSE:CM','fixture-calendar',{'record_type':'exchange_calendar_scope',
        'start':window.START,'end':window.END,'grid':grid},links=[(src,'original')],quality=[])
    return grid


def test_missing_sessions_are_incomplete_and_closed_day_evidence_is_a_conflict(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        src=source(s,tmp_path);grid=add_calendar(s,src)
        add_session(s,src,'2026-06-15','BE')
    assert window.window_view(s,'2026-12-11T09:59:59Z')['status']=='calendar_unavailable'
    assert window.window_view(s,LATER)['status']=='incomplete'
    with s.db:
        for c in grid:
            if c['calendar_status']=='planned_open' and c['date']!='2026-06-15':add_session(s,src,c['date'],'BE')
    assert window.window_view(s,LATER)['complete_for_reviewed_plan'] is True
    with s.db:add_session(s,src,'2026-06-26','BE')
    assert window.window_view(s,LATER)['status']=='calendar_conflict'
    s.close()


def test_exact_match_never_changes_series_or_grants_backtest_permission(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        src=source(s,tmp_path);add_session(s,src,'2026-06-15','BE')
    good=window.exact_reconciliation(s,LATER,'2026-06-15',symbol='VAML',isin=window.ISIN,series='BE')
    assert good['local_reconciliation_allowed'] and not good['historical_backtest_allowed']
    for changes in [{'series':'EQ'},{'isin':'INE000A01011'},{'symbol':'OTHER'}]:
        args=dict(symbol='VAML',isin=window.ISIN,series='BE');args.update(changes)
        assert not window.exact_reconciliation(s,LATER,'2026-06-15',**args)['local_reconciliation_allowed']
    assert not window.exact_reconciliation(s,FIRST,'2026-06-16',symbol='VAML',isin=window.ISIN,series='BE')['local_reconciliation_allowed']
    s.close()
