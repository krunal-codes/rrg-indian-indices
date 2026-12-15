"""INDHOTEL exact inline-XBRL source scopes, separate from financial records."""
import sys

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from dvmg_idea_scope import source_facts as inline_source_facts
import dvmg_bse_scope as shared

SYMBOL='INDHOTEL'
DIRECTORY=ROOT/'research/dvmg/reports/phase-3/indhotel-scope'
BATCH=DIRECTORY/'batch.json'
SCOPE='INDHOTEL-FY2026-three-exact-source-instant-claims'


def source_facts(raw):
    return inline_source_facts(raw,symbol=SYMBOL,isin='INE053A01029',scrip_code='500850')


def reconstruct():return shared.reconstruct(symbol=SYMBOL,directory=DIRECTORY,source_parser=source_facts)


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Unsupported INDHOTEL scope batch')
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=reconstruct()
    if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('INDHOTEL scope reconstruction mismatch')


def import_batch(store,batch,path):
    return shared.import_batch(store,batch,path,validator=validate_batch,entity='pilot:INDHOTEL',source_prefix='indhotel-scope-primary:')


def scope_view(store,as_of,*,mode='observed'):
    return shared.scope_view(store,as_of,mode=mode,entity='pilot:INDHOTEL',expected_scope=SCOPE)


def main():shared.run_cli(sys.modules[__name__])


if __name__=='__main__':main()
