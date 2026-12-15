"""Offline validation of the migrated real pilot; writes no database rows."""
from collections import Counter
from datetime import datetime, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from dvmg_store import EvidenceStore, ROOT, TABLES_V1, now, rebuild
from import_dvmg_pilot import PilotImport
from query_dvmg_evidence import financial_view, revision_view, membership_view


def main():
    path = ROOT / 'data/dvmg/evidence.sqlite'
    store = EvidenceStore.readonly(path)
    snapshot = store.snapshot()
    clock = store.db.execute('SELECT min(first_observed_at) FROM version_link_observations').fetchone()[0]
    before = (datetime.fromisoformat(clock.replace('Z', '+00:00')) - timedelta(microseconds=1)).isoformat().replace('+00:00', 'Z')
    backups = sorted(path.parent.glob('backups/evidence-v1-*.sqlite'))
    assert backups, 'Migration backup required'
    backup = EvidenceStore.readonly(backups[-1])
    old = backup.snapshot()
    unchanged = {table: old['tables'][table] == snapshot['tables'][table]
                 for table in TABLES_V1 if table != 'store_meta'}
    assert all(unchanged.values()), 'Migration changed existing evidence'
    cutoff = now()
    financial = financial_view(store, cutoff)
    prior = revision_view(store, before)
    current = revision_view(store, cutoff)
    prior_counts = dict(Counter(g['status'] for g in prior['groups']))
    current_counts = dict(Counter(g['status'] for g in current['groups']))
    assert prior_counts == {'conflict': 2, 'consistent_observations': 148}
    assert current_counts == {'selected': 150}
    members = {date: membership_view(store, cutoff, date) for date in ['2026-09-29','2026-09-30','2026-09-28']}
    assert all(len(members[d]['members']) == 501 for d in ['2026-09-29','2026-09-30'])
    assert members['2026-09-28']['status'] == 'unavailable'
    original = financial_view(store, cutoff, mode='original-vintage')
    historical = financial_view(store, '2021-06-11T12:00:00Z')
    assert not original['groups'] and not historical['groups']
    assert store.snapshot()['logical_sha256'] == snapshot['logical_sha256']
    with TemporaryDirectory(prefix='dvmg-view-audit-') as tmp:
        # Re-import a rebuilt copy so the audited live store stays read-only.
        restored = rebuild(snapshot, Path(tmp) / 'v2.sqlite')
        verification = restored.verify()
        PilotImport(restored).run()
        assert restored.snapshot()['logical_sha256'] == snapshot['logical_sha256']
        restored.close()
        legacy = rebuild(old, Path(tmp) / 'v1.sqlite')
        assert legacy.snapshot()['logical_sha256'] == old['logical_sha256']
        legacy.close()
    result = {
        'validated_at': cutoff, 'schema_version': store.schema_version,
        'verification': verification, 'migration_backup': str(backups[-1].relative_to(ROOT)),
        'legacy_logical_sha256': old['logical_sha256'], 'legacy_tables_unchanged': unchanged,
        'relationship_first_observed_at': clock, 'prior_relationship_cutoff': before,
        'revision_status_before_relationship': prior_counts,
        'revision_status_after_relationship': current_counts,
        'financial_status_counts': dict(Counter(g['status'] for g in financial['groups'])),
        'financial_scope_counts': dict(Counter(g['dimensions']['scope_status'] for g in financial['groups'])),
        'membership': {d: {'status': v['status'], 'members': len(v['members'])} for d,v in members.items()},
        'original_vintage_financial_groups': len(original['groups']),
        'historical_2021_financial_groups': len(historical['groups']),
        'read_only_queries_unchanged_digest': True, 'repeat_import_unchanged_digest': True,
        'v1_rebuild_unchanged_digest': True, 'v2_rebuild_unchanged_digest': True,
        'limitation': 'Locally observed evidence only; no certified original publication or complete historical universe.'}
    backup.close(); store.close()
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
