// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import {readFileSync} from 'node:fs';
const catalog=JSON.parse(readFileSync(new URL('./catalog.json',import.meta.url),'utf8'));
const names=new Map(Object.entries(catalog).flatMap(([id,v])=>[id,...v.aliases].map(n=>[n,id])));
export function identifySite(name,href){
  const id=names.get(String(name).trim().toLowerCase()), url=new URL(href);
  if(!id||url.protocol!=='https:'||url.port||url.username||url.password||
    !catalog[id].hosts.some(h=>url.hostname===h||url.hostname.endsWith('.'+h)))
    throw Error('FCC: unexpected site');
  return id;
}
// Caller supplies the visible account check and one already inspected row locator.
export async function readSite(tab,pin,{app,guard,rows,fields,limit=25}){
  const id=identifySite(app,pin.href);
  const entries=Object.entries(fields);
  if(!Number.isInteger(limit)||limit<1||limit>100||!entries.length||entries.length>12||
    !entries.every(([k,v])=>/^[a-zA-Z][a-zA-Z0-9_]{0,39}$/.test(k)&&typeof v==='string'&&v.length&&v.length<=180))
    throw Error('FCC: invalid columns');
  async function check(){
    if(String(tab.id)!==pin.tabId||await tab.url()!==pin.href||await guard(tab)!==true)
      throw Error('FCC: page or account changed');
  }
  await check();
  const values=await rows.evaluateAll((els,{entries,limit})=>{
    const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility==='visible'&&!e.closest('[hidden],[aria-hidden="true"]');
    const selected=els.filter(visible);
    if(!selected.length||selected.length>limit)throw Error('FCC: row count');
    return selected.map(row=>entries.map(([,sel])=>{
      const cells=[...row.querySelectorAll(sel)].filter(visible);
      if(cells.length!==1)throw Error('FCC: column count');
      const cell=cells[0],excluded='input,textarea,select,[contenteditable],[role=textbox]';
      if(cell.closest(excluded)||cell.querySelector(excluded))throw Error('FCC: editable field');
      const value=cell.innerText.trim();
      if(!value||value.length>256)throw Error('FCC: empty or oversized cell');
      return value;
    }));
  },{entries,limit});
  await check();
  return {app:id,scope:'rendered rows only',columns:entries.map(([k])=>k),values};
}
