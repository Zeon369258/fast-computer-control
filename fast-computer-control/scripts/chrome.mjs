// SPDX-License-Identifier: GPL-3.0-only
// Fast Computer Control | Copyright (C) 2026 Zeon369258
// https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
// Loaded in the browser host, never by the website. No listener or stored login.
export const version = '0.7.0';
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
      await new Promise(resolve=>{
        const done=()=>{observer.disconnect();clearTimeout(timer);resolve()};
        const observer=new MutationObserver(done);
        const timer=setTimeout(done,40);
        observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,characterData:true});
      });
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
            } else if(s.op==='dismiss'){
              const r=e.getBoundingClientRect(),x=Math.floor(r.x+r.width/2),y=Math.floor(r.y+r.height/2);
              const interactive='a,button,input,textarea,select,label,[role=button],[role=link],[contenteditable],[onclick],[tabindex]';
              check(e.matches('div,span,h1,h2,h3,h4,p')&&!e.closest(interactive)&&!e.querySelector(interactive)&&
                e.contains(document.elementFromPoint(x,y))&&!state(s.post),'neutral anchor');
              changed=true;
              for(const type of ['mousedown','mouseup','click']){
                if(!e.isConnected||state(s.post))break;
                e.dispatchEvent(new MouseEvent(type,{view:window,clientX:x,clientY:y,bubbles:true,cancelable:true,buttons:type==='mousedown'?1:0}));
              }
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
    requireOK(['read','count','assert','wait','click','fill','select','hover','scroll','dismiss'].includes(s.op),'unknown operation');
    if(s.pre)target(s.pre);
    if(s.post)target(s.post);
    if(!['read','count','assert','wait'].includes(s.op))requireOK(allowChanges===true,'explicit action scope required');
    if(['click','hover','scroll','dismiss'].includes(s.op))requireOK(s.post,'expected result required');
    if(s.op==='dismiss')requireOK(s.text?.trim()&&s.post.count===0&&s.post.css.endsWith('iframe')&&s.pre?.css===s.post.css&&s.pre.count===1,'dismiss target');
    if(s.op==='scroll')requireOK(s.post.inView===true,'check scroll destination');
    if(['fill','select'].includes(s.op))requireOK(string(s.before)&&string(s.value),'before/value required');
  }
}
export async function run(...args){return withTab(args[0]?.id,()=>locked_run(...args))}
async function locked_run(tab,pin,steps,{allowChanges=false,timeout=4500}={}){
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
  const src=await outer.evaluate(e=>e.tagName==='IFRAME' && innerWidth>=e.clientWidth&&innerHeight>=e.clientHeight&&e.getBoundingClientRect().width>0 ?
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
    const details=await fn();
    requireOK(await tab.url()===pin.href,'navigation');
    return {version,ok:true,route:'existing-chrome-locator',...details,ms:Math.round((performance.now()-start)*100)/100};
  } catch(e) {
    stopped.add(pin);
    throw Error((e.message?.startsWith('FCC:')?e.message:'FCC: host action unverified')+'; inspect state, do not replay');
  } finally {busy.delete(tab.id)}
}

