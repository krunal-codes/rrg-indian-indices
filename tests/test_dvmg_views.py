"""Synthetic fixtures only: conflicting filings never become convenient values."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from dvmg_store import EvidenceStore, canonical, rebuild
from query_dvmg_evidence import eligible_versions, financial_view, membership_view, revision_view

FIRST = '2026-12-11T05:00:00Z'
LATER = '2026-12-12T05:00:00Z'


def source(store, name):
    file = store.root / (name + '.txt')
    file.write_text('Synthetic evidence for ' + name)
    return store.source(name, {'retrieved_at':'2026-12-10T00:00:00Z'}, artifact_sha=store.artifact(file.name))


def financial(store, src, value, **changes):
    f = dict(statement_basis='consolidated',accounting_regime='Ind AS',accounting_model='non_financial',
             period_start='2025-04-01',period_end='2026-03-31',period_kind='annual',metric='revenue',
             value_inr_crore=value, public_available_at=None,point_in_time_ready=False)
    f.update(changes)
    return store.observe('financial','fixture:issuer','revenue',f,links=[(src,'original')],quality=['uncertified_publication'],
                         period_start=f['period_start'],period_end=f['period_end'])


def relationship(store, before, after, changes=None):
    evidence = {'comparison_source':source(store,'comparison'),'metadata_source':source(store,'metadata'),
                'changes': changes or [], 'original_vintage_certified':False}
    store.record_version(before,after,'fixture-correction',evidence)
    return evidence


def xml_fact(value, state='numeric', name='FundsUtilised'):
    return {'aspects':{'concept':'{urn:fixture}' + name,'context':['same-entity','2026-06-30'],'unit':'INR' if state!='text' else None,'language':None},
            'state':state,'value':value,'context_id':'OneD','unit_id':'INR' if state!='text' else None,'decimals':'0','precision':None}


def filing(store, src, value=None, *, state='numeric', include=True, basis='Standalone'):
    facts = [xml_fact(basis,'text','NatureOfReportStandaloneConsolidated')]
    if include: facts.append(xml_fact(value,state))
    for f in facts:
        store.observe('revision_fact','fixture:issuer',src + ':' + f['aspects']['concept'],f,
                      links=[(src,'original')],quality=['uncertified_publication'])


def funds(result):
    return next(g for g in result['groups'] if g['dimensions']['aspects']['concept'].endswith('}FundsUtilised'))


def test_financial_conflicts_are_explicit_and_scopes_never_mix(tmp_path):
    s = EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        a,b=source(s,'a'),source(s,'b')
        financial(s,a,'9');financial(s,b,'12')
        financial(s,b,'30',statement_basis='standalone')
        financial(s,b,'40',period_start='2025-10-01',period_kind='half_year')
        financial(s,b,'50',accounting_regime=None)
    result=financial_view(s,LATER)
    assert len(result['groups'])==4
    conflict=next(g for g in result['groups'] if g['status']=='conflict')
    assert conflict['value'] is None and conflict['selected_observation_key'] is None
    assert len(conflict['candidate_observation_keys'])==2
    s.close()


def test_revision_order_requires_knowledge_of_relationship_not_latest_import(tmp_path):
    path=tmp_path/'e.sqlite'
    s=EvidenceStore(path,root=tmp_path,observed_at=FIRST)
    with s.db:
        a,b=source(s,'a'),source(s,'b');financial(s,a,'9');new=financial(s,b,'12')
    s.close()
    s=EvidenceStore(path,root=tmp_path,observed_at=LATER)
    with s.db:relationship(s,a,b)
    old=financial_view(s,'2026-12-11T23:59:59Z')['groups'][0]
    assert old['status']=='conflict' and old['value'] is None
    current=financial_view(s,'2026-12-12T10:30:00+05:30')['groups'][0]
    assert current['value']=='12' and current['selected_observation_key']==new
    assert financial_view(s,'2030-01-01T00:00:00Z',mode='original-vintage')['groups']==[]
    s.close()


def test_nil_revision_supersedes_zero_without_fallback(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        a,b=source(s,'a'),source(s,'b')
        filing(s,a,'0');filing(s,b,None,state='nil');relationship(s,a,b)
    result=funds(revision_view(s,LATER))
    assert result['status']=='unavailable' and result['state']=='nil' and result['value'] is None
    assert result['selected_source_keys']==[b]
    s.close()


def test_explicit_removed_fact_is_a_tombstone_not_an_old_value(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        a,b=source(s,'a'),source(s,'b');filing(s,a,'9');filing(s,b,include=False)
        relationship(s,a,b,[{'kind':'removed','before':xml_fact('9'),'after':None}])
    result=funds(revision_view(s,LATER))
    assert result['status']=='removed' and result['value'] is None
    assert result['selected_source_keys']==[b]
    s.close()


def test_cyclic_version_graph_does_not_choose_a_value(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        a,b=source(s,'a'),source(s,'b');filing(s,a,'9');filing(s,b,'12')
        relationship(s,a,b);relationship(s,b,a)
    result=funds(revision_view(s,LATER))
    assert result['status']=='version_conflict' and result['value'] is None
    s.close()


def test_membership_requires_both_exact_claim_date_and_knowledge_cutoff(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        src=source(s,'members')
        obs=s.observe('membership','index:nse:nifty_500','2026-09-30',{'members':1},links=[(src,'supporting')],
                      quality=['vendor_historical_record'],period_end='2026-09-30')
        member=s.security('INE0Y9J01020','INDEX_COMPONENT','index_component')
        s.db.execute('INSERT INTO membership_members VALUES (?,?,?,?)',(obs,member,'HEGRAPHITE','resolved alias, not tradability proof'))
    assert membership_view(s,'2026-09-30T23:59:59Z','2026-09-30')['status']=='unavailable'
    assert membership_view(s,LATER,'2026-09-29')['status']=='unavailable'
    result=membership_view(s,LATER,'2026-09-30')
    assert result['status']=='selected' and result['members'][0]['instrument_kind']=='index_component'
    s.close()


def test_different_membership_snapshots_are_not_merged(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        for name,isin in [('first','INE0Y9J01020'),('changed','INE738I01010')]:
            src=source(s,name)
            obs=s.observe('membership','index:nse:nifty_500','same-date',{'members':1},links=[(src,'supporting')],
                          quality=['vendor_historical_record'],period_end='2026-09-30')
            member=s.security(isin,'INDEX_COMPONENT','index_component')
            s.db.execute('INSERT INTO membership_members VALUES (?,?,?,?)',(obs,member,name,'fixture'))
    result=membership_view(s,LATER,'2026-09-30')
    assert result['status']=='conflict' and result['members']==[]
    s.close()


def test_v1_migration_preserves_fact_clocks_and_legacy_snapshot_rebuild(tmp_path):
    path=tmp_path/'e.sqlite'
    s=EvidenceStore(path,root=tmp_path,observed_at=FIRST,schema_version=1)
    with s.db:
        a,b=source(s,'a'),source(s,'b');financial(s,a,'9');financial(s,b,'12')
        e={'comparison_source':source(s,'comparison'),'metadata_source':source(s,'metadata'),'changes':[]}
        s.db.execute('INSERT INTO version_links VALUES (?,?,?,?)',(a,b,'fixture',canonical(e)))
    legacy=s.snapshot();s.close()
    s=EvidenceStore(path,root=tmp_path,observed_at=LATER)
    assert s.schema_version==2
    assert s.snapshot()['tables']['observations']==legacy['tables']['observations']
    assert eligible_versions(s,'2026-12-11T23:59:59Z')[0]==[]
    assert len(eligible_versions(s,LATER)[0])==1
    assert len(list((tmp_path/'backups').glob('*.sqlite')))==1
    old=rebuild(legacy,tmp_path/'legacy.sqlite',root=tmp_path)
    assert old.schema_version==1 and old.snapshot()['logical_sha256']==legacy['logical_sha256']
    old.close()
    new=rebuild(s.snapshot(),tmp_path/'rebuilt.sqlite',root=tmp_path)
    assert new.snapshot()['logical_sha256']==s.snapshot()['logical_sha256']
    new.close();s.close()


def test_unknown_accounting_scope_is_not_assumed_equal_between_sources(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:
        a,b=source(s,'a'),source(s,'b')
        financial(s,a,'9',accounting_regime=None)
        financial(s,b,'9',accounting_regime=None)
    groups=financial_view(s,LATER)['groups']
    assert len(groups)==2
    assert all(g['dimensions']['scope_status']=='incomplete' for g in groups)
    assert all(g['status']=='selected' for g in groups)
    s.close()


def test_financial_report_cannot_use_only_curation_as_original_evidence(tmp_path):
    s=EvidenceStore(tmp_path/'e.sqlite',root=tmp_path,observed_at=FIRST)
    with s.db:src=source(s,'source')
    with pytest.raises(ValueError,match='require verified original'):
        s.observe('financial','fixture','metric',{'value_inr_crore':'9'},links=[(src,'curation')],quality=[])
    assert s.query(LATER)==[]
    s.close()
