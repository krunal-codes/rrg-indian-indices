import test from 'node:test';
import assert from 'node:assert/strict';
import { readApiJson } from '../src/data/apiResponse.ts';
import { runtimeApiTarget } from '../scripts/dev_api_target.ts';

test('empty failed proxy responses produce an actionable service error', async()=>{
  await assert.rejects(readApiJson(new Response('',{status:500})), /local data service is unavailable/);
});
test('empty successful and truncated JSON responses never leak JSON parser exceptions', async()=>{
  await assert.rejects(readApiJson(new Response('')),/empty response/);
  await assert.rejects(readApiJson(new Response('{"ok":')),/invalid response/);
  await assert.rejects(readApiJson(new Response('<html>Bad gateway</html>',{status:502})),/local data service is unavailable/);
});
test('valid payloads and server error messages are preserved',async()=>{
  assert.deepEqual(await readApiJson(new Response('{"ok":true,"payload":{"stocks":[]}}')), {ok:true,payload:{stocks:[]}});
  assert.equal((await readApiJson(new Response('{"ok":false,"error":"Stock not found"}',{status:400}))).error,'Stock not found');
});
test('open frontends follow changed launcher backend ports rather than stale .env targets',()=>{
  assert.equal(runtimeApiTarget('{"backend_port":8790}','http://127.0.0.1:8788'),'http://127.0.0.1:8790');
  assert.equal(runtimeApiTarget('{"backend_port":8791}','http://127.0.0.1:8788'),'http://127.0.0.1:8791');
});
test('invalid launcher state falls back without accepting arbitrary destinations',()=>{
  for (const state of [undefined,'broken','{}','{"backend_port":"8790"}','{"backend_port":0}','{"backend_port":65536}']) {
    assert.equal(runtimeApiTarget(state,'http://127.0.0.1:8788'),'http://127.0.0.1:8788');
  }
});
