// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {identifySite} from './fast-computer-control/scripts/sites.mjs';
import {siteScope,readSite} from './fast-computer-control/scripts/chrome.mjs';
const db=JSON.parse(readFileSync('./fast-computer-control/scripts/catalog.json','utf8'));
let count=0;
for(const [key,item] of Object.entries(db)){
  for(const host of item.hosts){
    count++;
    assert.equal(identifySite(key,'https://'+host+'/'),key);
    assert.throws(()=>identifySite(key,'https://'+host+'.example.org'));
    assert.throws(()=>identifySite(key,'https://bad'+host));
    assert.throws(()=>identifySite(key,'https://test@'+host));
    assert.throws(()=>identifySite(key,'http://'+host));
  }
}
const tab={id:'sample',url:async()=> 'https://creator.xiaohongshu.com/demo'};
const pin=await siteScope(tab,'小红书');
const box={getClientRects:()=>[1],closest:()=>null,querySelector:()=>null};
const rows={evaluateAll:(fn,arg)=>fn([{...box,querySelectorAll:()=>[{...box,innerText:'00123'}]}],arg)};
globalThis.getComputedStyle=()=>({visibility:'visible'});
const opts={app:'xhs',rows,fields:{id:'.id'},guard:async()=>true};
assert.deepEqual((await readSite(tab,pin,opts)).values,[['00123']]);
await assert.rejects(readSite(tab,pin,{...opts,app:'X'}));
await assert.rejects(readSite(tab,pin,{...opts,guard:async()=>false}));
await assert.rejects(readSite(tab,pin,opts));
const next=await siteScope(tab,'xhs');
tab.url=async()=> 'https://creator.xiaohongshu.com/other';
await assert.rejects(readSite(tab,next,opts));
console.log('PASS mock site guard, account, navigation, stale pin, domain rules:',count)
