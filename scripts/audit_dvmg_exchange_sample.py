"""Restricted offline exchange comparison; no taxonomy loading or DB admission."""
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from audit_dvmg_filing_sample import InlineIdentity, envelope, unique_text, validate_period
from audit_dvmg_membership import verified_bytes
from audit_dvmg_revision import parse_instance
from dvmg_store import ROOT, EvidenceStore, now

DIRECTORY=ROOT/'research/dvmg/reports/phase-3/filing-verification'
FIELDS=[('RevenueFromOperations','income','revenue_from_operations',False),
    ('ProfitLossForPeriod','income','net_income',False),
    ('ProfitOrLossAttributableToOwnersOfParent','income','net_income_owners',False),
    ('Assets','balance_sheet','total_assets',True),('Liabilities','balance_sheet','total_liabilities',True),
    ('EquityAttributableToOwnersOfParent','balance_sheet','stockholders_equity',True),
    ('CashFlowsFromUsedInOperatingActivities','cash_flow','operating_cash_flow',False)]


def inline_number(text,attrs):
    """Only literal decimals and the observed 2020 Indian dot-decimal transform."""
    if attrs.get('continuedat') or attrs.get('escape') or attrs.get('xsi:nil') not in (None,'false','0'):
        raise ValueError('Unsupported continued/escaped/nil inline numeric')
    fmt=attrs.get('format');value=text.strip()
    if fmt not in (None,'ixt3:numdotdecimalin'):raise ValueError('Unsupported numeric transform')
    if fmt is None:
        valid=re.fullmatch(r'\d+(?:\.\d+)?',value)
    else:
        valid=re.fullmatch(r'(?:\d+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d+)?',value)
    if not valid or attrs.get('sign') not in (None,'-'):
        raise ValueError('Unsupported numeric spelling/sign')
    scale=attrs.get('scale','0')
    if not re.fullmatch(r'-?\d{1,2}',scale) or abs(int(scale))>12:
        raise ValueError('Unsupported numeric scale')
    return Decimal(value.replace(',',''))*(Decimal(10)**int(scale))*(-1 if attrs.get('sign')=='-' else 1)


class InlineNumbers(HTMLParser):
    def __init__(self):super().__init__();self.active=None;self.parts=[];self.facts=[]
    def handle_starttag(self,tag,attrs):
        if self.active is not None:raise ValueError('Nested inline numeric markup unsupported')
        if tag=='ix:nonfraction':self.active=dict(attrs);self.parts=[]
    def handle_data(self,text):
        if self.active is not None:self.parts.append(text)
    def handle_endtag(self,tag):
        if tag=='ix:nonfraction' and self.active is not None:
            self.facts.append((self.active,''.join(self.parts)));self.active=None


