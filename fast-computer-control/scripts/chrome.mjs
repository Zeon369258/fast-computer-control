// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
// Loaded in the browser host, never by the website. No listener or stored login.
export const version = '0.6.0';
const requireOK = (ok, why) => { if (!ok) throw Error('FCC: '+why); };
const pins = new WeakSet();
const busy = new Set();
const used = new WeakSet();
const stopped = new Set();

export function scope(tab, href) {
  const u = new URL(href);
  requireOK(tab?.id && !u.username && !u.password && (u.protocol==='https:' ||
    (u.protocol==='http:' && u.hostname==='127.0.0.1')), 'invalid tab or origin');
  const pin = Object.freeze({tabId:String(tab.id),href:u.href});
  pins.add(pin);
  return pin;
}

// This function is serialized verbatim. Only JSON data enters the isolated world.
function inPage(plan) {
  const {href, steps, timeout} = plan;
  const since=performance.now();
  const limit=since+timeout;
  const results=[];
  let index=0, changed=false;
  const check=(ok,reason)=>{if(!ok)throw Error(reason)};
  const deny=/password|passcode|captcha|one.time|verification.code|otp\b|payment|checkout|credit.card|security.code|api.key|secret|cookie|log.?in|sign.?in|delete|remove|publish|submit|purchase|send\b|save\b|密码|验证码|登录|支付|提现|付款|下单|提交|发布|删除|保存|发送|转账|授权|密钥|注销|上架|下架|确认订单/i;
  const safe=()=>{
    check(location.href===href && document.readyState!=='loading','navigation');
    check(performance.now()<=limit,'deadline');
    check(!document.querySelector('input[type=password]:not([hidden])') ||
      ![...document.querySelectorAll('input[type=password]')].some(visible),'authentication');
  };
  function visible(e) {
    return e.isConnected && e.getClientRects().length && e.checkVisibility({opacityProperty:true,visibilityProperty:true});
  }
  function find(s) {
    const nodes=[...document.querySelectorAll(s.css)].filter(visible);
    if(s.text!==undefined)return nodes.filter(e=>e.innerText?.trim()===s.text);
    return nodes;
  }
  function protect(e,write) {
    const area=e.closest('button,a,input,textarea,select,[role=button],[role=link],label')||e;
    const meta=[area.getAttribute('aria-label'),area.title,area.name,area.id,area.placeholder,
      area.getAttribute('autocomplete'),area.getAttribute('type'),e.getAttribute('aria-label')];
    if(write)meta.push(area.innerText,area.getAttribute('href'),e.innerText,area.className);
    check(!deny.test(meta.join(' ')) && !e.closest('[inert],[aria-disabled=true],:disabled,[contenteditable=true]'),'restricted control');
    check(!area.matches('input[type=password],input[type=file],input[type=hidden],input[type=submit],button[type=submit],button:not([type])[form]') &&
      !(area.form && area.type==='submit'),'restricted field');
    if(write)check(!area.matches('a[href],[formaction]'),'navigation or submit');
  }
  function get(s) {
    const all=find(s);
    check(all.length===1,'expected one visible match');
    protect(all[0],false);
    return all[0];
  }
  function state(s) {
    if(s.inView){
      const rect=get(s).getBoundingClientRect();
      return rect.top>=0&&rect.left>=0&&rect.bottom<=innerHeight&&rect.right<=innerWidth;
    }
    if(s.count!==undefined)return find(s).length===s.count;
    const nodes=find(s);
    if(nodes.length!==1)return false;
    const e=nodes[0];
    protect(e,false);
    if(s.value!==undefined)return e.value===s.value;
    if(s.src!==undefined)return e.tagName==='IMG'&&e.complete&&e.naturalWidth>0&&e.src===new URL(s.src,href).href;
    if(s.checked!==undefined)return e.checked===s.checked;
    if(s.equals!==undefined)return e.innerText?.trim()===s.equals;
    return true;
  }
  async function wait(s) {
    while(true) {
      safe();
      if(state(s))return;
      await new Promise(resolve=>setTimeout(resolve,20));
    }
  }
  return (async()=>{
    try {
      for(const s of steps){
        safe();
        const t=performance.now();
        let data;
        if(s.op==='wait') await wait(s);
        else if(s.op==='count') data=find(s).length;
        else if(s.op==='assert') check(state(s),'assertion');
        else {
          const e=get(s);
          if(s.op==='read'){
            check(!e.matches('input,textarea,select')&&!e.querySelector('input[type=password]'),'sensitive');
            data=e.innerText.trim().slice(0,500);
          }
          else {
            protect(e,true);
            if(s.pre)check(state(s.pre),'prior mismatch');
            if(s.op==='fill'||s.op==='select'){
              const select=s.op==='select';
              check(select?e.matches('select:not([multiple])'):e.matches('textarea,input[type=text],input:not([type]),input[type=search]'),'field type');
              check(!e.readOnly && e.value===s.before,'field changed');
              if(select)check([...e.options].some(o=>o.value===s.value&&!o.disabled),'option');
              const proto=select?HTMLSelectElement.prototype:(e.tagName==='INPUT'?HTMLInputElement:HTMLTextAreaElement).prototype;
              changed=true;
              Object.getOwnPropertyDescriptor(proto,'value').set.call(e,s.value);
              e.dispatchEvent(new Event('input',{bubbles:true}));
              e.dispatchEvent(new Event('change',{bubbles:true}));
              check(e.isConnected && e.value===s.value,'value not retained');
            } else if(s.op==='hover'){
              changed=true;
              for(const type of ['mouseover','mouseenter','mousemove'])e.dispatchEvent(new MouseEvent(type,{bubbles:type!=='mouseenter',view:window}));
            } else if(s.op==='scroll'){
              changed=true;
              e.scrollIntoView({behavior:'instant',block:'center'});
            } else {
              check(s.op==='click' && e instanceof HTMLElement,'invalid click');
              check(!state(s.post),'already at target');
              changed=true;
              e.click();
            }
            if(s.post)await wait(s.post);
          }
        }
        safe();
        results.push({op:s.op,ms:Math.round((performance.now()-t)*100)/100,...(data===undefined?{}:{data})});
        index++;
      }
      return {ok:true,completed:index,results};
    } catch(e) {
      return {ok:false,completed:index,mayHaveChanged:changed,reason:e.name==='Error'?e.message.slice(0,64):'invalid selector or page'};
    }
  })();
}

