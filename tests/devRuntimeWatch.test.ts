import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp, mkdir, writeFile, rename, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createServer} from 'vite';
import {runtimeWatchIgnored} from '../scripts/dev_runtime_watch.ts';

test('background atomic cache and progress writes do not trigger Vite reloads; source edits still do',async()=>{
  const root=await mkdtemp(join(tmpdir(),'rrg-watch-'));
  for(const dir of ['data','.runtime','src','src/data'])await mkdir(join(root,dir));
  await writeFile(join(root,'src','main.ts'),'export const value=1');
  const server=await createServer({root,configFile:false,logLevel:'silent',server:{watch:{ignored:runtimeWatchIgnored(root)}}});
  const events:string[]=[];
  server.watcher.on('all',(_event,path)=>events.push(path));
  try {
    await new Promise<void>(resolve=>server.watcher.once('ready',resolve));
    await writeFile(join(root,'data','.dvm-result.tmp'),'{}');
    await rename(join(root,'data','.dvm-result.tmp'),join(root,'data','trendlyne_dvm.json'));
    await writeFile(join(root,'.runtime','dvm-status.json'),'{"completed":1}');
    await writeFile(join(root,'src/data','stage2Stocks.json'),'{"asOfDate":"test"}');
    await writeFile(join(root,'src','main.ts'),'export const value=2');
    const deadline=Date.now()+3000;
    while(!events.some(path=>path.endsWith('main.ts')) && Date.now()<deadline)await new Promise(resolve=>setTimeout(resolve,25));
    await new Promise(resolve=>setTimeout(resolve,150));
    assert.ok(events.some(path=>path.endsWith('main.ts')),'frontend source must still be watched');
    assert.deepEqual(events.filter(path=>!path.endsWith('main.ts')),[],'background writes must be ignored');
  } finally {await server.close();await rm(root,{recursive:true,force:true});}
});