def inline_facts(raw, *, concept_namespace='http://www.sebi.gov.in/xbrl/2026-01-31/in-capmkt'):
    text=raw.decode('utf-8')
    if len(raw)>4_000_000 or '\x00' in text or '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
        raise ValueError('Only bounded entity-free inline HTML is supported')
    head=re.match(r'\s*(<html\b[^>]*>)',text)
    if not head:raise ValueError('Missing namespace header')
    declarations=re.findall(r'xmlns:([\w-]+)=[\'"]([^\'"]+)',text)
    namespaces={}
    for prefix,uri in declarations:
        if prefix in namespaces and namespaces[prefix]!=uri:raise ValueError('Namespace rebinding unsupported')
        namespaces[prefix]=uri
    if namespaces.get('ixt3')!='http://www.xbrl.org/inlineXBRL/transformation/2020-02-12':
        raise ValueError('Unverified transform namespace')
    supported = {'http://www.sebi.gov.in/xbrl/2025-01-31/in-capmkt',
                 'http://www.sebi.gov.in/xbrl/2026-01-31/in-capmkt'}
    if concept_namespace not in supported or namespaces.get('in-capmkt')!=concept_namespace:
        raise ValueError('Unsupported financial concept namespace')
    contexts,units={},{}
    for kind,target in [('context',contexts),('unit',units)]:
        for snippet in re.findall(r'<xbrli:'+kind+r'\b[^>]*>.*?</xbrli:'+kind+'>',text,re.S):
            node=list(ET.fromstring(head[1]+snippet+'</html>'))[0]
            key=node.attrib['id']
            if key in target:raise ValueError('Duplicate context/unit ID')
            target[key]=node
    for unit in units.values():
        if len(unit)==1 and unit[0].tag.endswith('}measure'):
            prefix,sep,local=unit[0].text.partition(':')
            if not sep or prefix not in namespaces:raise ValueError('Unresolved unit QName')
            unit[0].text='{'+namespaces[prefix]+'}'+local
    parser=InlineNumbers();parser.feed(text)
    if parser.active is not None:raise ValueError('Unclosed inline numeric fact')
    facts=[];seen=set()
    for attrs,text in parser.facts:
        concept=attrs['name'].split(':')[-1];context=attrs['contextref'];unit=attrs.get('unitref')
        if context not in contexts or unit not in units:raise ValueError('Unresolved context/unit')
        # Restrict computation to the seven audited concepts; unrelated transforms
        # remain outside this bounded comparator, without implying general support.
        if concept not in {f[0] for f in FIELDS}:continue
        if not attrs['name'].startswith('in-capmkt:'):raise ValueError('Unexpected concept prefix')
        signature=(attrs['name'],context,unit)
        if signature in seen:raise ValueError('Duplicate audited inline fact')
        seen.add(signature)
        facts.append({'concept':concept,'context':contexts[context],'context_id':context,
            'unit':units[unit],'value':inline_number(text,attrs)})
    return facts


def xml_facts(raw):
    # Existing parser verifies namespaces, references and duplicate aspects first.
    parsed=parse_instance(raw);root=ET.fromstring(raw)
    contexts={x.attrib['id']:x for x in root if x.tag.endswith('}context')}
    units={x.attrib['id']:x for x in root if x.tag.endswith('}unit')}
    for f in parsed:
        if f['unit_id'] and f['aspects']['unit'] and len(units[f['unit_id']])==1:
            units[f['unit_id']][0].text=f['aspects']['unit'][3][0][2]
    facts=[{'concept':f['aspects']['concept'].split('}')[-1],'context':contexts[f['context_id']],
        'context_id':f['context_id'],'unit':units[f['unit_id']],'value':Decimal(f['value'])}
        for f in parsed if f['state']=='numeric']
    identity=[(f['aspects']['concept'].split('}')[-1],f['value']) for f in parsed if f['state']=='text']
    return facts,identity


def comparisons(facts,period,entity, *, period_start='2025-04-01', period_end='2026-03-31'):
    results=[]
    for concept,block,key,instant in FIELDS:
        selected=[]
        for f in facts:
            if f['concept']!=concept:continue
            ctx=f['context'];identifier=ctx.find('.//{http://www.xbrl.org/2003/instance}identifier')
            dates=ctx.find('{http://www.xbrl.org/2003/instance}period')
            # Reject dimensions and extra entity children; no segment aggregation.
            ent=ctx.find('{http://www.xbrl.org/2003/instance}entity')
            if identifier is None or identifier.text!=entity or ent is None or len(ent)!=1 or len(ctx)!=2:continue
            span={c.tag.split('}')[-1]:c.text for c in dates}
            expected={'instant':period_end} if instant else {'startDate':period_start,'endDate':period_end}
            if span!=expected:continue
            unit=f['unit']
            if len(unit)!=1 or unit[0].tag!='{http://www.xbrl.org/2003/instance}measure' or unit[0].text!='{http://www.xbrl.org/2003/iso4217}INR':
                raise ValueError('Unexpected monetary unit')
            selected.append(f)
        if len(selected)>1:raise ValueError('Ambiguous annual fact: '+concept)
        vendor=period.get(block,{}).get(key)
        if not selected or vendor is None:
            results.append({'concept':concept,'provider_field':block+'.'+key,'status':'unavailable',
                'primary_present':bool(selected),'provider_present':vendor is not None})
            continue
        primary=selected[0]['value'];value=Decimal(str(vendor))
        results.append({'concept':concept,'provider_field':block+'.'+key,'status':'exact_match' if primary==value else 'difference',
            'context_id':selected[0]['context_id'],'primary_value_inr':str(primary),'provider_value_inr':str(value),
            'difference_inr':str(value-primary)})
    return results


