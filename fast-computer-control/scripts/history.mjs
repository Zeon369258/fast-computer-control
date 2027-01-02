// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import {createHash,randomUUID} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync,renameSync,statSync} from 'node:fs';
import {join} from 'node:path';
import {homedir} from 'node:os';

const hash=value=>createHash('sha256').update(JSON.stringify(value)).digest('hex');
const mid=a=>{const b=a.slice().sort((x,y)=>x-y);return (b[(b.length-1)>>1]+b[b.length>>1])/2};
const ttl=14*86400000;
const directory=()=>join(join(homedir(),'.cache'),'FastComputerControl','routes-v1');
function load(file){
  try{
    if(statSync(file).size>524288)return {};
    const data=JSON.parse(readFileSync(file,'utf8'));
    return Object.fromEntries(Object.entries(data).filter(([id,r])=>/^[a-f0-9]{64}$/.test(id)&&
      Number.isSafeInteger(r?.date)&&Date.now()-r.date>=0&&Date.now()-r.date<ttl&&
      Array.isArray(r.ms)&&r.ms.length<=7&&r.ms.every(x=>Number.isFinite(x)&&x>=0&&x<=120000)&&
      typeof r.failed==='boolean').slice(-512));
  }catch{return {}}
}
// Only hashes and verified wall times. A file never supplies executable routes.
export function history(shape,options){
  const file=join(directory(),'timings.json');
  const ids=new Map(options.map(name=>[name,hash(['0.6.9',shape,name])]));
  const rows=load(file);
  const get=name=>rows[ids.get(name)];
  const valid=options.filter(k=>!get(k)?.failed);
  const measured=valid.filter(k=>get(k)?.ms.length).sort((a,b)=>mid(get(a).ms)-mid(get(b).ms));
  const unknown=valid.filter(k=>!get(k)?.ms.length);
  const best=measured[0];
  const choice=unknown[0]||best;
  return {choice,known:!!choice&&choice===best, samples:name=>get(name)?.ms.slice()||[],
    failed:name=>!!get(name)?.failed,
    record(name,ms,ok){
      if(!ids.has(name)||!Number.isFinite(ms)||ms<0||ms>120000)return false;
      try{
        mkdirSync(directory(),{recursive:true,mode:0o700});
        const data=load(file),id=ids.get(name),prev=data[id]?.ms||[];
        delete data[id];
        data[id]={date:Date.now(),ms:ok?prev.concat(ms).slice(-7):[],failed:!ok};
        const tmp=file+'.'+randomUUID();
        writeFileSync(tmp,JSON.stringify(Object.fromEntries(Object.entries(data).slice(-512))),{flag:'wx',mode:0o600});
        renameSync(tmp,file);
        return true;
      }catch{return false}
    }};
}
