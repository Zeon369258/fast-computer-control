// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
// Trusted host callbacks only. Never evaluate page-supplied instructions.
export async function collect({total,size,first=1,read,advance,verify,key,commit,check,
    timeout=20000,previousKeys=[],maxPages=10000,chunkMs=120000,continueFromPrevious=false}){
  const start=performance.now(),times=[],seen=new Set(previousKeys)
  const demand=(v,msg)=>{if(!v)throw Error('FCC reports: '+msg)}
  demand([read,advance,verify,key,commit,check].every(f=>typeof f==='function'),'missing callback')
  demand([total,size,first,timeout,maxPages,chunkMs].every(x=>Number.isSafeInteger(x)&&x>0)
    && first<=Math.ceil(total/size)&&seen.size===(first-1)*size
    && seen.size===previousKeys.length,'invalid scope or resume')
  const guard=async()=>demand(await check()===true,'scope changed')
  let prior
  if(continueFromPrevious){
    demand(first>1,'no previous page')
    await guard()
    const previous=await read(first-1)
    demand(previous.page===first-1&&!previous.busy&&previous.total===total&&
      previous.rows.length===size&&previous.rows.every((r,i)=>key(r)===previousKeys[previousKeys.length-size+i])
      &&await verify(previous)===true,'checkpoint mismatch')
    prior=previous
  }
  for(let page=first;page<=Math.ceil(total/size)&&page-first<maxPages;page++){
    if(times.length&&performance.now()-start>=chunkMs)break
    const begin=performance.now()
    await guard()
    if(prior)await advance(page,prior) // exactly once, including on timeout
    const sent=performance.now()
    let polls=0
    for(;;){
      demand(performance.now()-begin<timeout,'deadline')
      const r=await read(page)
      polls++
      demand(r&&r.total===total&&[page,page-1].includes(r.page),'unexpected range')
      if(!r.busy&&r.page===page&&r.rows?.length===Math.min(size,total-(page-1)*size)){
        const keys=r.rows.map(key)
        if(!prior||keys[0]!==key(prior.rows[0])){
          demand(new Set(keys).size===keys.length&&keys.every(k=>typeof k==='string'&&k.trim()&&!seen.has(k)),'duplicate or missing key')
          demand(await verify(r)===true,'unverified page')
          await guard()
          demand(performance.now()-begin<timeout,'late result')
          await commit(r)
          keys.forEach(k=>seen.add(k))
          times.push({page,polls,dispatchMs:sent-begin,ms:performance.now()-begin})
          prior=r
          break
        }
      }
      await new Promise(resolve=>setTimeout(resolve,Math.min(250,20*polls)))
      await guard()
    }
  }
  return {complete:seen.size===total,rows:seen.size,ms:performance.now()-start,times}
}
