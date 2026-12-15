"""Conditional cache for public macro/report GETs; no cookies or credentials persisted."""
import hashlib
import json
import os
from pathlib import Path
import time
from incremental_cache import cache_lock

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'data/provider-http'

class SnapshotResponse:
    def __init__(self,body,meta):
        self.content=body;self.status_code=meta['status'];self.headers=meta.get('headers',{})
        self.text=body.decode(meta.get('encoding') or 'utf-8',errors='replace')
        self.ok=200<=self.status_code<400
    def json(self):return json.loads(self.text)
    def raise_for_status(self):
        if self.status_code>=400:raise RuntimeError(f'Provider HTTP {self.status_code}; response cached briefly without retry')


def cached_get(get,url,**kwargs):
    key=hashlib.sha256(json.dumps([url,kwargs.get('params')],sort_keys=True,default=str).encode()).hexdigest()
    path=CACHE/f'{key}.json'
    with cache_lock(path):
        try:
            saved=json.loads(path.read_text());body=bytes.fromhex(saved['body']);meta=saved['meta']
        except (OSError,ValueError,KeyError):body=b'';meta={}
        if meta and time.time()-meta['checkedAt']<meta.get('cacheSeconds',3600):
            return SnapshotResponse(body,meta)
        headers=dict(kwargs.pop('headers',{}) or {})
        if meta.get('headers',{}).get('ETag'):headers['If-None-Match']=meta['headers']['ETag']
        if meta.get('headers',{}).get('Last-Modified'):headers['If-Modified-Since']=meta['headers']['Last-Modified']
        try:
            response=get(url,headers=headers,**kwargs)
        except Exception as exc:
            if not isinstance(exc,OSError) and not type(exc).__module__.startswith('curl_cffi'):raise
            # Cache transport failures too, so repeated refreshes do not hammer a stalled source.
            response=SnapshotResponse(b'Provider request unavailable',{'status':503,'headers':{}})
        if response.status_code==304 and meta:
            meta['checkedAt']=time.time()
        else:
            body=response.content
            cooldown=3600
            retry=response.headers.get('Retry-After','')
            if retry:
                try:cooldown=max(cooldown,int(retry))
                except ValueError:
                    try:
                        from email.utils import parsedate_to_datetime
                        cooldown=max(cooldown,parsedate_to_datetime(retry).timestamp()-time.time())
                    except (TypeError,ValueError,OverflowError):pass
            meta={'status':response.status_code,'encoding':getattr(response,'encoding',None),'checkedAt':time.time(),'cacheSeconds':cooldown,
                  'headers':{k:response.headers[k] for k in ('ETag','Last-Modified') if k in response.headers}}
        path.parent.mkdir(parents=True,exist_ok=True)
        temp=path.with_suffix(f'.{os.getpid()}.tmp')
        temp.write_text(json.dumps({'url':url,'meta':meta,'body':body.hex()}));temp.replace(path)
        return SnapshotResponse(body,meta)
