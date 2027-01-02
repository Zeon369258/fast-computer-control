// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import {withTab} from './fast-computer-control/scripts/control.mjs'
import {scope,readPages} from './fast-computer-control/scripts/chrome.mjs'
const tab={id:'fixture-'+process.pid,url:async()=>'https://example.org/'}
const pin=()=>scope(tab,'https://example.org/')
const calls=[],saved=[]
let stale=true
const plan={guard:async()=>true,total:3,size:2,advance:p=>calls.push(p),verify:r=>r.rows.length>0,
  read:page=>({page,total:3,rows:page===1?['a','b']:['c'],busy:page===2&&stale&&(stale=false,true)}),
  commit:r=>saved.push(r.page),key:x=>x}
await withTab(tab.id,async()=>{
 const proc=spawnSync(process.execPath,['--input-type=module','-e',
  "import {withTab} from './fast-computer-control/scripts/control.mjs';await withTab('"+tab.id+"',()=>{})"])
 assert.match(String(proc.stderr),/tab occupied/)
 await withTab(tab.id+'x',async()=>{})
})
assert.equal((await readPages(tab,pin(),plan)).rows,3)
assert.deepEqual(calls,[2]);assert.deepEqual(saved,[1,2])
await assert.rejects(readPages(tab,pin(),{...plan,guard:async()=>false}),/scope/)
await assert.rejects(readPages(tab,pin(),{...plan,verify:()=>false}),/unverified/)
await assert.rejects(readPages(tab,pin(),{...plan,first:2,previousKeys:['a','c']}),/duplicate/)
await assert.rejects(readPages(tab,pin(),{...plan,timeout:1,read:()=>({page:1,total:3,busy:true})}),/deadline/)
assert.equal((await readPages(tab,pin(),{...plan,first:2,previousKeys:['a','b']})).rows,3)
const chunk=await readPages(tab,pin(),{...plan,maxPages:1})
assert.equal(chunk.complete,false)
assert.equal((await readPages(tab,pin(),{...plan,first:2,previousKeys:['a','b'],continueFromPrevious:true})).complete,true)
await assert.rejects(readPages(tab,pin(),{...plan,first:2,previousKeys:['b','a'],continueFromPrevious:true}),/checkpoint/)
console.log('PASS contention, isolation, stale page, deadline, guard, verification, duplicates, resume')
