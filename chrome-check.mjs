// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import assert from 'node:assert/strict';
import {scope,run,point,pick,upload,version} from './fast-computer-control/scripts/chrome.mjs';
const url='https://example.org/';
const tab={id:'1',url:async()=>url};
const pin=scope(tab,url);
assert.equal(version,'0.6.7');
for (const bad of ['file:///tmp','http://example.org','https://a:b@example.org'])
  assert.throws(()=>scope(tab,bad));
for(const steps of [[],[{op:'click',css:'#x',post:{css:'#y'}}],
  [{op:'eval',css:'body'}],Array(33).fill({op:'count',css:'p'})])
  await assert.rejects(run(tab,pin,steps),/batch size|explicit action|unknown operation/);
await assert.rejects(point(tab,pin,{}),/point scope/);
await assert.rejects(pick(tab,pin,{}),/picker scope/);
await assert.rejects(upload(tab,pin,{}),/upload scope/);
const read=()=>[{op:'count',css:'h1'}];
await assert.rejects(run({...tab,id:'2'},pin,read()),/unbound/);
await assert.rejects(run({...tab,url:async()=>url+'new'},pin,read()),/page changed/);
await assert.rejects(run(tab,pin,read()),/stopped/);
console.log('Chrome module guard checks passed');
