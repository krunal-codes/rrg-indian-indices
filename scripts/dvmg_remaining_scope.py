"""Explicit issuer profiles for remaining FY2026 scope-only reviews.

Each issuer retains a separate immutable batch, backup, admission clock and view.
No profile grants a financial model or historical identity mapping.
"""
import sys

from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
from dvmg_idea_scope import source_facts as inline_source_facts
import dvmg_bse_scope as shared

PROFILES={
    'LODHA':dict(isin='INE670K01029',scrip='543287',basis='consolidated',model='non_financial',format='inline'),
    'POWERINDIA':dict(isin='INE07Y701011',scrip='543187',basis='standalone',model='non_financial',format='inline'),
    'RECLTD':dict(isin='INE020B01018',scrip='532955',basis='consolidated',model='nbfc',format='xml'),
    'SHREECEM':dict(isin='INE070A01015',scrip='500387',basis='consolidated',model='non_financial',format='inline'),
    'UNITDSPR':dict(isin='INE854D01024',scrip='532432',basis='consolidated',model='non_financial',format='inline'),
}


class IssuerScope:
    ROOT=ROOT

    def __init__(self,symbol):
        self.SYMBOL=symbol;self.profile=PROFILES[symbol]
        self.DIRECTORY=ROOT/'research/dvmg/reports/phase-3'/(symbol.lower()+'-scope')
        self.BATCH=self.DIRECTORY/'batch.json'
        self.SCOPE=symbol+'-FY2026-three-exact-source-instant-claims'

    def source_facts(self,raw):
        p=self.profile
        identity=dict(symbol=self.SYMBOL,isin=p['isin'],basis=p['basis'].capitalize(),scrip_code=p['scrip'])
        if p['format']=='inline':return inline_source_facts(raw,**identity)
        return shared.source_facts(raw,**identity,entity_identifier=p['scrip'],
            entity_scheme='http://www.sebi.gov.in/in-capmkt/ScripCode')

    def reconstruct(self):
        return shared.reconstruct(symbol=self.SYMBOL,directory=self.DIRECTORY,source_parser=self.source_facts,
            basis=self.profile['basis'],accounting_model=self.profile['model'])

    def validate_batch(self,batch):
        if batch.get('schema_version')!=1 or batch.get('scope')!=self.SCOPE:raise ValueError('Unsupported issuer scope batch')
        utc(batch['reviewed_at'])
        for entry in batch['inputs']:verified_bytes(self.ROOT,entry)
        expected=self.reconstruct()
        if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('Issuer scope reconstruction mismatch')

    def import_batch(self,store,batch,path):
        return shared.import_batch(store,batch,path,validator=self.validate_batch,entity='pilot:'+self.SYMBOL,
            source_prefix=self.SYMBOL.lower()+'-scope-primary:')

    def scope_view(self,store,as_of,*,mode='observed'):
        view=shared.scope_view(store,as_of,mode=mode,entity='pilot:'+self.SYMBOL,expected_scope=self.SCOPE)
        view.update(statement_basis=self.profile['basis'],accounting_model=self.profile['model'])
        return view


ISSUERS={symbol:IssuerScope(symbol) for symbol in PROFILES}


def main():
    if len(sys.argv)<2 or sys.argv[1] not in ISSUERS:raise SystemExit('First argument must be: '+', '.join(ISSUERS))
    module=ISSUERS[sys.argv.pop(1)];shared.run_cli(module)


if __name__=='__main__':main()
