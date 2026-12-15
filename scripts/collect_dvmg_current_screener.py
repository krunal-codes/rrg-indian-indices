#!/usr/bin/env python3
"""Reproducible free Screener MCP acquisition using the installed connection.

Credentials are read into the subprocess environment only; never printed/saved.
Respect the configured server's pacing/cooldown. Exact symbols/scopes required.
No aliases are admitted. Existing successful files are never overwritten.
"""
import argparse
import fcntl
import asyncio
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tomllib
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path(__file__).resolve().parents[1]


def write(path, payload):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(payload,indent=2,allow_nan=False)+'\n');tmp.replace(path)


async def run(args):
    base=args.directory.resolve()
    if not base.is_relative_to(ROOT/'data/dvmg/current'):
        raise ValueError('Output must stay in the ignored current-data directory')
    universe=json.loads((base/'raw/universe.json').read_text())
    symbols=[q['nse_symbol'] for q in universe['data']['results']]
    pilot=ROOT/'data/dvmg/current/raw/universe.json'
    if pilot.exists() and base.name=='nifty500':
        priority=[q['nse_symbol'] for q in json.loads(pilot.read_text())['data']['results']]
        symbols=[s for s in priority if s in symbols]+[s for s in symbols if s not in priority]
    if args.symbols:
        unknown=set(args.symbols)-set(symbols)
        if unknown:raise ValueError('Requested symbols outside frozen universe')
        symbols=args.symbols
    if args.limit:symbols=symbols[:args.limit]
    # Reuse the exact configured local MCP server, with no new account or settings.
    connections=tomllib.loads((Path.home()/'.codex/config.toml').read_text())
    configured=connections['mcp_servers']['screener']
    params=StdioServerParameters(command=configured['command'],args=configured.get('args',[]),env={**os.environ,**configured.get('env',{})})
    state_path=base/'acquisition.json'
    previous=json.loads(state_path.read_text()) if state_path.exists() else None
    if previous:
        digest=hashlib.sha256(state_path.read_bytes()).hexdigest();archive=base/'acquisition-runs'/f'{digest}.json'
        if not archive.exists():archive.parent.mkdir(parents=True,exist_ok=True);archive.write_bytes(state_path.read_bytes())
    state={'started_at':datetime.now(timezone.utc).isoformat(),'attempts':[],'target_symbols':symbols,'financial_type':args.financial_type,'universe_records':len(universe['data']['results'])}
    state['running']=True;state['stop_reason']=None;write(state_path,state)
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer,read_timeout_seconds=180.0) as session:
            await session.initialize()
            advertised={t.name for t in (await session.list_tools()).tools}
            print(json.dumps({'advertised_required_tools':sorted(n for n in advertised if 'financ' in n or 'quarter' in n)}),flush=True)
            if not {'get_financials','get_quarterly_results'}<=advertised:
                raise RuntimeError('Configured server does not advertise required Screener tools')
            for i,symbol in enumerate(symbols):
                for kind in ('profit_loss','balance_sheet','cash_flow','ratios','quarterly'):
                    suffix='-standalone' if args.financial_type=='standalone' else ''
                    path=base/'screener'/f'{symbol}-{kind}{suffix}.json'
                    if path.exists():
                        saved=json.loads(path.read_text())
                        if saved.get('status')=='ok' and (saved.get('data') or {}).get('symbol')==symbol:continue
                    kwargs={'symbol':symbol,'financial_type':args.financial_type}
                    name='get_quarterly_results' if kind=='quarterly' else 'get_financials'
                    if kind!='quarterly':kwargs.update({'statement':kind,'years':5})
                    result=await session.call_tool(name,kwargs)
                    payload=getattr(result,'structuredContent',None)
                    if payload is None:
                        texts=[c.text for c in result.content if getattr(c,'type',None)=='text']
                        payload=json.loads(texts[0])
                    meta=payload.get('meta') or {};data=payload.get('data') or {}
                    # No fuzzy-symbol resolution; genuine standalone fallback is preserved
                    # as unavailable for the consolidated normalizer, never relabelled.
                    if data.get('symbol') and data['symbol']!=symbol:
                        payload={'status':'error','data':None,'reason':'Exact requested symbol not served; resolved alias withheld'}
                    stamp=datetime.now(timezone.utc).isoformat()
                    payload['_retrieved_at']=stamp
                    # Preserve previous failed attempts too; success is write-once.
                    if path.exists():
                        old=hashlib.sha256(path.read_bytes()).hexdigest()
                        prior=base/'attempts'/f'{symbol}-{kind}-{old}.json'
                        if not prior.exists():prior.parent.mkdir(parents=True,exist_ok=True);prior.write_bytes(path.read_bytes())
                    write(path,payload)
                    state['attempts'].append({'symbol':symbol,'kind':kind,'status':payload.get('status'),'retrieved_at':stamp,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
                    state['current_symbol']=symbol;state['completed_companies']=i;write(state_path,state)
                    error=payload.get('error') or {}
                    reason=str(payload.get('reason',''))+' '+str(error.get('message',''))
                    if error.get('http_status') in (401,403,405,429) or any(s in reason.lower() for s in ('captcha','rate limit','login required','access denied')):
                        state.update({'running':False,'stop_reason':f'Provider access/rate response for {symbol} {kind}; no bypass or automatic retry','completed_at':stamp});write(state_path,state)
                        print(json.dumps({'stopped':state['stop_reason'],'completed_companies':i}),flush=True);return
                state['completed_companies']=i+1;state['current_symbol']=symbol;write(state_path,state)
                print(json.dumps({'symbol':symbol,'company':i+1,'total':len(symbols)}),flush=True)
    state.update({'running':False,'completed_companies':len(symbols),'completed_at':datetime.now(timezone.utc).isoformat()});write(state_path,state)


def main():
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,required=True);p.add_argument('--limit',type=int,default=0);p.add_argument('--symbols',nargs='+');p.add_argument('--financial-type',choices=['consolidated','standalone'],default='consolidated')
    args=p.parse_args()
    try:
        args.directory.mkdir(parents=True,exist_ok=True)
        with (args.directory/'acquisition.lock').open('w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            asyncio.run(run(args))
    except BlockingIOError:
        print(json.dumps({'stopped':'Acquisition/build lock already held; existing job state preserved'}),flush=True)
        raise SystemExit(1)
    except Exception as exc:
        # Do not include connection config or environment in exception output.
        state_path=args.directory/'acquisition.json'
        state=json.loads(state_path.read_text()) if state_path.exists() else {}
        def leaves(error):
            if hasattr(error,'exceptions'):return [leaf for sub in error.exceptions for leaf in leaves(sub)]
            return [error]
        kinds=[type(e).__name__ for e in leaves(exc)]
        safe=[]
        for e in leaves(exc):
            if isinstance(e,RuntimeError) and str(e).startswith('Configured server'):safe.append(str(e))
            elif isinstance(e,ValueError):safe.append('Invalid source JSON or output path')
            elif isinstance(e,TypeError):
                message=str(e)
                # TypeError text comes from the SDK's argument checks. Only expose
                # known API keywords, not arbitrary values or source payloads.
                safe.append('MCP SDK type/argument error; '+ ('read_timeout_seconds' if 'read_timeout_seconds' in message else 'initialization'))
        state.update({'running':False,'stop_reason':','.join(kinds)+' during acquisition'+(': '+'; '.join(safe) if safe else ''),'completed_at':datetime.now(timezone.utc).isoformat()});write(state_path,state)
        print(json.dumps({'stopped':state['stop_reason']}),flush=True)
        raise SystemExit(1)

if __name__=='__main__':main()
