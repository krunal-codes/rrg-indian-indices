"""Compare official downloads with saved taxonomy, identities and observable RRG groups."""
from pathlib import Path
from collections import Counter
import csv,hashlib,json,re,subprocess
from nse_industry_rrg import signature,load_inputs,build_nse_rrg,columns
from industry_classification import classification_key

ROOT=Path(__file__).resolve().parents[1]
CHECK=ROOT/'research/india-rrg/nse-official-check-2026-12-14'
files,asof=signature();source,meta,prices,indices,total=load_inputs(files,asof)
assert len(source['universe'])==len({r['ISIN Code'] for r in source['universe']})==total
assert hashlib.sha256((CHECK/'structure.pdf').read_bytes()).hexdigest()==source['taxonomy']['sha256']
# Fresh PDF bytes identical to the imported official document; verify every classification code.
subprocess.run(['pdftotext','-layout',str(CHECK/'structure.pdf'),str(CHECK/'structure.txt')],check=True)
text=(CHECK/'structure.txt').read_text()
code_fields={'sector':'sectorCode','industry':'industryCode','basic':'basicIndustryCode'}
name_fields={'sector':'sector','industry':'industry','basic':'basicIndustry'}
for level,width in [('sector',6),('industry',8),('basic',11)]:
 codes=set(re.findall(r'\bIN\d{'+str(width-2)+r'}\b',text))
 assert codes=={r[code_fields[level]] for r in source['catalog']},level
renames=json.loads((ROOT/'data/india-rrg/sources/2026-12-14/identity-renames.json').read_text())
rename_by_old={r['oldSymbol']:r for r in renames if r['effectiveOn']<=asof}
masters={}
for name,segment in [('EQUITY_L.csv','Main board'),('SME_EQUITY_L.csv','SME'),('INVITS_L.csv','InvIT'),('REITS_L.csv','REIT')]:
 rows=[{k.strip().replace('_',' '):v.strip() for k,v in r.items() if k} for r in csv.DictReader((CHECK/name).open(encoding='utf-8-sig'))]
 rows=[r for r in rows if re.fullmatch(r'IN[A-Z0-9]{10}',r.get('ISIN NUMBER',''))]
 current={r['ISIN NUMBER']:rename_by_old[r['SYMBOL']]['newSymbol'] if r['SYMBOL'] in rename_by_old and rename_by_old[r['SYMBOL']]['isin']==r['ISIN NUMBER'] else r['SYMBOL'] for r in rows}
 saved={r['ISIN Code']:r['Symbol'] for r in source['universe'] if r['segment']==segment}
 masters[segment]={'officialDownloadSecurities':len(current),'savedSecurities':len(saved),'officialMissingFromApp':[current[i] for i in current.keys()-saved.keys()],'savedNotInStaticDownload':[saved[i] for i in saved.keys()-current.keys()],'symbolMismatches':[{'isin':i,'official':current[i],'saved':saved[i]} for i in current.keys()&saved.keys() if current[i]!=saved[i]]}
 assert not masters[segment]['symbolMismatches']
 assert not masters[segment]['officialMissingFromApp']
 if segment in ('Main board','SME'):
  assert not masters[segment]['officialMissingFromApp'] and not masters[segment]['savedNotInStaticDownload']
coverage={};groups=[]
for level in ('sector','industry','basic'):
 name_col,code_col,prefix=columns(level);code_key=code_fields[level];name_key=name_fields[level]
 official={row[code_key]:row[name_key] for row in source['catalog']};payload=build_nse_rrg(level)
 signals={i['classificationCode']:i for i in payload['instruments']}
 for code,name in official.items():
  members=meta[meta[code_col]==code];signal=signals.get(code)
  covered=sum(any(c in prices and prices[c].notna().any() for c in (symbol+'.NS',symbol)) for symbol in members['Symbol'])
  monthly=bool(signal and signal['series']['monthly']);weekly=bool(signal and signal['series']['weekly'])
  reason='Ready' if monthly else 'No verified members' if members.empty else 'Single member; diversified basket unavailable' if len(members)<2 else 'Insufficient observed basket history / return coverage' if not weekly else 'Insufficient full monthly 10/30/9 history'
  groups.append({'level':level,'code':code,'name':name,'members':len(members),'pricedMembers':covered,'weeklyReady':weekly,'monthlyReady':monthly,'reason':reason,'symbols':sorted(members['Symbol'].tolist())})
 subset=[g for g in groups if g['level']==level]
 assert sum(g['members'] for g in subset)==len(meta)
 coverage[level]={'officialCatalog':len(official),'represented':sum(g['members']>0 for g in subset),'weeklyReady':sum(g['weeklyReady'] for g in subset),'monthlyReady':sum(g['monthlyReady'] for g in subset),'singleMember':sum(g['members']==1 for g in subset),'withoutVerifiedMembers':[g['name'] for g in subset if not g['members']]}
# All represented stocks have exactly one official assignment at each level.
assert meta['Symbol'].is_unique and len(meta)+len(source['pending'])==total
report={'asOf':asof,'officialPage':'https://www.niftyindices.com/resources/industry-classification','freshPdfExactlyMatchesImportedPdf':True,'officialCodeSetsMatch':True,'universe':total,'verifiedMapped':len(meta),'mappingSources':source.get('mappingSources',{}),'exchangeVerifiedAssignments':sum(source.get('mappingSources',{}).get(k,0) for k in ('NSE','BSE')),'providerReportedAssignments':source.get('mappingSources',{}).get('Screener',0),'unclassified':source['pending'],'masters':masters,'coverage':coverage,'groups':groups,'limitations':['Official structure is a classification taxonomy, not a published constituent index at every level.',f"{len(source['pending'])} securities remain unmapped; {source.get('mappingSources',{}).get('Screener',0)} assignments are explicitly provider reported rather than exchange verified.",'Trust static downloads and the market export cover different sets; all static-list ISINs are included and INDINFR is represented under its official current symbol INTERISE. Extra app trusts retain market-export/quote evidence.','Chart readiness requires observed member returns and full period warmup; chart selection initially prefers Leading/Improving and caps plotted groups at20.']}
(CHECK/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
with (CHECK/'group-coverage.csv').open('w') as f:
 fields=['level','code','name','members','pricedMembers','weeklyReady','monthlyReady','reason']
 writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows({k:g[k] for k in fields} for g in groups)
print(json.dumps({k:report[k] for k in ['universe','verifiedMapped','masters','coverage']}))
