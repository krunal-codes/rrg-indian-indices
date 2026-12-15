import type {RrgInstrument,Timeframe} from '../types/rrg';

export function selectNseChartGroups(instruments:Pick<RrgInstrument,'id'|'series'>[],timeframe:Timeframe){
 const ready=instruments.flatMap(instrument=>{
  const point=instrument.series[timeframe].filter(p=>!p.isPartial).at(-1);
  return point&&Number.isFinite(point.rsRatio)&&Number.isFinite(point.rsMomentum)?[{id:instrument.id,point}]:[];
 });
 const emerging=ready.filter(row=>row.point.rsMomentum>=100);
 return {ready:ready.map(row=>row.id),leadingImproving:emerging.map(row=>row.id),plotted:(emerging.length?emerging:ready).slice(0,20).map(row=>row.id)};
}

export function nseGroupDrillId(id:string):string|null {
 if(id.startsWith('SEC_NSE_'))return `nse-sector:${id.slice(8)}`;
 if(id.startsWith('SUB_NSE_'))return `nse-basic:${id.slice(8)}`;
 if(id.startsWith('IND_NSE_'))return `nse-industry:${id.slice(8)}`;
 return null;
}
