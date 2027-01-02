// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import {mkdirSync,rmdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {join} from 'node:path'
import {homedir} from 'node:os'
import {AsyncLocalStorage} from 'node:async_hooks'
const current=new AsyncLocalStorage()
const root=join(homedir(),'.cache','FastComputerControl','tabs')
export async function withTab(id,fn){
  if(id==null)return fn()
  const name=createHash('sha256').update(String(id)).digest('hex')
  const parent=current.getStore()
  if(parent?.name===name&&parent.active)return fn()
  mkdirSync(root,{recursive:true})
  const dir=join(root,name)
  try{mkdirSync(dir)}catch(e){
    if(e.code==='EEXIST')throw Error('FCC: tab occupied, check owner before retry')
    throw e
  }
  const state={name,active:true}
  try{return await current.run(state,fn)}
  finally{state.active=false;rmdirSync(dir)}
}
