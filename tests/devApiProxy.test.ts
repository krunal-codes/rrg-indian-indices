import test from 'node:test';
import assert from 'node:assert/strict';
import {createServer as createHttpServer} from 'node:http';
import type {AddressInfo} from 'node:net';
import {createServer} from 'vite';
import {dynamicApiProxy} from '../scripts/dev_api_proxy.ts';

test('live Vite proxy follows backend changes and returns JSON when the backend stops',async()=>{
  const a=createHttpServer((_req,res)=>{res.setHeader('Content-Type','application/json');res.end('{"ok":true,"backend":"a"}');});
  const b=createHttpServer((_req,res)=>{res.setHeader('Content-Type','application/json');res.end('{"ok":true,"backend":"b"}');});
  await new Promise<void>(resolve=>a.listen(0,'127.0.0.1',resolve));
  await new Promise<void>(resolve=>b.listen(0,'127.0.0.1',resolve));
  let target=`http://127.0.0.1:${(a.address() as AddressInfo).port}`;
  const vite=await createServer({configFile:false,logLevel:'silent',server:{host:'127.0.0.1',port:0,proxy:{'/api':dynamicApiProxy(()=>target)}}});
  try {
    await vite.listen();
    const url=`http://127.0.0.1:${(vite.httpServer!.address() as AddressInfo).port}/api/health`;
    assert.equal((await (await fetch(url)).json()).backend,'a');
    target=`http://127.0.0.1:${(b.address() as AddressInfo).port}`;
    assert.equal((await (await fetch(url,{method:'POST'})).json()).backend,'b');
    await new Promise<void>((resolve,reject)=>b.close(error=>error?reject(error):resolve()));
    const failed=await fetch(url);
    assert.equal(failed.status,503);
    assert.match((await failed.json()).error,/local data service is unavailable/);
    target=`http://127.0.0.1:${(a.address() as AddressInfo).port}`;
    assert.equal((await (await fetch(url)).json()).backend,'a');
  } finally {
    await vite.close();
    await new Promise<void>(resolve=>a.close(()=>resolve()));
    if(b.listening)await new Promise<void>(resolve=>b.close(()=>resolve()));
  }
});
