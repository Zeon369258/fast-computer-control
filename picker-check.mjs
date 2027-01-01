// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
// No real site, network or input. Isolate the timing history in a temporary home.
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pick,scope} from './fast-computer-control/scripts/chrome.mjs';
const home=mkdtempSync(join(tmpdir(),'fcc-picker-'));
process.env.USERPROFILE=process.env.HOME=home;
const url='https://example.org/', src=url+'one.png';
const frame={css:'iframe',origin:'https://example.com',path:'/picker'};
const args={frame,css:'img',src,after:{css:'#main',before:src,src,keepOpen:true},allowChanges:true};
try{
  for(const mode of ['duplicate','disabled','before','wrongFrame','prechecked']){
    let clicks=0;
    const outer={evaluate:async()=>mode==='wrongFrame'?'':frame.origin+frame.path};
    const parent={getAttribute:async()=>mode==='before'?'changed':src};
    const img={tagName:'IMG',isConnected:true,complete:true,naturalWidth:42,
      getBoundingClientRect:()=>({width:42,height:42}),
      closest:name=>name==='label'?{querySelector:q=>q.includes(':not(:checked)')&&mode==='prechecked'||
        q.includes(':not(:disabled)')&&mode==='disabled'?null:{}}:null};
    const image={evaluateAll:async fn=>fn(mode==='duplicate'?[img,img]:[img]),click:async()=>{clicks++}};
    const tab={id:mode,url:async()=>url,playwright:{
      locator:css=>css===frame.css?outer:parent,frameLocator:()=>({locator:()=>image})
    }};
    const pin=scope(tab,url);
    await assert.rejects(pick(tab,pin,args),/unavailable image|prior image changed|wrong frame/);
    await assert.rejects(pick(tab,pin,args),/check binding/);
    assert.equal(clicks,0);
  }
  // A deterministic host exercises the same postconditions without any live tabs.
  for(const scenario of ['ok','moved','early','above','wrongResult','restoreFailure','unchecked','changed']){
    const commands=[];
    let reads=0,spots=0;
    const cdp={async send(name,params){
      commands.push(params?.type??name);
      if(name==='Page.startScreencast'){
        assert.equal(params.maxWidth,1);assert.equal(params.maxHeight,1);
        assert.equal(params.everyNthFrame,1000000);
      }
      if(name==='Page.stopScreencast'&&scenario==='restoreFailure')throw Error('stop');
      if(params?.type==='mouseWheel')assert.equal(params.deltaY,2700);
      if(params?.type==='mouseReleased'&&scenario==='changed')throw Error('interrupted');
    }};
    const outer={
      async evaluate(fn,arg){
        if(!arg)return frame.origin+frame.path;
        spots++;
        return scenario==='above'&&spots===2?null:[arg.x+30,arg.y+20];
      }
    };
    const parent={getAttribute:async()=>src,evaluate:async()=>scenario==='wrongResult'?url+'two.png':src};
    const image={async evaluateAll(fn,arg){
      if(commands.includes('mouseReleased')){
        if(scenario==='unchecked')throw Error('read failed');
        return true;
      }
      if(scenario==='early')throw Error('stop');
      if(!arg)return {x:20,y:2900,w:900,h:510,cy:200};
      reads++;
      if(scenario==='moved')return null;
      return reads===1?[]:reads===2?[20,181]:[20,180];
    }};
    const tab={id:scenario,url:async()=>url,capabilities:{get:async()=>cdp},playwright:{
      locator:css=>css===frame.css?outer:parent,frameLocator:()=>({locator:()=>image})
    }};
    const pin=scope(tab,url);
    const run=()=>pick(tab,pin,{...args,after:{...args.after,css:'#'+scenario}});
    if(scenario==='ok'){
      const result=await run();
      assert.equal(result.stages.method,'renderWheel');
      assert.equal(reads,4);
      assert.equal(result.stages.saved,true);
    }else{
      await assert.rejects(run(),/inspect state/);
      await assert.rejects(run(),/check binding/);
    }
    assert.equal(commands[0],'Page.startScreencast');
    assert.equal(commands.at(-1),'Page.stopScreencast');
    assert.equal(commands.filter(x=>x==='Page.stopScreencast').length,1);
    assert.equal(commands.filter(x=>x==='mousePressed').length,['early','moved','above'].includes(scenario)?0:1);
  }
  console.log('Picker rejection and replay guard checks passed');
}finally{rmSync(home,{recursive:true,force:true})}
