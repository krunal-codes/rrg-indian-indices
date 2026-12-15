import {useState} from 'react';

export interface NseMember {symbol:string;name:string;aliases?:string[];sector?:string|null;industry?:string|null;basicIndustry?:string|null;priceAsOf:string|null;priceStatus?:string;classificationReason?:string|null;classificationProvider?:string;classificationSourceUrl?:string}

export function NseMembers({name,members}:{name:string;members:NseMember[]}){
 const [search,setSearch]=useState('');
 const rows=members.filter(row=>`${row.symbol} ${row.name} ${(row.aliases??[]).join(' ')}`.toLowerCase().includes(search.toLowerCase()));
 const missing=members.filter(row=>!row.priceAsOf).length;
 return <details className="nse-members"><summary>{name} · {members.length} members{missing?` · ${missing} await price history`:''}</summary>
  <input aria-label="Search NSE members" placeholder="Search members" value={search} onChange={event=>setSearch(event.target.value)}/>
  <div className="nse-members-scroll"><table aria-label="NSE constituent membership"><thead><tr><th>Stock</th><th>Sector</th><th>Industry</th><th>Basic industry</th><th>Price through</th></tr></thead><tbody>{rows.map(row=><tr key={row.symbol}><th>{row.symbol}<small>{row.name}</small>{row.classificationProvider&&row.classificationProvider!=='NSE'&&<small><a href={row.classificationSourceUrl} target="_blank" rel="noreferrer">{row.classificationProvider} classification ↗</a></small>}{row.aliases?.length?<small>Formerly {row.aliases.join(', ')}</small>:null}{row.classificationReason&&<small>{row.classificationReason}</small>}</th><td>{row.sector||'Unverified'}</td><td>{row.industry||'Unverified'}</td><td>{row.basicIndustry||'Unverified'}</td><td>{row.priceAsOf||'Unavailable'}{row.priceStatus==='stale'&&<small>Stale</small>}</td></tr>)}</tbody></table></div>
 </details>;
}
