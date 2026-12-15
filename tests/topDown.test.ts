import test from 'node:test';
import assert from 'node:assert/strict';
import {defaultFilters,filterOpportunity,opportunityGroups,sortOpportunities} from '../src/data/topDown.ts';
import type {OpportunityStock,TopDownPayload} from '../src/types/topDown';
const stock=(symbol:string,extra:Partial<OpportunityStock>={}):OpportunityStock=>({symbol,name:symbol,sector:'Capital Goods',universe:'Nifty 500',stage:'Pre-Stage 2',reason:'fixture',marketCapCr:1000,marketCapAsOf:'2026-12-11',marketCapSource:'test fixture',chart:[],dist200:10,...extra});
test('missing market cap remains pending; disabling cap admits candidate; known failure takes precedence',()=>{
 const filters=defaultFilters();filters.capEnabled=true;assert.equal(filterOpportunity(stock('A',{marketCapCr:null}),filters),'insufficient');
 filters.capEnabled=false;assert.equal(filterOpportunity(stock('A',{marketCapCr:null}),filters),'pass');
 filters.mrsPositive=true;assert.equal(filterOpportunity(stock('A',{mrs:null}),filters),'insufficient');
 filters.capEnabled=true;assert.equal(filterOpportunity(stock('A',{marketCapCr:100,mrs:null}),filters),'fail');
});
test('technical indicators are optional and established trends always excluded',()=>{
 const filters=defaultFilters();assert.equal(filterOpportunity(stock('A'),filters),'pass');
 assert.equal(filterOpportunity(stock('A',{stage:'Established Stage 2'}),filters),'fail');
 filters.ranges.relativeVolume={enabled:true,min:'1.5',max:''};assert.equal(filterOpportunity(stock('A',{relativeVolume:1.4}),filters),'fail');
});
test('sector counts reconcile after stage and priority filtering, breadth denominator excludes missing DMA',()=>{
 const data={sectors:[{id:'Capital Goods',name:'Capital Goods',priority:'P1',monthly:{},weekly:{}},{id:'IT',name:'IT',priority:'P4',monthly:{},weekly:{}}],stocks:[stock('A'),stock('B',{stage:'Early Stage 2',dist200:-2}),stock('C',{dist200:null}),stock('D',{marketCapCr:null}),stock('E',{sector:'IT'})]} as unknown as TopDownPayload;
 const filters=defaultFilters();filters.capEnabled=true;let groups=opportunityGroups(data,filters);
 assert.equal(groups[0].stocks.length,groups[0].pre+groups[0].early);assert.equal(groups[0].stocks.length,3);assert.equal(groups[0].coverage,2);assert.equal(groups[0].eligible,3);assert.equal(groups[0].capUnknown,1);assert.equal(groups[0].breadth,50);
 filters.stage='Early Stage 2';filters.priorities=['P1'];groups=opportunityGroups(data,filters);assert.equal(groups.length,1);assert.equal(groups[0].stocks.length,1);assert.equal(groups[0].early,1);assert.equal(groups[0].pre,0);
});
test('discovery sorting uses lexicographic rules without a composite score',()=>{
 const rows=sortOpportunities([stock('A',{mrsChange:5}),stock('B',{stage:'Early Stage 2',mrsChange:1}),stock('C',{mrsChange:10})],'discovery');assert.deepEqual(rows.map(s=>s.symbol),['B','C','A']);
});

test('an unknown stage remains pending under a requested stage instead of becoming a known rejection',()=>{
 const filters=defaultFilters();filters.stage='Early Stage 2';assert.equal(filterOpportunity(stock('UNKNOWN',{stage:'Insufficient data'}),filters),'insufficient');assert.equal(filterOpportunity(stock('PRE'),filters),'fail');
});

test('overlapping verified index memberships keep sector rows and deduplicate consolidated totals',async()=>{
 const {uniqueStocks}=await import('../src/data/topDown.ts');
 const candidate=stock('BANK',{sectorIds:['NIFTY_BANK','NIFTY_PSU_BANK']});
 const data={sectors:[{id:'NIFTY_BANK',name:'Bank',priority:'P4',monthly:{},weekly:{}},{id:'NIFTY_PSU_BANK',name:'PSU Bank',priority:'P4',monthly:{},weekly:{}}],stocks:[candidate,stock('FINANCE',{sectorIds:['NIFTY_FINANCIAL_SERVICES']})]} as unknown as TopDownPayload;
 const groups=opportunityGroups(data,defaultFilters());assert.equal(groups[0].stocks.length,1);assert.equal(groups[1].stocks.length,1);assert.equal(uniqueStocks(groups.flatMap(g=>g.stocks)).length,1);
});

