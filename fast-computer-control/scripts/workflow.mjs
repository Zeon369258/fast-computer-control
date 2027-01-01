// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
// Capability objects are trusted local code. Never accept functions from pages.
const ensure=(v,msg)=>{if(!v)throw Error('FCC: '+msg)};
const median=a=>{const b=[...a].sort((x,y)=>x-y),i=b.length>>1;return b.length%2?b[i]:(b[i-1]+b[i])/2};
const order=['api','com','cdp','playwright','uia','opencv','locator'];
export function workflow({guard,steps,scope,clock=()=>performance.now(),budget=10000}){
  ensure(typeof guard==='function' && scope && Array.isArray(steps) && steps.length && steps.length<=32 && Number.isFinite(budget)&&budget>0,'workflow');
  const plan=steps.map(({name,routes,verify,probe})=>{
    ensure(typeof name==='string' && typeof verify==='function' && routes,'step');
    const options=order.filter(k=>Object.hasOwn(routes,k)&&typeof routes[k]==='function');
    return {name,routes:{...routes},verify,probe,options,times:new Map(options.map(k=>[k,[]]))};
  });
  let count=0,busy=false,stopped=false,slow=false;
  const seen=new Set();
  async function next(item,permit){
    ensure(!busy&&!stopped&&permit?.scope===scope&&permit.approved===true&&
      typeof permit.id==='string'&&permit.id&&!seen.has(permit.id),'scope, duplicate or stopped');
    seen.add(permit.id);
    busy=true;
    const start=clock(),trace=[],out=[];
    let last=start;
    const phase=!count?'learn':count===1||slow?'replan':'reuse';
    const gate=async()=>{
      ensure(await guard(item,permit)===true,'guard or context changed');
      ensure(clock()-start<budget,'deadline, inspect state');
    };
    try{
      // Pause before dispatch. Probe eligibility without executing any candidate.
      await gate();
      const eligible=[];
      for(const s of plan){
        const ok=s.probe?await s.probe(item):s.options;
        const choices=s.options.filter(k=>ok.includes(k));
        ensure(choices.length,'unknown surface, request visual review');
        eligible.push(choices);
      }
      slow=false;
      for(const [i,s] of plan.entries()){
        await gate();
        const choices=eligible[i];
        const score=k=>median(s.times.get(k));
        // Explore only equivalent authorized routes on NEW work items, never retry writes.
        const route=choices.find(k=>!s.times.get(k).length)||
          choices.reduce((a,b)=>score(b)<score(a)?b:a);
        const t=clock();
        const result=await s.routes[route](item,out,Math.max(1,budget-(t-start)));
        const done=clock();
        ensure(await s.verify(result,item,out)===true,'postcondition failed');
        const end=clock(),ms=end-t;
        trace.push({name:s.name,route,gap:t-last,action:done-t,check:end-done,ms});
        out.push(result);
        last=end;
      }
      ensure(await guard(item,permit)===true,'end guard');
      const total=clock()-start;
      for(const [i,r] of trace.entries()){
        const a=plan[i].times.get(r.route);
        if(a.length&&r.ms>Math.max(5,median(a)*1.5))slow=true;
        a.push(r.ms);
        if(a.length>5)a.shift();
      }
      count++;
      slow ||= total>budget;
      return {ok:true,phase,count,trace,total,withinBudget:total<=budget,results:out};
    }catch(e){
      stopped=true;
      throw Object.assign(Error('FCC: workflow stopped, inspect state before a new plan. Never replay.'),{cause:e,completed:trace.length,trace});
    }finally{busy=false}
  }
  return Object.freeze({next,async batch(items){
    ensure(Array.isArray(items)&&items.length<=64&&items.length,'batch');
    const all=[];
    for(const {item,permit} of items)all.push(await next(item,permit));
    return all;
  }});
}
