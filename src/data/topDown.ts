import type {OpportunityStock,OpportunitySector,Priority,TopDownPayload,OpportunityMode} from '../types/topDown';
export const priorities:Priority[]=['P1','P2','P3','P4'];
export const combinations=['Improving / Improving','Improving / Leading','Leading / Improving','Leading / Leading'];
export type NumericFilter='relativeVolume'|'distance'|'breakoutAge'|'baseWeeks'|'dist30'|'distHigh';
export interface OpportunityFilters {mode:OpportunityMode;priorities:Priority[];sectors:string[];stage:string;universe:string;search:string;capEnabled:boolean;minCap:string;maxCap:string;above200:boolean;mrsRising:boolean;mrsPositive:boolean;ranges:Partial<Record<NumericFilter,{enabled:boolean;min:string;max:string}>>;sort:string}
export const defaultFilters=(mode:OpportunityMode='sector'):OpportunityFilters=>({mode,priorities:[...priorities],sectors:[],stage:'Both',universe:'All',search:'',capEnabled:false,minCap:'500',maxCap:'',above200:false,mrsRising:false,mrsPositive:false,ranges:{},sort:'discovery'});
export function opportunityFilterErrors(filters:OpportunityFilters):string[]{
 const errors:string[]=[];
 const bounds=(label:string,min:string,max:string,positive=false)=>{
  const low=min.trim()===''?undefined:Number(min),high=max.trim()===''?undefined:Number(max);
  if((low!==undefined&&!Number.isFinite(low))||(high!==undefined&&!Number.isFinite(high)))errors.push(`${label}: enter valid finite numbers.`);
  else if(positive&&((low!==undefined&&low<0)||(high!==undefined&&high<0)))errors.push(`${label}: values cannot be negative.`);
  else if(low!==undefined&&high!==undefined&&low>high)errors.push(`${label}: minimum must not exceed maximum.`);
 };
 if(filters.capEnabled)bounds('Market cap',filters.minCap,filters.maxCap,true);
 const labels:Record<NumericFilter,string>={relativeVolume:'Relative volume',distance:'Resistance distance',breakoutAge:'Breakout age',baseWeeks:'Base duration',dist30:'30W SMA distance',distHigh:'History high distance'};
 for(const [key,range] of Object.entries(filters.ranges))if(range?.enabled)bounds(labels[key as NumericFilter],range.min,range.max);
 return errors;
}
export function filterOpportunity(stock:OpportunityStock,filters:OpportunityFilters):'pass'|'fail'|'insufficient' {
 if(filters.universe!=='All'&&stock.universe!==filters.universe)return 'fail';
 const query=filters.search.trim().toLowerCase();
 if(query&&!`${stock.symbol} ${stock.name} ${(stock.aliases??[]).join(' ')}`.toLowerCase().includes(query))return 'fail';
 if(opportunityFilterErrors(filters).length)return 'fail';
 if(stock.stage==='Insufficient data')return 'insufficient';
 if(filters.stage!=='Both'&&stock.stage!==filters.stage)return 'fail';
 if(!['Pre-Stage 2','Early Stage 2'].includes(stock.stage))return 'fail';
 let missing=false,failed=false;
 const test=(value:number|null|undefined,min:string,max:string)=>{if(value==null||!Number.isFinite(value)){missing=true;return;}if((min!==''&&value<Number(min))||(max!==''&&value>Number(max)))failed=true;};
 if(filters.capEnabled)test(stock.marketCapCr,filters.minCap,filters.maxCap);
 if(filters.above200)test(stock.dist200,'0.00000001','');
 if(filters.mrsRising)test(stock.mrsChange,'0.00000001','');
 if(filters.mrsPositive)test(stock.mrs,'0.00000001','');
 for(const [key,range] of Object.entries(filters.ranges))if(range?.enabled)test(stock[key as NumericFilter],range.min,range.max);
 return failed?'fail':missing?'insufficient':'pass';
}
export function sortOpportunities(stocks:OpportunityStock[],sort:string){
 return [...stocks].sort((a,b)=>{
  if(sort==='proximity')return Math.abs(a.distance??Infinity)-Math.abs(b.distance??Infinity)||a.symbol.localeCompare(b.symbol);
  if(sort==='breakoutAge')return (a.breakoutAge??Infinity)-(b.breakoutAge??Infinity)||a.symbol.localeCompare(b.symbol);
  if(sort!=='discovery'){const key=sort as 'mrsChange';return (b[key]??-Infinity)-(a[key]??-Infinity)||a.symbol.localeCompare(b.symbol);}
  return (a.stage==='Early Stage 2'?0:1)-(b.stage==='Early Stage 2'?0:1)||(b.mrsChange??-Infinity)-(a.mrsChange??-Infinity)||Math.abs(a.distance??Infinity)-Math.abs(b.distance??Infinity)||(b.relativeVolume??-Infinity)-(a.relativeVolume??-Infinity)||a.symbol.localeCompare(b.symbol);
 });
}
export const belongsToSector=(stock:OpportunityStock,id:string)=>stock.sectorIds?stock.sectorIds.includes(id):stock.sector===id;
export const opportunityCatalog=(data:TopDownPayload,mode:OpportunityMode)=>mode==='sub-industry'?data.subIndustries??[]:mode==='industry'?data.industries??[]:data.sectors;
export const belongsToOpportunityGroup=(stock:OpportunityStock,id:string,mode:OpportunityMode)=>mode==='sub-industry'?stock.subIndustryIds?.includes(id)===true:mode==='industry'?stock.industryIds?.includes(id)===true:belongsToSector(stock,id);
export const uniqueStocks=(stocks:OpportunityStock[])=>[...new Map(stocks.map(s=>[s.symbol,s])).values()];
export function opportunityGroups(data:TopDownPayload,filters:OpportunityFilters,includeEmpty=false){
 return opportunityCatalog(data,filters.mode).filter(s=>(s.priority&&filters.priorities.includes(s.priority))&&(!filters.sectors.length||filters.sectors.includes(s.id))).map(sector=>{
  const members=data.stocks.filter(s=>belongsToOpportunityGroup(s,sector.id,filters.mode));
  const stocks=sortOpportunities(members.filter(s=>filterOpportunity(s,filters)==='pass'),filters.sort);
  const breadthMembers=members.filter(s=>filters.universe==='All'||s.universe===filters.universe);
  const eligible=breadthMembers.filter(s=>!filters.capEnabled||(s.marketCapCr!=null&&(filters.minCap===''||s.marketCapCr>=Number(filters.minCap))&&(filters.maxCap===''||s.marketCapCr<=Number(filters.maxCap))));
  const valid=eligible.filter(s=>s.dist200!=null);
  return {sector,stocks,total:breadthMembers.length,eligible:eligible.length,capUnknown:filters.capEnabled?breadthMembers.filter(s=>s.marketCapCr==null).length:0,coverage:valid.length,breadth:valid.length?100*valid.filter(s=>s.dist200!>0).length/valid.length:null,pre:stocks.filter(s=>s.stage==='Pre-Stage 2').length,early:stocks.filter(s=>s.stage==='Early Stage 2').length,insufficient:members.filter(s=>filterOpportunity(s,filters)==='insufficient')};
 }).filter(g=>includeEmpty||g.sector.priority!=null).sort((a,b)=>(a.sector.priority??'').localeCompare(b.sector.priority??'')||a.sector.name.localeCompare(b.sector.name));
}
export function sectorSort(a:ReturnType<typeof opportunityGroups>[number],b:ReturnType<typeof opportunityGroups>[number],key:string){return key==='breadth'?(b.breadth??-1)-(a.breadth??-1):key==='stocks'?b.stocks.length-a.stocks.length:(a.sector.priority??'').localeCompare(b.sector.priority??'');}
export function sectorTitle(sector:OpportunitySector){return `${sector.priority} · ${sector.name}`;}
