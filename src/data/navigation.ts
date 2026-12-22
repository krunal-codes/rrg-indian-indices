import type {TerminalModule} from '../types/terminal';
export const modules:ReadonlyArray<{id:TerminalModule;label:string}>=[
 {id:'market-overview',label:'Market Overview'},{id:'macro-flows',label:'Macro & Flows'},
 {id:'india',label:'India RRG'},{id:'world',label:'World RRG'},
 {id:'top-down',label:'Top-Down Opportunities'},{id:'ers',label:'Emerging Stock Leaders'},{id:'vlrt',label:'VLRT Strategy'},{id:'bandhan',label:'Bandhan GARP'},{id:'stage2',label:'Stage 2'},{id:'ath-breakout',label:'ATH Breakout'},
 {id:'dvmg',label:'DVMG Research'},{id:'saved-stocks',label:'Saved Stocks'},
 {id:'data-health',label:'Data Health'},
];
export function moduleFromSearch(search:string):TerminalModule{
 const value=new URLSearchParams(search).get('module');
 return modules.find(m=>m.id===value)?.id??'india';
}
export function moduleUrl(current:string,module:TerminalModule){const url=new URL(current);url.searchParams.set('module',module);return url.pathname+url.search+url.hash;}
