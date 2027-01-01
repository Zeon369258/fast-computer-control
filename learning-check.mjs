// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import {workflow} from './fast-computer-control/scripts/workflow.mjs';
import {history} from './fast-computer-control/scripts/history.mjs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';
if(process.argv.length===2){
  const home=mkdtempSync(join(tmpdir(),'fcc-route-test-'));
  try{
    const file=join(home,'.cache','FastComputerControl','routes-v1','timings.json');
    function child(phase){
      const r=spawnSync(process.execPath,[fileURLToPath(import.meta.url),phase],
        {env:{...process.env,HOME:home,USERPROFILE:home},encoding:'utf8'});
      assert.equal(r.status,0,r.stderr);
    }
    child('discover');
    const data=readFileSync(file,'utf8');
    assert(!/secret|example|private|playwright|api|order/.test(data));
    child('reuse');
    child('change');
    child('reject');
    child('avoid');
    writeFileSync(file,'{invalid');
    child('discover');
    const rows=JSON.parse(readFileSync(file));
    for(const r of Object.values(rows))r.date=1;
    writeFileSync(file,JSON.stringify(rows));
    child('discover');
    console.log('Discovery, eligibility, restart, invalidation, quarantine, expiry and private cache tests passed');
  }finally{rmSync(home,{recursive:true,force:true})}
}else{
  const phase=process.argv[2],scope={};
  let now=0,n=0;
  const adapters={api:{read(){n++;now+=80;return 7}},
    com:{supports(){return false},read(){throw Error('disabled')}},
    playwright:{read(){n++;now+=10;return phase==='reject'?9:7}}};
  const f=workflow({guard:()=>true,scope,clock:()=>now,profile:phase==='change'?'other':'secret.example',
    adapters,steps:[{name:'order',operation:'read',verify:v=>v===7}]});
  const call=id=>f.next('private',{id,scope,approved:true});
  if(phase==='reject'){await assert.rejects(call('1'));assert.equal(n,1)}
  else{
    const r=await call('1');
    assert.equal(r.trace[0].route,phase==='reuse'?'playwright':'api');
    assert.equal(n,1);
    if(phase==='reuse')assert(r.trace[0].learned);
    if(phase==='discover'){
      assert.equal((await call('2')).trace[0].route,'playwright');
      assert.equal(n,2);
    }
  }
}