test('sub-industry mode uses independent priorities and membership, never the parent sector gate',()=>{
 const data={sectors:[{id:'PARENT',name:'Parent',priority:null,monthly:{},weekly:{}}],subIndustries:[{id:'SUB_PARTS',name:'Parts',priority:'P1',monthly:{},weekly:{}}],stocks:[stock('A',{sectorIds:[],subIndustryIds:['SUB_PARTS']}),stock('B',{sectorIds:['PARENT'],subIndustryIds:[]})]} as unknown as TopDownPayload;
 const filters=defaultFilters();assert.equal(opportunityGroups(data,filters).length,0);filters.mode='sub-industry';const groups=opportunityGroups(data,filters);assert.equal(groups.length,1);assert.deepEqual(groups[0].stocks.map(s=>s.symbol),['A']);assert.equal(groups[0].pre,1);assert.equal(groups[0].stocks.length,groups[0].pre+groups[0].early);
});

test('all NSE levels use the same P1-P4 gate with independent membership and counts',()=>{
 for(const mode of ['sector','industry','sub-industry'] as const){
 const group=(id:string,priority:string|null)=>({id,name:id,priority,monthly:{},weekly:{}});
 const data={sectors:[group('SEC','P4')],industries:[group('IND','P2')],subIndustries:[group('BASIC','P1'),group('NO_PRIORITY',null)],stocks:[stock('PRE',{sectorIds:['SEC'],industryIds:['IND'],subIndustryIds:['BASIC']}),stock('EARLY',{sectorIds:['SEC'],industryIds:['IND'],subIndustryIds:['BASIC'],stage:'Early Stage 2'}),stock('UNGATED',{subIndustryIds:['NO_PRIORITY']})]} as unknown as TopDownPayload;
 const filters=defaultFilters(mode);assert.deepEqual(filters.priorities,['P1','P2','P3','P4']);
 const groups=opportunityGroups(data,filters);assert.equal(groups.length,1);assert.equal(groups[0].pre,1);assert.equal(groups[0].early,1);assert.equal(groups[0].stocks.length,2);
 filters.priorities=[];assert.equal(opportunityGroups(data,filters).length,0);
 filters.priorities=['P3'];assert.equal(opportunityGroups(data,filters).length,0);
 }
});
test('industry pending inputs remain available for reporting in confirmed priority groups',()=>{
 const data={sectors:[],industries:[{id:'IND',name:'Industry',priority:'P1',monthly:{},weekly:{}}],stocks:[stock('PENDING',{industryIds:['IND'],marketCapCr:null})]} as unknown as TopDownPayload;
 const filters=defaultFilters('industry');filters.capEnabled=true;
 const groups=opportunityGroups(data,filters,true);assert.equal(groups[0].insufficient[0].symbol,'PENDING');assert.equal(groups[0].stocks.length,0);
});

test('include-first defaults admit missing caps and retain the optional 500 crore minimum without a maximum',()=>{for(const mode of ['sector','industry','sub-industry'] as const){const filters=defaultFilters(mode);assert.equal(filters.capEnabled,false);assert.equal(filters.minCap,'500');assert.equal(filters.maxCap,'');assert.equal(filterOpportunity(stock('NO_CAP',{marketCapCr:null}),filters),'pass');}});

test('invalid enabled ranges produce a clear error instead of silently accepting comparisons',async()=>{
 const {opportunityFilterErrors}=await import('../src/data/topDown.ts');
 const filters=defaultFilters();filters.capEnabled=true;filters.minCap='1000';filters.maxCap='500';
 assert.match(opportunityFilterErrors(filters)[0],/minimum must not exceed maximum/);
 assert.equal(filterOpportunity(stock('A'),filters),'fail');
 filters.capEnabled=false;assert.deepEqual(opportunityFilterErrors(filters),[]);
 filters.ranges.distance={enabled:true,min:'-5',max:'-10'};
 assert.match(opportunityFilterErrors(filters)[0],/Resistance distance/);
});
test('missing/non-finite required metrics never pass and company searches trim accidental spaces',()=>{
 const filters=defaultFilters();filters.search='  a  ';assert.equal(filterOpportunity(stock('A'),filters),'pass');
 filters.capEnabled=true;assert.equal(filterOpportunity(stock('A',{marketCapCr:NaN}),filters),'insufficient');
 filters.minCap='Infinity';assert.equal(filterOpportunity(stock('A'),filters),'fail');
});
