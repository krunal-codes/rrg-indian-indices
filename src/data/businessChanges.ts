export interface ScreenerBusinessHighlight {
  id:string;label:string;comparison:string;positive:boolean;detail:string;evidence:string;
}
export interface ScreenerBusinessSnapshot {
  financialType?:string;
  period:string;sourceUrl:string;retrievedOn:string;collectionMode:string;
  highlights:ScreenerBusinessHighlight[];
}
/** Display source-reported positives only. Never reconstruct a missing Screener ratio. */
export function screenerBusinessChanges(snapshot:ScreenerBusinessSnapshot){
  let url:URL;
  try{url=new URL(snapshot.sourceUrl);}catch{return [];}
  if(url.protocol!=='https:'||!['screener.in','www.screener.in'].includes(url.hostname))return [];
  if(!url.pathname.endsWith('/consolidated/')||snapshot.financialType==='standalone')return [];
  return snapshot.highlights.filter(row=>row.positive&&row.comparison.trim()&&row.evidence.trim()).slice(0,4);
}
