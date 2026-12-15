import {chromium} from 'playwright';
import {mkdir,open,readFile,unlink,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {readTrendlyneScreen,validateScreenUrl} from './trendlyne_screen.mjs';
import {createRequestGate} from './dvm_collector.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const runtime=path.join(root,'.runtime');
const lockPath=path.join(runtime,'trendlyne-import.lock');
const windowPath=path.join(runtime,'trendlyne-import-window.json');
let context, locked=false;
try {
  const source=validateScreenUrl(process.argv[2]);
  await mkdir(runtime,{recursive:true});
  try {const lock=await open(lockPath,'wx',0o600);await lock.writeFile(String(process.pid));await lock.close();locked=true;}
  catch(error) {
    if (error.code!=='EEXIST') throw error;
    const pid=Number(await readFile(lockPath,'utf8'));
    let alive=false;try {process.kill(pid,0);alive=true;}catch(e){if(e.code!=='ESRCH')alive=true;}
    if (alive) {
      let loginOpen=false;try{await readFile(windowPath,'utf8');loginOpen=true;}catch{}
      throw new Error(loginOpen?'Close the open Trendlyne sign-in browser window first, then click Check stocks & RRG.':'Another Trendlyne list import is running. Wait for it to finish.');
    }
    await unlink(lockPath);
    const lock=await open(lockPath,'wx',0o600);await lock.writeFile(String(process.pid));await lock.close();locked=true;
  }
  // Separate profile: no collector interruption, cookie copying or session transfer.
  context=await chromium.launchPersistentContext(path.join(runtime,'trendlyne-import-profile'),{headless:false,viewport:{width:1280,height:900}});
  const page=context.pages()[0]||await context.newPage();
  if (process.argv.includes('--login')) {
    const response=await page.goto(source,{waitUntil:'domcontentloaded',timeout:30000});
    if ([401,403,429].includes(response?.status())) throw new Error(`Trendlyne sign-in browser received HTTP ${response.status()}.`);
    await writeFile(windowPath,JSON.stringify({pid:process.pid,state:'open',openedAt:new Date().toISOString()}),{mode:0o600});
    await new Promise(resolve=>context.on('close',resolve));
    context=null;
    process.stdout.write(JSON.stringify({ok:true,login:true})+'\n');
  } else {
    const result=await readTrendlyneScreen(page,source,{gate:createRequestGate({perMinute:20})});
    process.stdout.write(JSON.stringify({ok:true,...result})+'\n');
  }
} catch(error) {process.stdout.write(JSON.stringify({ok:false,error:error.message})+'\n');process.exitCode=1;}
finally {await context?.close().catch(()=>{});if(locked){await unlink(lockPath).catch(()=>{});await unlink(windowPath).catch(()=>{});}}
