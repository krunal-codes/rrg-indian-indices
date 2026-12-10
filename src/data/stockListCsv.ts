/** Quoted CSV fields and exact local company-name matches; never silently drop a stock. */
export function stockSymbolsFromCsv(text:string, known:{symbol:string;name:string}[]):string[] {
  const rows:string[][]=[];let row:string[]=[],field='',quoted=false;
  for(let i=0;i<text.length;i++) {
    const c=text[i];
    if(c==='"') {if(quoted&&text[i+1]==='"'){field+='"';i++;}else quoted=!quoted;}
    else if(!quoted&&(c===','||c==='\n')) {row.push(field.trim());field='';if(c==='\n'){if(row.some(Boolean))rows.push(row);row=[];}}
    else if(c!=='\r')field+=c;
  }
  if(quoted)throw new Error('CSV contains an unfinished quoted field.');
  row.push(field.trim());if(row.some(Boolean))rows.push(row);
  if(rows.length<2)throw new Error('CSV needs a header and at least one stock.');
  const headers=rows.shift()!.map(h=>h.replace(/^\uFEFF/,'').toLowerCase().replace(/[^a-z0-9]/g,''));
  const explicit=headers.findIndex(h=>/^(nsesymbol|nsecode|nse|symbol|ticker|stockcode)$/.test(h));
  const nameCol=headers.findIndex(h=>/^(stock|stockname|company|companyname|name)$/.test(h));
  if(explicit<0&&nameCol<0)throw new Error('CSV needs an NSE Symbol/code or Stock name column.');
  const normalize=(v:string)=>v.toLowerCase().replace(/\b(limited|ltd)\.?\b/g,'').replace(/[^a-z0-9]/g,'');
  const names=new Map<string,Set<string>>();
  const symbols=new Map(known.map(s=>[s.symbol.toUpperCase(),s.symbol]));
  for(const stock of known){const key=normalize(stock.name);if(!names.has(key))names.set(key,new Set());names.get(key)!.add(stock.symbol);}
  const output=new Set<string>();
  for(const [i,values] of rows.entries()){
    const value=values[explicit>=0?explicit:nameCol]?.trim()??'';
    const code=value.toUpperCase().replace(/^NSE\s*:\s*/,'').replace(/\.NS$/,'');
    if(explicit>=0&&/^[A-Z0-9&_-]{1,30}$/.test(code)){output.add(code);continue;}
    if(symbols.has(code)){output.add(code);continue;}
    const matches=names.get(normalize(value));
    if(matches?.size===1){output.add([...matches][0]);continue;}
    throw new Error(`Cannot resolve stock on CSV row ${i+2}. Export an NSE Symbol/code column. No partial list was imported.`);
  }
  return [...output];
}