// Match an exact visible image from an already authorized picker, including
// when several other thumbnails have the same label. Verify in the parent.
export async function pick(...args){return withTab(args[0]?.id,()=>locked_pick(...args))}
async function locked_pick(tab,pin,{frame,css,src,after,allowChanges=false,position=undefined}) {
  requireOK(allowChanges===true && typeof css==='string' && css.length<=512 && /(?:^|[ >])img$/.test(css) && !/[,\\]|>>/.test(css) &&
    typeof src==='string' && /^https:\/\//.test(src) && !/["\\\r\n]/.test(src) &&
    typeof after?.css==='string' && after.css.length<=512 && typeof after.src==='string','picker scope');
  return hostAction(tab,pin,async()=>{
    const t=performance.now();
    const times={};
    let render,memory,method;
    try{
      try{
        if(position===undefined&&after.keepOpen===true&&typeof tab.capabilities?.get==='function'){
          // Keep compositor ticks active only during the verified selection.
          // No frame listeners, acknowledgements, pixel reads, storage or uploads.
          const cdp=await tab.capabilities.get('cdp');
          await cdp.send('Page.startScreencast',{format:'jpeg',maxWidth:1,maxHeight:1,everyNthFrame:1000000,quality:0});
          render=cdp;
          times.wake=performance.now()-t;
        }
        const start=performance.now();
        const parent=tab.playwright.locator(after.css);
        requireOK(await parent.getAttribute('src')===after.before,'prior image changed');
        const root=await frameTarget(tab,frame);
        const needle=src.replace(/([\\"])/g,'\\$1');
        const image=root.locator(css+'[src="'+needle+'"]');

        const inspect=()=>image.evaluateAll(es=>{
          if(es.length!==1)return null;
          const e=es[0];
          const r=e.getBoundingClientRect(),l=e.closest('label');
          if(e.tagName!=='IMG'||!e.complete||!e.naturalWidth||!e.isConnected||r.width<2||r.height<2||
            !l?.querySelector('input[type=checkbox]:not(:disabled):not(:checked)')||
            l.querySelectorAll('input').length!==1||l.querySelectorAll('img').length!==1||
            e.closest('a,button,[role=button]'))return null;
          const x=r.x+r.width/2,y=r.y+r.height/2;
          const info={x,y,w:innerWidth,h:innerHeight};
          if(y>innerHeight&&y<7900&&x>0&&x<innerWidth){
            for(let p=e.parentElement;p;p=p.parentElement){
              if(!/^(auto|scroll)$/.test(getComputedStyle(p).overflowY)||p.scrollHeight<=p.clientHeight)continue;
              const b=p.getBoundingClientRect(),cy=b.top+p.clientHeight/2;
              if(y>b.bottom&&cy>0&&cy<innerHeight&&p.contains(document.elementFromPoint(x,cy))){
                info.cy=cy;
              }
              break;
            }
          }
          return info;
        });
        let info=await inspect();
        while(render&&info&&!info.cy&&info.y>info.h&&performance.now()-start<350){
          info=await inspect();
        }
        requireOK(info,'unavailable image');
        const a=performance.now();
        times.target=a-start;
        const candidates=[];
        if(render&&info.cy){
          candidates.push('renderWheel');
        }else if((position===undefined||position==='expand')&&after.keepOpen===true&&info.y>info.h&&info.y<7900&&info.x>0&&info.x<info.w&&
            typeof tab.capabilities?.get==='function'&&await readyFrame(tab,frame)&&await rendering(tab)){candidates.push('expand')}
        async function rendering(tab){
          const cdp=await tab.capabilities.get('cdp');
          const reply=await cdp.send('Runtime.evaluate',{expression:'document.visibilityState',returnByValue:true});
          return reply.result?.value==='visible';
        }
        async function readyFrame(tab,frame){
          const check=()=>tab.playwright.locator(frame.css).evaluate(e=>{
              const r=e.getBoundingClientRect();
              return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&
                !e.style.transform&&e.style.height===r.height+'px'&&getComputedStyle(e).transform==='none'&&
                document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e;
            });
          while(!await check())if(performance.now()-a>1000)return false;
          return true;
        }
        if(position===true)candidates.push('wheel');
        if(!candidates.length||position===true)candidates.push('locator');
        const page=new URL(pin.href);
        memory=routeHistory(['picker20',page.origin,page.pathname,frame.origin,frame.path,frame.css,css,
          after.css,!!after.keepOpen,info.w,info.h,info.y>info.h,position],candidates);
        method=memory.choice;
        requireOK(method,'no verified route, inspect picker');
        const action=performance.now();
        times.plan=action-a;
        if(method==='renderWheel')await renderWheel(tab,pin,frame,image,info,render,times);
        else if(method==='expand')await anchoredClick(tab,pin,frame,image,info,times);
        else if(method==='wheel'){
          const xy=await imagePoint(tab,pin,frame,image);
          requireOK(xy,'wheel target changed');
          await tab.click(xy);
        }else await image.click({timeoutMs:8000});
        const b=performance.now();
        times.click=b-action;
        if(after.keepOpen===true){
          const until=b+3000;
          while(!await image.evaluateAll(es=>es.length===1&&!!es[0].closest('label')?.querySelector('input[type=checkbox]:checked'))){
            requireOK(performance.now()<until,'check timeout');
            await new Promise(resolve=>setTimeout(resolve,20));
          }
        }else await tab.playwright.locator(frame.css).waitFor({state:'hidden',timeoutMs:3500});
        const c=performance.now();
        times.checked=c-b;
        const actual=await parent.evaluate(e=>e.complete&&e.naturalWidth>0?e.src:null);
        requireOK(actual&&actual===new URL(after.src,pin.href).href&&await tab.url()===pin.href,'unexpected selection');
        times.parent=performance.now()-c;
      }finally{
        if(render){
          const stop=performance.now();
          await render.send('Page.stopScreencast',{});
          times.stop=performance.now()-stop;
        }
      }
    }catch(error){
      if(method)memory.record(method,performance.now()-t,false);
      throw error;
    }
    const saved=memory.record(method,performance.now()-t,true);
    return {stages:{method,known:memory.known,saved,...times}};
  });
}

// Browser-only movement and left click for controls which require hit testing.
// No OS driver, window activation, clipboard or desktop input.
export async function point(...args){return withTab(args[0]?.id,()=>locked_point(...args))}
async function locked_point(tab,pin,{css,op,post,allowChanges=false}) {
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
export async function upload(...args){return withTab(args[0]?.id,()=>locked_upload(...args))}
async function locked_upload(tab,pin,{button,files,after,approved=false,frame}) {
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

// A visible non-interactive anchor closes the already verified picker.
// Recompute after every layout shift. Never click through an overlay.
export async function dismiss(...args){return withTab(args[0]?.id,()=>locked_dismiss(...args))}
async function locked_dismiss(tab,pin,{anchor,frame,allowChanges=false}){
  requireOK(allowChanges===true && anchor?.text?.trim() && typeof anchor.css==='string','dismiss scope');
  return hostAction(tab,pin,async()=>{
    await frameTarget(tab,frame);
    const el=tab.playwright.locator(anchor.css).filter({hasText:anchor.text.split('\n')[0]});
    const xy=await el.evaluate((e,text)=>{
      const interactive='a,button,input,textarea,select,label,[role=button],[role=link],[contenteditable],[onclick],[tabindex]';
      const r=e.getBoundingClientRect(),x=Math.floor(r.x+r.width/2),y=Math.floor(r.y+r.height/2);
      if(!e.matches('div,span,h1,h2,h3,h4,p')||e.innerText.trim()!==text||
         e.closest(interactive)||e.querySelector(interactive)||!e.contains(document.elementFromPoint(x,y))||
         /保存|提交|付款|删除|授权|发布|确认|购买|save|submit|delete|buy|pay|confirm/i.test(text))return null;
      return [x,y];
    },anchor.text);
    requireOK(xy && await tab.url()===pin.href,'anchor moved');
    await tab.click(xy);
    await tab.playwright.locator(frame.css).waitFor({state:'hidden',timeoutMs:4500});
  });
}

export {workflow} from './workflow.mjs';
// Position an offscreen thumbnail with one browser wheel event. Both the
// frame and the thumbnail must pass hit testing before any click.
async function imagePoint(tab,pin,frame,image) {
  const outer=tab.playwright.locator(frame.css);
  const rect=async()=>outer.evaluate(e=>{
    const r=e.getBoundingClientRect();
    if(r.width!==e.clientWidth||r.height!==e.clientHeight||r.top<0||r.left<0||
        r.right>innerWidth||r.bottom>innerHeight)return null;
    return [r.left,r.top,r.width,r.height];
  });
  const box=await rect();
  if(!box)return null;
  const geometry=()=>image.evaluate(e=>{
    const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;
    if(!e.complete||!e.naturalWidth||!e.closest('label')?.querySelector('input[type=checkbox]:not(:disabled):not(:checked)')||
       e.closest('a,button,[role=button]'))return null;
    if(e.contains(document.elementFromPoint(x,y)))return [x,y,0,innerWidth,innerHeight];
    for(let p=e.parentElement;p;p=p.parentElement){
      if(!/^(auto|scroll)$/.test(getComputedStyle(p).overflowY)||p.scrollHeight<=p.clientHeight)continue;
      const b=p.getBoundingClientRect(),cy=b.y+p.clientHeight/2;
      if((y<b.top||y>b.bottom)&&p.contains(document.elementFromPoint(x,cy)))
        return [x,cy,Math.round(y-cy),innerWidth,innerHeight];
      break;
    }
    return null;
  });
  let g=await geometry();
  const target=async v=>{
    if(!v||v[3]!==box[2]||v[4]!==box[3])return null;
    const xy=[Math.floor(box[0]+v[0]),Math.floor(box[1]+v[1])];
    return await outer.evaluate((e,[x,y,l,t])=>{
      const r=e.getBoundingClientRect();
      return r.left===l&&r.top===t&&document.elementFromPoint(x,y)===e;
    },[...xy,box[0],box[1]])?xy:null;
  };
  let xy=await target(g);
  if(!xy)return null;
  if(g[2]){
    const cdp=await tab.capabilities.get('cdp');
    requireOK(await tab.url()===pin.href,'navigation');
    await cdp.send('Input.dispatchMouseEvent',{type:'mouseWheel',x:xy[0],y:xy[1],deltaX:0,deltaY:g[2]});
    let previous=null;
    const deadline=performance.now()+3500;
    for(;;){
      g=await geometry();
      if(g&&g[2]===0&&previous&&previous[0]===g[0]&&previous[1]===g[1])break;
      previous=g;
      requireOK(performance.now()<deadline,'scroll not settled');
      await new Promise(resolve=>setTimeout(resolve,50));
    }
    xy=await target(g);
  }
  await frameTarget(tab,frame);
  if(!xy||await tab.url()!==pin.href)return null;
  const last=await geometry();
  return last&&last[2]===0&&last[0]===g[0]&&last[1]===g[1]?xy:null;
}

// One workflow per authorized document and picker layout. Never cache item data.
import {workflow as createWorkflow} from './workflow.mjs';
export function pickerWorkflow(tab,pin,{guard,frame,anchor,open,group,position=undefined,budget=10000}){
  requireOK(pins.has(pin)&&pin.tabId===String(tab.id)&&typeof guard==='function'&&
    typeof group==='string'&&group.length<=512&&typeof open==='function','picker workflow');
  const unchanged=async x=>{
    const urls=await tab.playwright.locator(group).evaluateAll(es=>es.map(e=>e.complete&&e.naturalWidth>0?e.src:null));
    return urls.length===x.expected.length&&urls.every((s,i)=>s&&s===x.expected[i]);
  };
  const sameFrame=async()=>tab.playwright.locator(frame.css).isVisible();
  const choose=fast=>x=>pick(tab,pin,{...x.selection,frame,position:fast,allowChanges:true});
  return createWorkflow({scope:pin,budget,guard:async(x,permit)=>!stopped.has(pin)&&
    await tab.url()===pin.href&&await guard(x,permit)===true,steps:[
    {name:'open',routes:{cdp:async x=>{
      requireOK(x.selection?.allowChanges===true&&x.selection.after.keepOpen===true&&
        x.expected.length>0&&await unchanged({expected:x.before})&&!await sameFrame(),'prior state');
      return run(tab,pin,open(x),{allowChanges:true});
    }},verify:async r=>r.ok&&await sameFrame()},
    {name:'load',routes:{playwright:async x=>{
      await frameTarget(tab,frame);
      const {src,css}=x.selection;
      requireOK(typeof src==='string'&&!/["\\\r\n]/.test(src)&&typeof css==='string','asset');
      await tab.playwright.frameLocator(frame.css).locator(css+'[src="'+src+'"]').waitFor({state:'attached',timeoutMs:7000});
      return true;
    }},verify:v=>v===true},
    {name:'pick',routes:{playwright:choose(position)},
      verify:r=>r.ok===true},
    {name:'dismiss',routes:{cdp:async()=>{
      await frameTarget(tab,frame);
      return run(tab,pin,[{op:'dismiss',css:anchor.css,text:anchor.text,pre:{css:frame.css,count:1},post:{css:frame.css,count:0}}],{allowChanges:true});
    }},
      verify:async r=>r.ok&&!await sameFrame()},
    {name:'verify',routes:{playwright:unchanged},verify:r=>r===true}
  ]});
}

import {history as routeHistory} from './history.mjs';

// Only resize the enclosing frame, never read a child origin via CDP.
async function frameLayout(tab,pin,frame,metrics){
  const cdp=await tab.capabilities.get('cdp');
  const {frameTree}=await cdp.send('Page.getFrameTree',{});
  const {executionContextId:contextId}=await cdp.send('Page.createIsolatedWorld',{frameId:frameTree.frame.id,worldName:'FCC 0.7.0 picker'});
  const invoke=async(fn,args)=>{
    const r=await cdp.send('Runtime.evaluate',{contextId,returnByValue:true,
      awaitPromise:true,expression:'('+fn.toString()+')('+JSON.stringify(args)+')'});
    requireOK(!r.exceptionDetails&&r.result?.value,'layout changed');
    return r.result.value;
  };
  const layout=await invoke(async({frame,href,metrics:m})=>{
    if(location.href!==href||window.restorePicker||document.hidden)return false;
    const es=document.querySelectorAll(frame.css),e=es[0];
    if(es.length!==1||e.tagName!=='IFRAME'||new URL(e.src).origin+new URL(e.src).pathname!==frame.origin+frame.path)return false;
    const r=e.getBoundingClientRect();
    if(r.width!==m.w||r.height!==m.h||r.top<0||r.left<0||r.bottom>innerHeight||r.right>innerWidth||
      getComputedStyle(e).transform!=='none'||e.style.transform||e.style.height!==r.height+'px'||
      e.style.getPropertyPriority('height')||document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)!==e)return false;
    const height=e.style.height,larger=Math.ceil(m.y+Math.max(288,r.height/2))+'px';
    const transform='translateY('+Math.round(r.height/2-m.y)+'px)';
    const restore=()=>{
      clearTimeout(timer);
      delete window.restorePicker;
      if(e.style.transform===transform)e.style.removeProperty('transform');
      if(e.style.height===larger)e.style.height=height;
      return e.isConnected&&e.style.height===height&&!e.style.transform&&e.getBoundingClientRect().height===r.height;
    };
    const timer=setTimeout(restore,10000);
    window.restorePicker=restore;
    e.style.height=larger;
    e.style.transform=transform;
    const b=e.getBoundingClientRect();
    const x=Math.floor(b.left+m.x),y=Math.floor(b.top+m.y);
    if(b.height!==parseInt(larger)||document.elementFromPoint(x,y)!==e){
      restore();return false;
    }
    return {x,y,h:b.height};
  },{frame,href:pin.href,metrics});
  const point=()=>invoke(({frame,href,metrics:m,h})=>{
    const es=document.querySelectorAll(frame.css),e=es[0];
    if(!window.restorePicker||document.hidden||es.length!==1||location.href!==href||
      new URL(e.src).origin+new URL(e.src).pathname!==frame.origin+frame.path)return false;
    const r=e.getBoundingClientRect(),x=Math.floor(r.left+m.x),y=Math.floor(r.top+m.y);
    if(r.height!==h||r.width!==m.w||document.elementFromPoint(x,y)!==e)return false;
    return [x,y];
  },{frame,href:pin.href,metrics,h:layout.h});
  return {layout,cdp,point,restore:()=>invoke(()=>window.restorePicker?.(),{})};
}
async function anchoredClick(tab,pin,frame,image,metrics,times){
  const start=performance.now();
  const {layout,cdp,point,restore}=await frameLayout(tab,pin,frame,metrics);
  try{
    const {h}=layout;
    const ready=performance.now();
    const checkSpot=()=>image.evaluateAll((es,m)=>{
      if(es.length!==1)return false;
      const e=es[0];
      const r=e.getBoundingClientRect(),l=e.closest('label');
      return innerHeight===m.h&&innerWidth===m.w&&e.complete&&e.naturalWidth>0&&
        Math.abs(r.left+r.width/2-m.x)<1&&Math.abs(r.top+r.height/2-m.y)<1&&
        e.contains(document.elementFromPoint(m.x,m.y))&&l?.querySelectorAll('input').length===1&&
        !!l.querySelector('input[type=checkbox]:not(:disabled):not(:checked)')&&!e.closest('a,button,[role=button]');
    },{...metrics,h});
    let valid=await checkSpot();
    while(!valid){
      requireOK(performance.now()-ready<700,'child alignment');
      valid=await checkSpot();
    }
    const [x,y]=await point();
    requireOK(await checkSpot(),'target moved');
    const confirmed=await point();
    requireOK(confirmed[0]===x&&confirmed[1]===y,'moving overlay');
    const hit=performance.now();
    const send=(type,buttons)=>cdp.send('Input.dispatchMouseEvent',{type,x,y,button:'left',buttons,clickCount:1},{timeoutMs:3000});
    await send('mousePressed',1);
    const down=performance.now();
    await send('mouseReleased',0);
    const up=performance.now();
    const end=up+2000;
    while(!await image.evaluateAll(es=>es.length===1&&!!es[0].closest('label')?.querySelector('input[type=checkbox]:checked'))){
      await new Promise(resolve=>setTimeout(resolve,20));
      requireOK(performance.now()<end,'image selection not confirmed');
    }
    times.selection=performance.now()-up;
    Object.assign(times,{layout:ready-start,hit:hit-ready,down:down-hit,up:up-down});
  }finally{
    const t=performance.now();
    await restore();
    times.restore=performance.now()-t;
  }
}

// The child is cross-origin. Use the host's read-only locators for all its
// geometry. Scope every browser event to the same verified frame and tab.
async function renderWheel(tab,pin,frame,image,info,cdp,times){
  const outer=tab.playwright.locator(frame.css);
  const spot=(x,y)=>outer.evaluate((e,m)=>{
    const b=e.getBoundingClientRect();
    if(location.href!==m.href||e.tagName!=='IFRAME'||new URL(e.src).origin+new URL(e.src).pathname!==m.path||
       b.width!==m.w||b.height!==m.h||e.clientWidth!==m.w||e.clientHeight!==m.h||
       b.top<0||b.left<0||b.right>innerWidth||b.bottom>innerHeight||getComputedStyle(e).transform!=='none')return null;
    const x=Math.floor(b.x+m.x),y=Math.floor(b.y+m.y);
    return document.elementFromPoint(x,y)===e?[x,y]:null;
  },{href:pin.href,path:frame.origin+frame.path,w:info.w,h:info.h,x,y});
  const start=performance.now();
  let initial=await spot(info.x,info.cy);
  while(!initial){
    requireOK(performance.now()-start<1000,'frame not ready');
    initial=await spot(info.x,info.cy);
  }
  const wheel=performance.now();
  await cdp.send('Input.dispatchMouseEvent',{type:'mouseWheel',x:initial[0],y:initial[1],
    deltaX:0,deltaY:Math.round(info.y-info.cy)});
  const sent=performance.now();
  const read=()=>image.evaluateAll((es,m)=>{
    if(es.length!==1||innerWidth!==m.w||innerHeight!==m.h)return null;
    const e=es[0],r=e.getBoundingClientRect(),l=e.closest('label');
    if(!e.isConnected||!e.complete||!e.naturalWidth||r.width<2||r.height<2||
      !l?.querySelector('input[type=checkbox]:not(:disabled):not(:checked)')||
      l.querySelectorAll('img').length!==1||l.querySelectorAll('input').length!==1||
      e.closest('a,button,[role=button]'))return null;
    const x=r.left+r.width/2,y=r.top+r.height/2;
    return e.contains(document.elementFromPoint(x,y))?[x,y]:[];
  },info);
  let previous,point;
  do{
    previous=point;
    point=await read();
    requireOK(point&&performance.now()-sent<3000,'thumbnail unavailable');
  }while(!point.length||point[0]!==previous?.[0]||point[1]!==previous?.[1]);
  const settled=performance.now();
  const xy=await spot(...point);
  requireOK(xy&&await tab.url()===pin.href,'wheel target changed');
  const [x,y]=xy;
  const send=(type,buttons)=>cdp.send('Input.dispatchMouseEvent',{type,x,y,button:'left',buttons,clickCount:1},{timeoutMs:3000});
  const hit=performance.now();
  await send('mousePressed',1);
  const down=performance.now();
  await send('mouseReleased',0);
  Object.assign(times,{frame:wheel-start,wheel:sent-wheel,settle:settled-sent,hit:hit-settled,
    down:down-hit,up:performance.now()-down});
}
import {collect} from './reports.mjs';
export async function readPages(...args){return withTab(args[0]?.id,()=>locked_readPages(...args))}
async function locked_readPages(tab,pin,options){
  requireOK(pins.has(pin)&&String(tab.id)===pin.tabId&&!busy.has(tab.id)&&!stopped.has(pin),'check binding');
  busy.add(tab.id);
  try {
    return await collect({...options,check:async()=>String(tab.id)===pin.tabId&&
      await tab.url()===pin.href&&await options.guard()===true});
  }catch(e){stopped.add(pin);throw e}
  finally{busy.delete(tab.id)}
}

import {withTab} from './control.mjs';

import {identifySite,readSite as readSiteRows} from './sites.mjs';
const boundSites=new WeakMap();
export async function siteScope(tab,app){
  const href=await tab.url();
  const id=identifySite(app,href);
  const pin=scope(tab,href);
  boundSites.set(pin,id);
  return pin;
}
export async function readSite(tab,pin,options){
  return withTab(tab.id,async()=>{
    requireOK(boundSites.has(pin)&&!stopped.has(pin)&&!busy.has(tab.id)&&
      boundSites.get(pin)===identifySite(options.app,pin.href),'site binding');
    busy.add(tab.id);
    try{return await readSiteRows(tab,pin,options)}
    catch(e){stopped.add(pin);throw e}
    finally{busy.delete(tab.id)}
  });
}
