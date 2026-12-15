"""Five Suzlon source metadata annotations with a separate admission clock."""
import sys

from dvmg_store import ROOT,utc
from audit_dvmg_membership import verified_bytes
import audit_dvmg_suzlon_metadata as review
from dvmg_metadata_claims import import_claims,metadata_view
from dvmg_bse_scope import run_cli

SYMBOL='SUZLON-METADATA'
DIRECTORY=ROOT/'research/dvmg/reports/phase-3/suzlon-metadata'
BATCH=DIRECTORY/'batch.json'
SCOPE='SUZLON-FY2026-FY2027-five-metadata-claims'
CLAIM_COUNT_LABEL='five'
ENTITY='pilot:SUZLON'


def reconstruct():return review.reconstruct()


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Wrong Suzlon metadata batch')
    utc(batch['reviewed_at'])
    for entry in batch['inputs']:verified_bytes(ROOT,entry)
    expected=reconstruct()
    if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('Suzlon metadata reconstruction mismatch')
    if utc(batch['candidate_reviewed_at'])>utc(batch['reviewed_at']):raise ValueError('Future candidate review')


def import_batch(store,batch,path):return import_claims(store,batch,path,validate_batch)


def scope_view(store,as_of,*,mode='observed'):return metadata_view(store,as_of,entity=ENTITY,mode=mode)


if __name__=='__main__':run_cli(sys.modules[__name__])
