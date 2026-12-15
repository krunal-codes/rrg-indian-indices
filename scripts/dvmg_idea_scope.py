"""IDEA exact inline-XBRL scope review using separately timed scope claims."""
from decimal import Decimal
import json
import sys

from audit_dvmg_exchange_sample import inline_facts
from audit_dvmg_filing_sample import InlineIdentity,unique_text
from audit_dvmg_membership import verified_bytes
from dvmg_store import ROOT,utc
import dvmg_bse_scope as shared

SYMBOL='IDEA'
DIRECTORY=ROOT/'research/dvmg/reports/phase-3/idea-scope'
BATCH=DIRECTORY/'batch.json'
SCOPE='IDEA-FY2026-three-exact-source-instant-claims'


def source_facts(raw,*,symbol='IDEA',isin='INE669E01016',scrip_code='532822',basis='Consolidated'):
    facts=inline_facts(raw);parser=InlineIdentity();parser.feed(raw.decode('utf-8'))
    for key,value in [('ISIN',isin),('Symbol',symbol),('ScripCode',scrip_code),
                      ('NatureOfReportStandaloneConsolidated',basis)]:
        if unique_text(parser.facts,key)!=value:raise ValueError('Wrong '+symbol+' source identity/basis')
    ns='{http://www.xbrl.org/2003/instance}';selected={}
    for concept in sorted(shared.CONCEPTS):
        matches=[]
        for f in facts:
            if f['concept']!=concept:continue
            ctx=f['context'];entity=ctx.find(ns+'entity');period=ctx.find(ns+'period')
            if entity is None or len(ctx)!=2 or len(entity)!=1:continue
            ident=entity.find(ns+'identifier')
            if ident is None or ident.text!=scrip_code or ident.get('scheme')!='http://www.bseindia.com/in-capmkt/ScripCode':continue
            if period is None or len(period)!=1 or period[0].tag!=ns+'instant' or period[0].text!='2026-03-31':continue
            unit=f['unit']
            if len(unit)!=1 or unit[0].tag!=ns+'measure' or unit[0].text!='{http://www.xbrl.org/2003/iso4217}INR':
                raise ValueError('Wrong '+symbol+' monetary unit')
            matches.append(f)
        if len(matches)!=1:raise ValueError('Missing/ambiguous exact '+symbol+' instant context')
        f=matches[0];selected[concept]={'source_context_id':f['context_id'],'source_entity_identifier':scrip_code,
            'reviewed_source_period_kind':'instant','reviewed_source_period_start':None,'period_end':'2026-03-31',
            'value_inr_crore':format(f['value']/Decimal(10000000),'f')}
    return selected


def reconstruct():return shared.reconstruct(symbol=SYMBOL,directory=DIRECTORY,source_parser=source_facts)


def validate_batch(batch):
    if batch.get('schema_version')!=1 or batch.get('scope')!=SCOPE:raise ValueError('Unsupported IDEA scope batch')
    utc(batch['reviewed_at'])
    for e in batch['inputs']:verified_bytes(ROOT,e)
    expected=reconstruct()
    if any(batch.get(k)!=v for k,v in expected.items()):raise ValueError('IDEA scope reconstruction mismatch')


def import_batch(store,batch,path):
    return shared.import_batch(store,batch,path,validator=validate_batch,entity='pilot:IDEA',source_prefix='idea-scope-primary:')


def scope_view(store,as_of,*,mode='observed'):
    return shared.scope_view(store,as_of,mode=mode,entity='pilot:IDEA',expected_scope=SCOPE)


def main():shared.run_cli(sys.modules[__name__])


if __name__=='__main__':main()
