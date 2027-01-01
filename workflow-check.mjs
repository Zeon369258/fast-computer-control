// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import {workflow} from './fast-computer-control/scripts/workflow.mjs';
import assert from 'node:assert/strict';
const scope={},permit=i=>({scope,approved:true,id:String(i)});
let clock=0,executed=[],active=true;
const route=(name,ms)=>x=>{clock+=ms;executed.push(name);return x};
const w=workflow({scope,profile:false,clock:()=>clock,guard:()=>active,steps:[
 {name:'input',routes:{api:route('A',80),uia:route('U',20)},verify:(r,x)=>r===x},
 {name:'result',routes:{com:(x,out)=>out[0]},verify:(r,x)=>r===x}
]});
const a=await w.batch([1,2,3,4].map(item=>({item,permit:permit(item)})));
assert.deepEqual(executed,['A','U','U','U']);
assert.equal(a[1].phase,'replan');
assert.equal(a[3].total,20);
await assert.rejects(w.next(4,permit(4)),/duplicate/);
await assert.rejects(w.next(5,{...permit(5),scope:{}}),/scope/);
active=false;
await assert.rejects(w.next(5,permit(5)),/stopped/);
active=true;
await assert.rejects(w.next(6,permit(6)),/stopped/);
let n=0;
for(const bad of [false,true]){
 const badPlan=workflow({scope,profile:false,guard:()=>true,steps:[
 {name:'write',routes:{cdp:()=>++n,opencv:()=>++n},verify:()=>false},
 {name:'unknown',routes:bad?{}:{api:()=>++n},verify:()=>true}
 ]});
 await assert.rejects(badPlan.next(1,permit(1)),/stopped/);
}
assert.equal(n,1);
console.log('workflow: repeat, replan, faster route, scope, takeover, no replay, unknown step passed');
