"""Paced, cached read-only access to official NSE MCP for personal research.

Raw NSE quotes/history stay separate from the adjusted RRG caches and TRI feed.
No authentication, third-party package execution or fundamental fallback.
"""
import argparse
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo
import fcntl
import hashlib
import json
from pathlib import Path
import time

ROOT=Path(__file__).resolve().parents[1]
SERVERS={'bhavcopy':'https://mcp.nseindia.in/bhavcopy/cm/mcp','cm-market':'https://mcp.nseindia.in/cmmkt/mcp'}
TOOLS={'bhavcopy':{'get_bulk_quote','get_stock_history','get_corporate_actions','get_index_history','get_index_snapshot','get_market_breadth','nse_lookup_symbol'},
       'cm-market':{'cm_get_allstocks_status','cm_get_data_status','cm_get_stock_quote','cm_get_sme_stocks','cm_get_equity_stocks','cm_get_live_indices','cm_get_index_quote'}}
CACHE=ROOT/'data/nse-mcp'
STATE=ROOT/'.runtime/nse-mcp-rate.json'
LOCK=ROOT/'.runtime/nse-mcp.lock'


def request_delay(state,now):
    attempts=[float(t) for t in state.get('attempts',[]) if now-float(t)<60]
    wait=max(0,float(state.get('lastStarted',0))+6-now)
    if len(attempts)>=10:wait=max(wait,attempts[-10]+60-now+.01)
    return max(wait,float(state.get('blockedUntil',0))-now)


def validate(server,tool,args):
    if server not in SERVERS or tool not in TOOLS[server]:raise ValueError('Unsupported read-only NSE MCP tool')
    if not isinstance(args,dict):raise ValueError('Tool arguments must be an object')
    # Validate against the actual advertised schema archived during discovery.
    schemas=json.loads((ROOT/f'research/india-rrg/nse-mcp-2026-12-14/{server}-tools.json').read_text())
    schema=next(t['input_schema'] for t in schemas['tools'] if t['name']==tool)
    if set(args)-set(schema['properties']) or set(schema['required'])-set(args):raise ValueError('Invalid NSE MCP arguments')
    for key,value in args.items():
        kind=schema['properties'][key]['type']
        if kind=='string' and not isinstance(value,str):raise ValueError('Expected string: '+key)
        if kind=='integer' and (not isinstance(value,int) or isinstance(value,bool)):raise ValueError('Expected integer: '+key)
        if kind=='array' and (not isinstance(value,list) or not all(isinstance(v,str) for v in value)):raise ValueError('Expected symbol list')
    if 'symbols' in args and len(args['symbols'])>50:raise ValueError('NSE bulk quote maximum is 50')


async def _remote(server,tool,args):
    from mcp import ClientSession
    try:
        from mcp.client.streamable_http import streamable_http_client as transport
    except ImportError:
        from mcp.client.streamable_http import streamablehttp_client as transport
    async with asyncio.timeout(40):
        async with transport(SERVERS[server],terminate_on_close=False) as streams:
            async with ClientSession(*streams[:2]) as session:
                await session.initialize()
                result=await session.call_tool(tool,args)
                if getattr(result,'is_error',getattr(result,'isError',False)):
                    raise RuntimeError('NSE MCP returned an error: '+str(result.content))
                blocks=[b.text for b in result.content if getattr(b,'type',None)=='text']
                if len(blocks)!=1:raise ValueError('Unexpected NSE MCP response')
                return json.loads(blocks[0])


def fetch(server,tool,args,ttl=300):
    validate(server,tool,args)
    key=hashlib.sha256(json.dumps([server,tool,args],sort_keys=True).encode()).hexdigest()
    target=CACHE/'latest'/f'{key}.json'
    LOCK.parent.mkdir(exist_ok=True)
    with LOCK.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if target.exists():
            saved=json.loads(target.read_text())
            if 0<=time.time()-saved['retrievedEpoch']<ttl:return saved
        state=json.loads(STATE.read_text()) if STATE.exists() else {}
        delay=request_delay(state,time.time())
        if delay>60:raise RuntimeError('NSE MCP cooldown active; no request sent')
        if delay:time.sleep(delay)
        now=time.time();state.update(lastStarted=now,attempts=[t for t in state.get('attempts',[]) if now-t<60]+[now])
        STATE.write_text(json.dumps(state))
        try:data=asyncio.run(_remote(server,tool,args))
        except Exception as exc:
            state['lastError']=str(exc)
            # No retries, session workarounds or alternate hosts after provider refusal.
            state['blockedUntil']=time.time()+600
            STATE.write_text(json.dumps(state));raise
        record=dict(provider='NSE official MCP',serverUrl=SERVERS[server],tool=tool,arguments=args,
                    retrievedAt=datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(),retrievedEpoch=time.time(),
                    priceBasis='Raw / unadjusted NSE data; separate from adjusted RRG prices',data=data)
        directory=CACHE/'observations'/record['retrievedAt'][:10];directory.mkdir(parents=True,exist_ok=True)
        archive=directory/f'{time.time_ns()}-{key}.json';archive.write_text(json.dumps(record,indent=2)+'\n')
        target.parent.mkdir(parents=True,exist_ok=True)
        temporary=target.with_suffix('.tmp');temporary.write_text(json.dumps(record,indent=2)+'\n');temporary.replace(target)
        return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--server',choices=SERVERS,required=True)
    parser.add_argument('--tool',required=True);parser.add_argument('--args',default='{}');options=parser.parse_args()
    print(json.dumps(fetch(options.server,options.tool,json.loads(options.args)),indent=2))
