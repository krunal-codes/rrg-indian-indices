"""Synthetic isolated evidence exercises no-look-ahead and provenance admission."""
import json
from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from dvmg_store import EvidenceStore, rebuild, utc

FIRST = '2026-12-11T05:00:00+00:00'


def evidence(store, tmp_path, *, status='verified'):
    path = tmp_path / 'source.txt'
    path.write_text('isolated synthetic source bytes')
    sha = store.artifact('source.txt')
    return store.source('fixture-source', {'url':'https://example.test/filing',
                        'retrieved_at':'2026-12-10T01:00:00+00:00'}, status=status, artifact_sha=sha)


def observe(store, source, *, payload=None, review=None):
    return store.observe('financial', 'fixture:issuer', 'FY26:revenue',
        payload or {'reported_value':'0','public_available_at':None,'point_in_time_ready':False},
        links=[(source, 'original')], quality=['uncertified_publication'],
        period_end='2026-03-31', reviewed_at=review)


def test_claimed_old_period_cannot_become_a_historical_signal(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite', root=tmp_path, observed_at=FIRST)
    with s.db:
        source = evidence(s, tmp_path)
        observe(s, source)
    assert s.query('2026-08-03T23:59:59+05:30') == []
    assert s.query('2026-12-11T10:29:59+05:30') == []
    assert len(s.query('2026-12-11T10:30:00+05:30')) == 1
    assert s.query('2030-01-01T00:00:00Z', mode='original-vintage') == []
    with pytest.raises(ValueError): s.query('2026-12-11')
    s.close()


def test_review_after_import_stays_unavailable_until_review_cutoff(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite', root=tmp_path, observed_at=FIRST)
    with s.db:
        observe(s, evidence(s,tmp_path), review='2026-12-11T13:00:00+05:30')
    assert s.query('2026-12-11T07:29:59Z') == []
    assert len(s.query('2026-12-11T07:30:00Z')) == 1
    assert utc('2026-12-11T13:00:00+05:30') == '2026-12-11T07:30:00.000000Z'
    s.close()


def test_repeat_import_is_idempotent_and_first_observation_is_immutable(tmp_path):
    path = tmp_path/'e.sqlite'
    s = EvidenceStore(path, root=tmp_path, observed_at=FIRST)
    with s.db: key = observe(s, evidence(s,tmp_path))
    before = s.snapshot()['logical_sha256']; s.close()
    s = EvidenceStore(path, root=tmp_path, observed_at='2026-12-12T01:00:00Z')
    with s.db: assert observe(s, evidence(s,tmp_path)) == key
    assert s.snapshot()['logical_sha256'] == before
    with pytest.raises(sqlite3.IntegrityError, match='append-only'):
        s.db.execute("UPDATE observations SET first_observed_at='2020' WHERE observation_key=?", (key,))
    with pytest.raises(sqlite3.IntegrityError, match='append-only'):
        s.db.execute('DELETE FROM observations')
    s.close()


def test_quarantine_or_certified_flag_cannot_be_promoted_by_import(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite', root=tmp_path, observed_at=FIRST)
    with s.db: source = evidence(s,tmp_path,status='quarantined')
    with pytest.raises(sqlite3.IntegrityError, match='must be verified'):
        with s.db: observe(s,source)
    assert s.db.execute('SELECT count(*) FROM observations').fetchone()[0] == 0
    with pytest.raises(ValueError, match='does not certify'):
        observe(s, source, payload={'point_in_time_ready':True})
    with pytest.raises(sqlite3.IntegrityError):
        s.db.execute("INSERT INTO observations VALUES ('fake','financial','issuer',NULL,'metric',NULL,NULL,?,?,?,'[]','{}')",
                     (utc(FIRST),utc(FIRST),utc(FIRST)))
    s.close()


def test_raw_hash_failure_and_failed_transaction_leave_no_partial_records(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite', root=tmp_path, observed_at=FIRST)
    with pytest.raises(ValueError):
        with s.db:
            source = evidence(s,tmp_path)
            observe(s,source)
            s.artifact('source.txt',expected_sha='0'*64)
    assert s.db.execute('SELECT count(*) FROM sources').fetchone()[0] == 0
    assert s.db.execute('SELECT count(*) FROM observations').fetchone()[0] == 0
    with pytest.raises(ValueError): s.artifact('../secret.txt')
    s.close()


def test_equity_debt_and_dummy_are_distinct_security_references(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite', root=tmp_path, observed_at=FIRST)
    equity = s.security('INE202B01012','EQ','equity')
    component = s.security('INE202B01012','INDEX_COMPONENT','index_component')
    debt = s.security('INE202B07HN7','N4','debt')
    assert len({equity,component,debt}) == 3
    with pytest.raises(ValueError): s.security('', 'EQ', 'equity')
    s.close()


def test_zero_and_nil_survive_snapshot_rebuild_without_manufacturing_values(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite', root=tmp_path, observed_at=FIRST)
    with s.db:
        source = evidence(s,tmp_path)
        for state, value in [('numeric','0'),('nil',None)]:
            s.observe('revision_fact','fixture',state,{'state':state,'value':value},
                      links=[(source,'original')],quality=['uncertified_publication'])
    snapshot = s.snapshot()
    restored = rebuild(snapshot,tmp_path/'restored.sqlite',root=tmp_path)
    assert restored.verify()['logical_sha256'] == snapshot['logical_sha256']
    values = {json.loads(r['payload_json'])['state']:json.loads(r['payload_json'])['value']
              for r in restored.query('2026-12-12T00:00:00Z')}
    assert values == {'numeric':'0','nil':None}
    with pytest.raises(ValueError,match='new destination'):
        rebuild(snapshot,tmp_path/'restored.sqlite',root=tmp_path)
    modified = json.loads(json.dumps(snapshot)); modified['tables']['observations'][0]['natural_key']='changed'
    with pytest.raises(ValueError,match='hash mismatch'):
        rebuild(modified,tmp_path/'bad.sqlite',root=tmp_path)
    restored.close(); s.close()


def test_frozen_report_supports_rebuild_after_original_report_changes(tmp_path):
    path = tmp_path/'review.json'; path.write_text('{"quality":"unverified"}')
    s = EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db: s.report('review.json')
    snapshot = s.snapshot(); path.write_text('{"quality":"changed"}')
    restored = rebuild(snapshot,tmp_path/'restored.sqlite',root=tmp_path)
    assert restored.verify()['logical_sha256'] == snapshot['logical_sha256']
    restored.close(); s.close()


def test_later_support_is_not_backdated_or_counted_as_another_financial_fact(tmp_path):
    path = tmp_path/'e.sqlite'
    s = EvidenceStore(path,root=tmp_path,observed_at=FIRST)
    with s.db: source=evidence(s,tmp_path); key=observe(s,source)
    s.close()


    s = EvidenceStore(path,root=tmp_path,observed_at='2026-12-12T01:00:00Z')
    with s.db:
        path = tmp_path/'later.json'; path.write_text('{"review":"later supporting observation"}')
        _, support = s.report('later.json')
        same = s.observe('financial','fixture:issuer','FY26:revenue',
            {'reported_value':'0','public_available_at':None,'point_in_time_ready':False},
            links=[(source,'original'),(support,'supporting')],quality=['uncertified_publication'],period_end='2026-03-31')
    assert same == key
    assert len(s.query('2026-12-13T00:00:00Z')) == 1
    assert len(s.evidence_at(key,'2026-12-11T06:00:00Z')) == 1
    assert len(s.evidence_at(key,'2026-12-12T01:00:00Z')) == 2
    s.close()


def test_changed_vendor_snapshot_with_same_count_remains_a_separate_observation(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    keys = []
    with s.db:
        for name in ['first','changed']:
            (tmp_path/f'{name}.json').write_text(json.dumps({'member':name}))
            _, source = s.report(f'{name}.json')
            keys.append(s.observe('membership','index:fixture','same-date',{'members':1},
                        links=[(source,'supporting')],quality=['vendor_historical_record']))
    assert keys[0] != keys[1]
    assert len(s.query('2026-12-12T00:00:00Z',kind='membership')) == 2
    s.close()