def main():
    capture=json.loads((DIRECTORY/'capture-manifest.json').read_text())
    for entry in capture['artifacts']:verified_bytes(ROOT,entry)
    manifest=json.loads((DIRECTORY/'primary-retrieval.json').read_text());rows=[]
    for entry in manifest['attempts']:
        if not entry.get('local_path'):
            rows.append({'symbol':entry['symbol'],'status':'primary_unavailable'});continue
        raw=verified_bytes(ROOT,entry)
        response_raw=(ROOT/entry['provider_response']).read_bytes()
        response,error=envelope(json.loads(response_raw))
        if error:raise ValueError(error)
        period=validate_period(response,entry['isin'],entry['basis'])
        if period['source_document_url']!=entry['url']:raise ValueError('Original source mismatch')
        if entry['local_path'].endswith('.html'):
            parser=InlineIdentity();parser.feed(raw.decode());identity=parser.facts;facts=inline_facts(raw)
        else:facts,identity=xml_facts(raw)
        expected={'ISIN':entry['isin'],'Symbol':entry['symbol'],'NatureOfReportStandaloneConsolidated':entry['basis'].title()}
        observed={k:unique_text(identity,k) for k in expected}
        if observed!=expected:raise ValueError('Primary identity/basis mismatch')
        entity=unique_text(identity,'ScripCode')
        rows.append({'symbol':entry['symbol'],'isin':entry['isin'],'basis':entry['basis'],'identity_matches':True,
            'provider_response_sha256':hashlib.sha256(response_raw).hexdigest(),'source':entry,
            'company_type':response['data'].get('company_type'),
            'comparisons':comparisons(facts,period,entity),
            'historical_publication_certified':False})
        if entry['symbol']=='UNITDSPR':
            rows[-1]['source_notes']={'segment_revenue_basis':unique_text(identity,'DisclosureOfNotesOnSegmentsExplanatoryTextBlock')}
            rows[-1]['quality_flags']=['reported_revenue_includes_excise_duty','segment_revenue_net_basis_differs',
                'gross_net_revenue_comparability_unverified']
    states=Counter(c['status'] for r in rows for c in r.get('comparisons',[]))
    store=EvidenceStore.readonly(ROOT/'data/dvmg/evidence.sqlite');digest=store.snapshot()['logical_sha256'];store.close()
    baseline=json.loads((ROOT/'research/dvmg/reports/phase-3/filing-sample/validation.json').read_text())['database_logical_sha256']
    if digest!=baseline:raise ValueError('Database changed since the prior sample')
    result={'validated_at':now(),'scope':'Eight remaining FY2026 sources; restricted seven-field comparator',
        'capture_manifest':capture,
        'summary':{'primary_sources':len(rows),'identity_matches':sum(r.get('identity_matches',False) for r in rows),
            'comparison_status_counts':dict(states),'certified_original_vintage_facts':0},'rows':rows,
        'database_logical_sha256':digest,'admitted_financial_observations':0,
        'database_unchanged_from_previous_sample':True,
        'limitations':['Restricted observed inline transform only; no general XBRL processor or taxonomy validation.',
            'Printed financial year and current source bytes do not certify first publication or identity validity intervals.',
            'NBFC accounting applicability is separate; this comparison does not calculate financial ratios.']}
    (DIRECTORY/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['summary'],indent=2))


if __name__=='__main__':main()
