// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const median=a=>a.slice().sort((a,b)=>a-b)[Math.floor(a.length/2)]
for(const root of ['base','isolated/skills']){
 const f=await import(pathToFileURL(resolve(root,'fast-computer-control/scripts/chrome.mjs')))
 const scope={tabId:'offline-bench'},data=Array.from({length:100},(_,i)=>i+1)
 let runs=[]
 for(let round=0;round<31;round++){
  const start=performance.now()
  const w=f.workflow({scope,guard:()=>true,profile:false,steps:[{name:'subtotal',routes:{playwright:async()=>data.reduce((a,b)=>a+b,0)},verify:async x=>x===5050}]})
  const a=await w.next({},{id:'1',approved:true,scope})
  if(a.results[0]!==5050)throw Error()
  const t=performance.now()
  for(let i=2;i<=65;i++)await w.next({},{id:String(i),approved:true,scope})
  runs.push([t-start,performance.now()-t])
 }
 console.log(f.version,[0,1].map(i=>median(runs.map(a=>a[i]))))
}