function validate(steps,allowChanges){
  requireOK(Array.isArray(steps)&&steps.length>=1&&steps.length<=32,'batch size');
  const string=x=>typeof x==='string'&&x.length<=512&&!/[\x00-\x08]/.test(x);
  function target(t){
    requireOK(t && string(t.css)&&t.css.trim()&&!/[\[\s](?:value|nonce|password|token|srcdoc|data-secret)\s*[*|^$~]?=/i.test(t.css),'selector');
    for(const k of ['text','equals','before','value','src'])if(k in t)requireOK(string(t[k]),'invalid text');
    if('count' in t)requireOK(Number.isInteger(t.count)&&t.count>=0,'count');
    if('checked' in t)requireOK(typeof t.checked==='boolean','checked');
  }
  for(const s of steps){
    target(s);
    requireOK(['read','count','assert','wait','click','fill','select','hover','scroll'].includes(s.op),'unknown operation');
    if(s.pre)target(s.pre);
    if(s.post)target(s.post);
    if(!['read','count','assert','wait'].includes(s.op))requireOK(allowChanges===true,'explicit action scope required');
    if(['click','hover','scroll'].includes(s.op))requireOK(s.post,'expected result required');
    if(s.op==='scroll')requireOK(s.post.inView===true,'check scroll destination');
    if(['fill','select'].includes(s.op))requireOK(string(s.before)&&string(s.value),'before/value required');
  }
}
export async function run(tab,pin,steps,{allowChanges=false,timeout=4500}={}){
  requireOK(pins.has(pin)&&String(tab.id)===pin.tabId,'unbound tab');
  requireOK(!busy.has(tab.id)&&!stopped.has(pin)&&!used.has(steps),'busy, stopped or already used');
  requireOK(Number.isInteger(timeout)&&timeout>=100&&timeout<=15000,'timeout');
  const clean=JSON.parse(JSON.stringify(steps));
  validate(clean,allowChanges);
  used.add(steps);
  busy.add(tab.id);
  const start=performance.now();
  try{
    requireOK(await tab.url()===pin.href,'page changed');
    const cdp=await tab.capabilities.get('cdp');
    const {frameTree}=await cdp.send('Page.getFrameTree',{});
    const {executionContextId}=await cdp.send('Page.createIsolatedWorld',{frameId:frameTree.frame.id,worldName:'FCC v0.6'});
    const plan=JSON.stringify({href:pin.href,steps:clean,timeout});
    const reply=await cdp.send('Runtime.evaluate',{expression:'('+inPage.toString()+')('+plan+')',
      contextId:executionContextId,awaitPromise:true,returnByValue:true},{timeoutMs:timeout+3000});
    const result=reply.result?.value;
    requireOK(!reply.exceptionDetails&&result?.ok&&result.completed===clean.length,
      'stop at '+(result?.completed??'unknown')+' '+(result?.reason??'unverified'));
    requireOK(await tab.url()===pin.href,'page changed');
    return {...result,version,route:'existing-chrome',ms:Math.round((performance.now()-start)*100)/100};
  } catch(e) {
    stopped.add(pin);
    throw Error((e.message?.startsWith('FCC:')?e.message:'FCC: transport unavailable or interrupted')+'; inspect before continuing; never replay');
  } finally {busy.delete(tab.id)}
}
// Use the host's normal locator boundary for cross-origin frames. Never evaluate
// code inside a child origin through the debugger or reach through contentWindow.
async function frameTarget(tab, frame) {
  const origin = new URL(frame.origin);
  requireOK(origin.origin===frame.origin && origin.protocol==='https:' &&
    typeof frame.css==='string' && frame.css.length<513,'invalid frame');
  const outer=tab.playwright.locator(frame.css);
  const src=await outer.evaluate(e=>e.tagName==='IFRAME' && e.getBoundingClientRect().width>0 ?
    new URL(e.src).origin+new URL(e.src).pathname : '');
  requireOK(src===origin.origin+frame.path,'wrong frame');
  return tab.playwright.frameLocator(frame.css);
}

async function hostAction(tab,pin,fn) {
  requireOK(pins.has(pin)&&String(tab.id)===pin.tabId&&!busy.has(tab.id)&&!stopped.has(pin),'check binding');
  busy.add(tab.id);
  const start=performance.now();
  try {
    requireOK(await tab.url()===pin.href,'page changed');
    await fn();
    requireOK(await tab.url()===pin.href,'navigation');
    return {version,ok:true,route:'existing-chrome-locator',ms:Math.round((performance.now()-start)*100)/100};
  } catch(e) {
    stopped.add(pin);
    throw Error((e.message?.startsWith('FCC:')?e.message:'FCC: host action unverified')+'; inspect state, do not replay');
  } finally {busy.delete(tab.id)}
}

// Match an exact visible image from an already authorized picker, including
// when several other thumbnails have the same label. Verify in the parent.
export async function pick(tab,pin,{frame,css,src,after,allowChanges=false}) {
  requireOK(allowChanges===true && typeof css==='string' && css.length<=512 && /(?:^|[ >])img$/.test(css) && !/[,\\]|>>/.test(css) &&
    typeof src==='string' && /^https:\/\//.test(src) && !/["\\\r\n]/.test(src) &&
    typeof after?.css==='string' && after.css.length<=512 && typeof after.src==='string','picker scope');
  return hostAction(tab,pin,async()=>{
    const parent=tab.playwright.locator(after.css);
    requireOK(await parent.getAttribute('src')===after.before,'prior image changed');
    const root=await frameTarget(tab,frame);
    const needle=src.replace(/([\\"])/g,'\\$1');
    const image=root.locator(css+'[src="'+needle+'"]');
    const valid=await image.evaluate(e=>e.tagName==='IMG'&&e.isConnected&&e.complete&&e.naturalWidth>0&&
      !!e.getClientRects().length&&!!e.closest('label')?.querySelector('input[type=checkbox]:not(:disabled)')&&
      !e.closest('a,button,[role=button]'));
    requireOK(valid,'unavailable image');
    await image.click({timeoutMs:3000});
    if(after.keepOpen===true){
      await root.locator('label:has(img[src="'+src+'"]) input[type=checkbox]:checked').waitFor({state:'attached',timeoutMs:3000});
    } else await tab.playwright.locator(frame.css).waitFor({state:'hidden',timeoutMs:3500});
    const actual=await parent.evaluate(e=>e.complete && e.naturalWidth>0 ? e.src : null);
    requireOK(actual && actual===new URL(after.src,pin.href).href,'unexpected selection');
  });
}

// Browser-only movement and left click for controls which require hit testing.
// No OS driver, window activation, clipboard or desktop input.
export async function point(tab,pin,{css,op,post,allowChanges=false}) {
  requireOK(allowChanges===true && ['hover','click'].includes(op) && post && Object.keys(post).length===1 && typeof post.css==='string','point scope');
  validate([{op,css,post}],true);
  return hostAction(tab,pin,async()=>{
    const target=tab.playwright.locator(css);
    const xy=await target.evaluate(e=>{
      const a=e.closest('button,a,input,textarea,select,[role=button],label')||e;
      const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
      if (!e.contains(document.elementFromPoint(x,y)) ||
          a.matches('a,input,textarea,select,[formaction],:disabled,[aria-disabled=true]') ||
          a.form && a.type==='submit' ||
          /登录|支付|密码|验证|付款|提交|发布|删除|保存|发送|授权|上架|下架|下单|转账|提现|submit|save|publish|delete|send|login|password|payment/i.test(
            [a.innerText,a.title,a.getAttribute('aria-label'),a.id,a.className].join(' ')))return null;
      return [Math.floor(x),Math.floor(y)];
    });
    requireOK(xy,'obscured or restricted');
    const l=tab.playwright.locator(post.css);
    requireOK(!await l.isVisible(),'already shown');
    requireOK(await tab.url()===pin.href,'navigation');
    if(op==='hover')await tab.move(xy);
    else await target.click({timeoutMs:4000});
    await l.waitFor({state:'visible',timeoutMs:3500});
  });
}

// Explicit user-approved files only. The existing browser chooser never opens
// a desktop dialog. Selection may start an upload; never retry after an error.
export async function upload(tab,pin,{button,files,after,approved=false,frame}) {
  requireOK(approved===true && typeof button==='string' && button.length<=512 &&
    typeof after==='string' && after.length<=512 && Array.isArray(files) &&
    files.length>=1 && files.length<=20 && files.every(f=>typeof f==='string' &&
      /^[A-Za-z]:\\[^:*?"<>|\x00-\x1f]+?\.(png|jpe?g|webp|gif|pdf|csv|xlsx|mp4)$/i.test(f) &&
      !f.split('\\').includes('..')), 'explicit upload scope');
  const names=[...files];
  return hostAction(tab,pin,async()=>{
    const root=frame?await frameTarget(tab,frame):tab.playwright;
    const trigger=root.locator(button),done=root.locator(after);
    requireOK(await trigger.evaluate(e=>e.matches('button:not(:disabled),[role=button]') &&
      !(e.form&&e.type==='submit') && /^(本地上传|上传图片|选择文件|上传文件|upload|choose files?|select files?)$/i.test(e.innerText.trim())),'upload control');
    requireOK(!await done.isVisible(),'already complete');
    const pending=tab.playwright.waitForEvent('filechooser',{timeoutMs:5000});
    const [chooser]=await Promise.all([pending,trigger.click({timeoutMs:3500})]);
    requireOK(names.length===1 || await chooser.isMultiple(),'single file only');
    requireOK(await tab.url()===pin.href,'navigation');
    if(frame)await frameTarget(tab,frame);
    await chooser.setFiles(names);
    await done.waitFor({state:'visible',timeoutMs:15000});
  });
}
