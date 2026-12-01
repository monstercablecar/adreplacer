'use strict';
if (typeof importScripts === 'function') importScripts('sites.js','input.js');
const api = globalThis.browser || chrome;
const BASE = 'http://127.0.0.1:38765';
const sessions = new Map();
const queues = new Map();
let config, initializing;
async function request(path,body,token) {
  const response=await fetch(BASE+path,{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+(token||'')},body:JSON.stringify(body),signal:AbortSignal.timeout(1800),cache:'no-store',credentials:'omit'});
  if(!response.ok)throw new Error(response.status===403?'Connect the companion using desktop Setup.':'Desktop session expired or unavailable.');
  return response.json();
}
function extensionOrigin(){return api.runtime.getURL('').split('/').slice(0,3).join('/');}
async function settings() {
  if(config)return config;
  if(initializing)return initializing;
  initializing=(async()=>{
    const result=await api.storage.local.get(['token','client','enabled','sites']);
    if(!result.client){result.client=crypto.randomUUID();await api.storage.local.set({client:result.client});}
    if(!result.token){
      let seed;
      try{const response=await fetch(api.runtime.getURL('local-pairing.json'));if(response.ok)seed=await response.json();}catch{}
      if(typeof seed?.token==='string'&&seed.token.length>=32&&seed.token.length<=128){
        await request('/pair',{origin:extensionOrigin()},seed.token);
        result.token=seed.token;await api.storage.local.set({token:seed.token});
      }
    }
    config=result;return result;
  })();
  try{return await initializing;}finally{initializing=null;}
}
api.storage.onChanged.addListener(()=>{config=null;});
async function post(path,body,token){return request(path,body,token||(await settings()).token);}
function supported(url) { return !!AdreplacerSites.siteFor(url); }
async function foreground(tabId) {
  const tab = await api.tabs.get(tabId);
  const win = await api.windows.get(tab.windowId);
  const c=await settings(),site=AdreplacerSites.siteFor(tab.url);
  const allowed=c.sites?.[site]!==false;
  return tab.active && win.focused && !!site && allowed && c.enabled!==false;
}
function youtubeWatch(url){
  try{const u=new URL(url);return u.origin==='https://www.youtube.com' && u.pathname==='/watch' && !!u.searchParams.get('v');}catch{return false;}
}
async function authorizeInput(context){
  const {tabId,session:s}=context;
  const same=()=>{if(sessions.get(tabId)!==s || s.document!==context.document || s.browserDocument!==context.browserDocument)throw Error('Skip document/session expired');};
  same();
  const tab=await api.tabs.get(tabId);same();
  if(!youtubeWatch(tab.url) || tab.url!==context.url || tab.pendingUrl || !tab.active)throw Error('Skip tab navigated or is inactive');
  const win=await api.windows.get(tab.windowId);same();
  if(!win.focused)throw Error('Skip window lost focus');
  const c=await settings();same();
  if(c.enabled===false || c.sites?.youtube===false || !c.token)throw Error('Skip disabled');
  const state=await post('/beat',{lease:s.lease,ready_film:Date.now()-s.ready<1200?s.film:null});same();
  if(state.enabled!==true || state.auto_skip!==true)throw Error('Desktop Skip is disabled');
  s.state=state;
}
const browserInput=typeof AdreplacerInput==='function' ? AdreplacerInput(api,{
  authorize:authorizeInput,
  probe:(context,nonce,stage)=>api.tabs.sendMessage(context.tabId,
    {type:'validate-browser-skip',document:context.document,nonce,stage},
    {frameId:0,documentId:context.browserDocument})
}):null;
async function release(tabId) {
  browserInput?.abort(tabId);
  const session = sessions.get(tabId); sessions.delete(tabId);
  if (session?.lease) {try {await post('/release', {lease:session.lease});} catch {}}
}
async function handle(message, sender) {
  const options = api.runtime.getURL('options.html');
  const overlay = api.runtime.getURL('overlay.html');
  if(sender.url===options && message.type==='bootstrap'){const c=await settings();return {paired:!!c.token};}
  if(sender.url===options && message.type==='resume-input'){await browserInput?.reset();return {ok:true};}
  if (sender.url === options && message.type === 'pair') {
    if (typeof message.token !== 'string' || message.token.length < 32 || message.token.length > 128) throw new Error('Paste the pairing code from the desktop app.');
    await post('/pair', {origin:new URL(options).origin === 'null' ? options.split('/').slice(0,3).join('/') : new URL(options).origin}, message.token);
    await api.storage.local.set({token:message.token,enabled:true});
    return {ok:true};
  }
  if (sender.url === options && message.type === 'enabled') {
    await api.storage.local.set({enabled:!!message.enabled});
    if (!message.enabled) browserInput?.abort();
    if (!message.enabled) await Promise.all([...sessions.keys()].map(release));
    return {ok:true};
  }
  if (sender.url === options && message.type === 'sites') {
    const allowed=new Set(Object.values(AdreplacerSites.hosts));
    const sites=Object.fromEntries(Object.entries(message.sites||{}).filter(([key,value])=>allowed.has(key)&&typeof value==='boolean'));
    await api.storage.local.set({sites});
    await Promise.all([...sessions.keys()].map(release));
    return {ok:true};
  }
  const tabId = sender.tab?.id;
  if (!Number.isInteger(tabId)) throw new Error('Unsupported sender');
  if (message.type === 'tick' && sender.frameId === 0 && supported(sender.url)) {
    const c=await settings();
    if (typeof message.document !== 'string' || !/^[a-f0-9-]{36}$/.test(message.document)) throw new Error('Invalid document');
    const site=AdreplacerSites.siteFor(sender.url);
    const allowed = c.sites?.[site]!==false;
    let s=sessions.get(tabId);
    if (s && s.document !== message.document) {await release(tabId);s=null;}
    if (!allowed || !c.token || c.enabled === false || message.ad !== true || !(await foreground(tabId))) {
      await release(tabId);return {active:false,paired:!!c.token};
    }
    if (!s) {
      const state=await post('/claim',{owner:`${c.client}:${tabId}:${message.document}`});
      if (!state.lease) return {active:false,enabled:state.enabled};
      s={document:message.document,browserDocument:sender.documentId,lease:state.lease,frame: null,ready:0,film:'',state};sessions.set(tabId,s);
    }
    try {
      s.state=await post('/beat',{lease:s.lease,ready_film:Date.now()-s.ready<1200 ? s.film : null});
      return {active:true,auto_skip:s.state.auto_skip,skip_mode:browserInput?'browser':'dom'}; // No media capability reaches the webpage/content script.
    } catch (error) {sessions.delete(tabId);throw error;}
  }
  if(message.type==='browser-skip' && sender.frameId===0 && youtubeWatch(sender.url)){
    const s=sessions.get(tabId);
    if(Object.keys(message).some(key=>!['type','document'].includes(key)) || sender.documentLifecycle!=='active' || !browserInput || !s || typeof sender.documentId!=='string' || !sender.documentId ||
       s.browserDocument!==sender.documentId || s.document!==message.document) return {attempted:false,error:'Browser Skip document is unavailable'};
    return browserInput.attempt({tabId,session:s,document:message.document,browserDocument:sender.documentId,url:sender.url});
  }
  if (sender.url === overlay && sender.frameId > 0 && message.type === 'renderer') {
    const s=sessions.get(tabId);
    if (!s || !(await foreground(tabId))) return {active:false};
    const frameKey=`${sender.frameId}:${sender.documentId || ''}`;
    if (s.frame && s.frame !== frameKey) return {active:false};
    s.frame=frameKey;
    if (message.ready === true && typeof message.film === 'string' && message.film === s.state.film) {
      s.ready=Date.now();s.film=message.film;
    } else {s.ready=0;}
    s.state=await post('/state',{lease:s.lease});
    return {active:true,...s.state};
  }
  throw new Error('Unsupported message');
}
api.runtime.onMessage.addListener((message,sender,respond) => {
  if(!message || typeof message!=='object' || Array.isArray(message)){respond({active:false,error:'Invalid message'});return false;}
  // Serialize per-tab messages so late replies cannot revive a released document.
  if(sender.url===api.runtime.getURL('options.html') && (message.type==='enabled'||message.type==='sites'))browserInput?.abort();
  if(message.type==='tick' && sender.frameId===0 && message.ad!==true && supported(sender.url))browserInput?.abort(sender.tab?.id);
  const key=sender.tab?.id ?? 'options';
  const previous=queues.get(key)||Promise.resolve();
  const next=previous.catch(()=>{}).then(()=>handle(message,sender));queues.set(key,next);
  next.then(result=>respond(result), error=>respond({active:false,error:error.message})).finally(()=>{if(queues.get(key)===next)queues.delete(key);});
  return true;
});
api.tabs.onRemoved.addListener(tabId=>{void release(tabId);});
api.tabs.onActivated.addListener(({tabId})=>{for(const id of sessions.keys())if(id!==tabId)void release(id);});
api.windows.onFocusChanged.addListener(()=>{for(const id of sessions.keys())void foreground(id).then(active=>{if(!active)return release(id);}).catch(()=>release(id));});
api.action.onClicked.addListener(()=>api.runtime.openOptionsPage());

api.tabs.onUpdated?.addListener((tabId,change)=>{if(change.url || change.status==='loading')void release(tabId);});
