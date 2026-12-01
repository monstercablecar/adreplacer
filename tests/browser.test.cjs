const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {webcrypto}=require('node:crypto');
const siteContext={URL,URLSearchParams};vm.runInNewContext(fs.readFileSync('browser/common/sites.js','utf8'),siteContext);
function environment(overrides={},native=null){
 let listener;const posts=[];const config={token:'a'.repeat(43),client:'12345678-1234-1234-1234-123456789abc',enabled:true,...overrides};
 const base='chrome-extension://'+'a'.repeat(32)+'/';
 const event={addListener(){}};
 const api={storage:{local:{get:async()=>({...config}),set:async value=>Object.assign(config,value)},onChanged:event},
 runtime:{getURL:p=>base+p,onMessage:{addListener:fn=>listener=fn},openOptionsPage(){}},
 tabs:{get:async()=>({active:true,windowId:1,url:'https://www.youtube.com/watch?v=test'}),onRemoved:event,onActivated:event},
 windows:{get:async()=>({focused:true}),onFocusChanged:event},action:{onClicked:event}};
 const state={enabled:true,lease:'server-lease',film:'film-generation',media:'http://127.0.0.1:38765/media/secret',playing:false,position:0,auto_skip:true};
 if(native){
  api.debugger=native.debugger;
  api.tabs.onUpdated={addListener:fn=>native.updated=fn};
  api.tabs.onActivated={addListener:fn=>native.activated=fn};
  api.windows.onFocusChanged={addListener:fn=>native.focusChanged=fn};
  api.tabs.sendMessage=native.probe || (async()=>({x:100,y:200,width:1000,height:800}));
  if(native.tab)api.tabs.get=async()=>native.tab;
 }
 const scope={AdreplacerSites:siteContext.AdreplacerSites,chrome:api,crypto:webcrypto,URL,AbortSignal,console,fetch:async(url,options)=>{
   posts.push({url,body:JSON.parse(options.body)});if(native?.rejectBeat?.() && url.endsWith('/beat'))throw Error('Lease expired');return{ok:true,json:async()=>({...state})};
 },setTimeout,clearTimeout};
 if(native)vm.runInNewContext(fs.readFileSync('browser/common/input.js','utf8'),scope);
 vm.runInNewContext(fs.readFileSync('browser/common/background.js','utf8'),scope);
 const send=(message,sender)=>new Promise(resolve=>listener(message,sender,resolve));
 return{send,posts,base,state,api};
}
const doc='12345678-1234-1234-1234-123456789abc';
const sender={tab:{id:1},frameId:0,url:'https://www.youtube.com/watch?v=test'};
test('ordinary web pages cannot issue privileged commands',async()=>{
 const e=environment();const r=await e.send({type:'pair',token:'x'.repeat(43)},{url:'https://evil.example'});
 assert.match(r.error,/Unsupported/);assert.equal(e.posts.length,0);
});
test('content response never contains media capability and only iframe receives it',async()=>{
 const e=environment();const r=await e.send({type:'tick',document:doc,ad:true},sender);
 assert.equal(r.active,true);assert.equal(r.media,undefined);assert.equal(r.lease,undefined);
 const frame={tab:{id:1},frameId:2,documentId:'frame-a',url:e.base+'overlay.html'};
 const v=await e.send({type:'renderer',film:'',ready:false},frame);
 assert.equal(v.media,'http://127.0.0.1:38765/media/secret');
 const other=await e.send({type:'renderer',film:'film-generation',ready:true},{...frame,frameId:3});
 assert.equal(other.active,false);
});
test('clear ad state releases lease rather than continuing playback',async()=>{
 const e=environment();await e.send({type:'tick',document:doc,ad:true},sender);
 const r=await e.send({type:'tick',document:doc,ad:false},sender);
 assert.equal(r.active,false);assert.ok(e.posts.some(x=>x.url.endsWith('/release')));
});
test('renderer readiness is required on current film before forwarding readiness',async()=>{
 const e=environment();await e.send({type:'tick',document:doc,ad:true},sender);
 assert.equal(e.posts.filter(x=>x.url.endsWith('/beat')).at(-1).body.ready_film,null);
 await e.send({type:'renderer',film:'wrong',ready:true},{tab:{id:1},frameId:2,documentId:'frame',url:e.base+'overlay.html'});
 await e.send({type:'tick',document:doc,ad:true},sender);
 assert.equal(e.posts.filter(x=>x.url.endsWith('/beat')).at(-1).body.ready_film,null);
});

test('rejected video.play never keeps reporting renderer ready',async()=>{
 let poll;const reports=[];
 const video={muted:false,error:null,readyState:4,paused:true,currentTime:0,src:'',load(){},pause(){this.paused=true;},play:async()=>{throw Error('blocked');}};
 const caption={textContent:''};
 vm.runInNewContext(fs.readFileSync('browser/common/overlay.js','utf8'),{
  chrome:{runtime:{sendMessage:async message=>{reports.push(message);return {active:true,film:'film',media:'local',title:'Title',credit:'Credit',position:0,playing:true};}}},
  document:{querySelector:s=>s==='video'?video:caption,visibilityState:'visible'},performance:{now:()=>100},setInterval:fn=>poll=fn
 });
 await new Promise(resolve=>setImmediate(resolve));
 await poll();await poll();
 assert.ok(reports.length>=4);assert.ok(reports.every(r=>r.ready===false));assert.equal(video.paused,true);
});

function contentEnvironment(autoSkip=false,replyOverride=null){
 let tick,inputListener,now=3000;const events={},sent=[],frames=[],badges=[];
 const video={isConnected:true,paused:false,ended:false,getBoundingClientRect:()=>({width:640,height:360,top:0,left:0,bottom:360,right:640})};
 const player={classList:{contains:n=>n==='ad-showing'},querySelector:()=>video,querySelectorAll:()=>[],appendChild(frame){frame.parentElement=this;frame.isConnected=true;if(frame.tag==='iframe')frames.push(frame);else badges.push(frame);}};
 const doc={location:{href:'https://www.youtube.com/watch?v=test'},documentElement:player,querySelector:()=>player,visibilityState:'visible',hidden:false,hasFocus:()=>true,addEventListener:(n,f)=>events[n]=f,createElement:tag=>({tag,setAttribute(){},style:{},remove(){this.isConnected=false;this.parentElement=null;}})};
 const win={scrollX:0,scrollY:0,visualViewport:{scale:1,offsetLeft:0,offsetTop:0},addEventListener:(n,f)=>events[n]=f};
 vm.runInNewContext(fs.readFileSync('browser/common/content.js','utf8'),{
  URL,AdreplacerSites:siteContext.AdreplacerSites,chrome:{runtime:{id:'test-extension',onMessage:{addListener:fn=>inputListener=fn},getURL:p=>'chrome-extension://test/'+p,sendMessage:async message=>{sent.push(message);return (typeof replyOverride==='function'?replyOverride(message):replyOverride) || (message.ad?{active:true,auto_skip:autoSkip}:{active:false});}}},crypto:webcrypto,document:doc,
  window:win,setInterval:fn=>tick=fn,getComputedStyle:()=>({display:'block',visibility:'visible',opacity:1}),innerWidth:1000,innerHeight:1000,performance:{now:()=>now}
 });
 return {tick:()=>tick(),advance:ms=>now+=ms,events,sent,frames,badges,player,video,doc,win,validate:(message,sender={id:'test-extension'})=>{let result;inputListener(message,sender,r=>result=r);return result;}};
}
test('removed renderer releases its lease before recreating a frame',async()=>{
 const e=contentEnvironment();await e.tick();await e.tick();assert.equal(e.frames.length,1);
 e.frames[0].remove();await e.tick();assert.equal(e.sent.at(-1).ad,false);
 await e.tick();await e.tick();assert.equal(e.frames.length,2);
});
test('back-forward cache return resumes detection with a fresh lease',async()=>{
 const e=contentEnvironment();await e.tick();await e.tick();e.events.pagehide();
 await new Promise(resolve=>setImmediate(resolve));
 e.events.pageshow({persisted:true});await new Promise(resolve=>setImmediate(resolve));
 assert.equal(e.sent.at(-1).ad,false);
 await e.tick();await e.tick();assert.equal(e.sent.at(-1).ad,true);assert.equal(e.frames.length,2);
});

test('service allowlist rejects lookalike hosts and non-HTTPS URLs',()=>{
 const sites=siteContext.AdreplacerSites;
 assert.equal(sites.siteFor('https://play.hbomax.com/video/abc'),'max');
 assert.equal(sites.siteFor('https://www.hulu.com/watch/abc'),'hulu');
 assert.equal(sites.siteFor('https://www.peacocktv.com/watch/abc'),'peacock');
 for(const url of ['https://www.hulu.com.evil.test','http://www.hulu.com','https://evil.test/?www.hulu.com'])assert.equal(sites.siteFor(url),null);
});
test('ad labels exclude regular program titles and promotional copy',()=>{
 const label=siteContext.AdreplacerSites.adLabel;
 for(const text of ['Ad 1 of 3','Advertisement 0:30','Ad break 15 seconds remaining'])assert.equal(label(text),true,text);
 for(const text of ['Ad Astra','Sponsored by someone','Skip intro','Watch ad free','The advertisement industry','Episode 1 of 3'])assert.equal(label(text),false,text);
});
test('subscription adapter requires one playing video and a label inside its rectangle',()=>{
 const sites=siteContext.AdreplacerSites;
 const rect={width:640,height:360,left:10,top:20,right:650,bottom:380};
 let labelRect={...rect,width:100,height:20,right:110,bottom:40};
 const marker={getAttribute:()=>'',textContent:'Ad 1 of 3',getBoundingClientRect:()=>labelRect};
 const player={querySelectorAll:()=>[marker]};
 const video={paused:false,ended:false,closest:()=>player,getBoundingClientRect:()=>rect};
 let videos=[video];const doc={location:{href:'https://www.hulu.com/watch/test'},querySelectorAll:()=>videos};
 assert.equal(sites.inspect(doc,()=>true).ad,true);
 labelRect={...labelRect,left:900,right:1000};assert.equal(sites.inspect(doc,()=>true).ad,false);
 labelRect=rect;videos=[video,{...video}];assert.equal(sites.inspect(doc,()=>true).ad,false);
 videos=[video];doc.fullscreenElement=video;assert.equal(sites.inspect(doc,()=>true).ad,false);
});
test('explicitly disabled subscription sites reject ad messages',async()=>{
 const e=environment({sites:{hulu:false}});const result=await e.send({type:'tick',document:doc,ad:true},{...sender,url:'https://www.hulu.com/watch/test'});
 assert.equal(result.active,false);assert.equal(e.posts.length,0);
});
test('automatic seed pairing retries after desktop is offline and preserves disabled state',async()=>{
 let listener,online=false;const stored={enabled:false,client:doc};const calls=[];const base='chrome-extension://'+'a'.repeat(32)+'/';
 const event={addListener(){}};
 const api={storage:{local:{get:async()=>({...stored}),set:async x=>Object.assign(stored,x)},onChanged:event},runtime:{getURL:p=>base+p,onMessage:{addListener:fn=>listener=fn}},tabs:{onRemoved:event,onActivated:event},windows:{onFocusChanged:event},action:{onClicked:event}};
 vm.runInNewContext(fs.readFileSync('browser/common/background.js','utf8'),{AdreplacerSites:siteContext.AdreplacerSites,chrome:api,crypto:webcrypto,URL,AbortSignal,fetch:async(url,options)=>{
  if(url.endsWith('/local-pairing.json'))return{ok:true,json:async()=>({token:'s'.repeat(43)})};
  calls.push(url);if(!online)throw Error('offline');return{ok:true,json:async()=>({paired:true})};
 }});
 const send=()=>new Promise(resolve=>listener({type:'bootstrap'},{url:base+'options.html'},resolve));
 assert.match((await send()).error,/offline/);assert.equal(stored.token,undefined);
 online=true;assert.equal((await send()).paired,true);assert.equal(stored.token,'s'.repeat(43));assert.equal(stored.enabled,false);
 assert.equal(calls.length,2);
});

test('Prime is confined to official video hosts and Amazon video routes',async()=>{
 const sites=siteContext.AdreplacerSites;
 for(const url of ['https://www.primevideo.com/detail/test','https://primevideo.com/detail/test','https://www.amazon.com/gp/video/detail/test'])assert.equal(sites.siteFor(url),'prime');
 for(const url of ['https://www.amazon.com/orders','https://www.amazon.com/dp/test','https://www.amazon.com/gp/video-fake/test','https://www.primevideo.com.evil.test/detail/test'])assert.equal(sites.siteFor(url),null);
 const e=environment({sites:{prime:false}});const result=await e.send({type:'tick',document:doc,ad:true},{...sender,url:'https://www.primevideo.com/detail/test'});
 assert.equal(result.active,false);assert.equal(e.posts.length,0);
});

test('Prime and all listed services are part of default operation',async()=>{
 for(const url of ['https://www.primevideo.com/detail/test','https://play.hbomax.com/video/test','https://www.hulu.com/watch/test','https://www.peacocktv.com/watch/test','https://www.paramountplus.com/video/test','https://tubitv.com/movies/test']){
  const e=environment();const result=await e.send({type:'tick',document:doc,ad:true},{...sender,url});
  assert.equal(result.active,true,url);
  assert.ok(e.posts.some(p=>p.url.endsWith('/claim')),url);
 }
});

test('skip is clicked while paused ad stays covered until confirmed ended',async()=>{
 const e=contentEnvironment(true);let clicks=0;
 const button={...e.video,disabled:false,getAttribute:()=>null,click(){clicks++;}};
 e.player.querySelectorAll=()=>[button];e.video.paused=true;
 await e.tick();await e.tick();
 assert.equal(clicks,1);assert.equal(e.frames.length,1);assert.equal(e.frames[0].isConnected,true);
 e.player.classList.contains=()=>false;
 await e.tick();assert.equal(e.frames[0].isConnected,false);
});

test('semantic skip fallback accepts exact controls but rejects countdowns and intro',()=>{
 const sites=siteContext.AdreplacerSites;
 const control=(label,extra={})=>({textContent:label,getAttribute:()=>null,...extra});
 let candidates=[control('Skip intro'),control('Skip in 5'),control('Skip ad',{disabled:true}),control('Skip ads',{hidden:true})];
 const player={querySelectorAll:s=>s==='button,[role="button"]'?candidates:[]};
 const visible=b=>!b.hidden;
 assert.equal(sites.skipButton(player,visible),null);
 for(const label of ['Skip','Skip ad','Skip ads']){
  const button=control(label);candidates.push(button);
  assert.equal(sites.skipButton(player,visible),button);candidates.pop();
 }
 const aria=control('icon',{getAttribute:key=>key==='aria-label'?'Skip ad':null});
 candidates.push(aria);assert.equal(sites.skipButton(player,visible),aria);
 candidates.push(control('Skip'));assert.equal(sites.skipButton(player,visible),null);
});

test('skip click errors leave documentary overlay in place and show failure',async()=>{
 const e=contentEnvironment(true);
 e.player.querySelectorAll=()=>[{...e.video,disabled:false,getAttribute:()=>null,click(){throw Error('click failed');}}];
 await e.tick();await e.tick();
 assert.equal(e.frames[0].isConnected,true);
 assert.match(e.badges.at(-1).textContent,/Skip click failed/);
});
test('ignored skip click is throttled and reported without removing overlay',async()=>{
 const e=contentEnvironment(true);let clicks=0;
 e.player.querySelectorAll=()=>[{...e.video,disabled:false,getAttribute:()=>null,click(){clicks++;}}];
 await e.tick();await e.tick();await e.tick();
 assert.equal(clicks,1);assert.equal(e.frames[0].isConnected,true);
 assert.match(e.badges.at(-1).textContent,/attempted \(1\).*ad still showing/);
});

test('Plex allowlist covers free VOD routes but not personal servers, rentals, or lookalikes',()=>{
 const sites=siteContext.AdreplacerSites;
 for(const path of ['#!/provider/tv.plex.provider.vod/details?key=film','#!/media/tv.plex.provider.vod?source=movies'])
  assert.equal(sites.siteFor('https://app.plex.tv/desktop/'+path),'plex');
 for(const url of ['https://app.plex.tv/desktop/#!/server/private/details','https://app.plex.tv/desktop/#!/media/tv.plex.provider.vod?source=store','https://app.plex.tv/desktop/#!/media/tv.plex.provider.vod?source=movies&pivot=vod.store','https://app.plex.tv.evil.test/desktop/#!/media/tv.plex.provider.vod?source=movies','http://app.plex.tv/desktop/#!/media/tv.plex.provider.vod?source=movies'])
  assert.equal(sites.siteFor(url),null,url);
});
test('Plex observed control-bar marker detects ad and clears at movie start',()=>{
 const rect={width:1280,height:720,left:0,right:1280,top:0,bottom:720};
 const player={};const video={paused:false,ended:false,closest:()=>player,getBoundingClientRect:()=>rect};
 let markers=[{textContent:'Video will play after this advertisement',getBoundingClientRect:()=>({left:15,right:239,top:731,bottom:754})}];
 const doc={location:{href:'https://app.plex.tv/desktop/#!/provider/tv.plex.provider.vod/details?key=film'},querySelectorAll:s=>s==='video'?[{...video,paused:true},video]:markers};
 assert.equal(siteContext.AdreplacerSites.inspect(doc,()=>true).ad,true);
 markers=[];assert.equal(siteContext.AdreplacerSites.inspect(doc,()=>true).ad,false);
 markers=[{textContent:'Video will play after this advertisement',getBoundingClientRect:()=>({left:1500,right:1800,top:731,bottom:754})}];
 assert.equal(siteContext.AdreplacerSites.inspect(doc,()=>true).ad,false);
});
test('Tubi ad labels cover video only and disappear with normal content',()=>{
 const rect={width:640,height:360,left:0,right:640,top:0,bottom:360};
 let label='Ad 1 of 2';const marker={getAttribute:()=>'',get textContent(){return label;},getBoundingClientRect:()=>({left:10,right:100,top:10,bottom:35})};
 const player={querySelectorAll:()=>[marker]};const video={paused:false,ended:false,closest:()=>player,getBoundingClientRect:()=>rect};
 const doc={location:{href:'https://tubitv.com/movies/550824/the-hunger-games'},querySelectorAll:()=>[video]};
 assert.equal(siteContext.AdreplacerSites.inspect(doc,()=>true).ad,true);
 label='The Hunger Games';assert.equal(siteContext.AdreplacerSites.inspect(doc,()=>true).ad,false);
});
function pressFixture(){
 const events=[];let done=false;
 class InputEvent{constructor(type,opts){this.type=type;Object.assign(this,opts);}}
 const button={getBoundingClientRect:()=>({left:100,top:200,right:180,bottom:230,width:80,height:30}),contains:n=>n===button,
  ownerDocument:{defaultView:{PointerEvent:InputEvent,MouseEvent:InputEvent},elementFromPoint:()=>button},
  dispatchEvent:e=>{events.push(e);return true;}};
 return {button,events};
}
test('press fallback supplies down/up and center coordinates to coordinate-sensitive controls',()=>{
 const e=pressFixture();let pressed=false,skipped=false;
 e.button.dispatchEvent=event=>{e.events.push(event);if(event.type==='mousedown')pressed=true;if(event.type==='click'&&pressed&&event.clientX===140&&event.clientY===215)skipped=true;return true;};
 assert.equal(siteContext.AdreplacerSites.pressSkip(e.button,()=>true),true);
 assert.equal(skipped,true);
 assert.deepEqual(e.events.map(e=>e.type),['pointerdown','mousedown','pointerup','mouseup','click']);
 assert.deepEqual(e.events.map(e=>e.buttons),[1,1,0,0,0]);
});
test('press fallback stops if target changes, ad ends, or another control covers it',()=>{
 const e=pressFixture();let checks=0;
 assert.equal(siteContext.AdreplacerSites.pressSkip(e.button,()=>++checks<4),false);
 assert.ok(e.events.every(e=>e.type!=='click'));
 e.events.length=0;e.button.ownerDocument.elementFromPoint=()=>({});
 assert.equal(siteContext.AdreplacerSites.pressSkip(e.button,()=>true),false);
 assert.equal(e.events.length,0);
});

test('content switches from ineffective click to press fallback on later attempts',async()=>{
 const e=contentEnvironment(true),p=pressFixture();let clicks=0;
 Object.assign(p.button,{isConnected:true,getAttribute:()=>null,click(){clicks++;}});
 e.player.querySelectorAll=()=>[p.button];
 await e.tick();await e.tick();assert.equal(clicks,1);assert.equal(p.events.length,0);
 e.advance(2100);await e.tick();
 assert.equal(clicks,1);assert.equal(p.events.at(-1).type,'click');
 assert.match(e.badges.at(-1).textContent,/press\/release attempted/);
 e.player.classList.contains=()=>false;e.advance(2100);await e.tick();
 assert.equal(e.frames[0].isConnected,false);assert.equal(p.events.length,5);
});
test('Plex is default-enabled and honors explicit disable',async()=>{
 const url='https://app.plex.tv/desktop/#!/provider/tv.plex.provider.vod/details?key=film';
 assert.equal((await environment().send({type:'tick',document:doc,ad:true},{...sender,url})).active,true);
 const disabled=environment({sites:{plex:false}});
 assert.equal((await disabled.send({type:'tick',document:doc,ad:true},{...sender,url})).active,false);
 assert.equal(disabled.posts.length,0);
});

test('canceled mousedown still receives release and click',()=>{
 const e=pressFixture();let clicked=false;
 e.button.dispatchEvent=event=>{e.events.push(event);if(event.type==='click')clicked=true;return event.type!=='mousedown';};
 assert.equal(siteContext.AdreplacerSites.pressSkip(e.button,()=>true),true);
 assert.equal(clicked,true);
 assert.deepEqual(e.events.map(e=>e.type),['pointerdown','mousedown','pointerup','mouseup','click']);
});
test('canceled pointerdown suppresses compatibility mouse events but preserves pointerup and click',()=>{
 const e=pressFixture();e.button.dispatchEvent=event=>{e.events.push(event);return event.type!=='pointerdown';};
 assert.equal(siteContext.AdreplacerSites.pressSkip(e.button,()=>true),true);
 assert.deepEqual(e.events.map(e=>e.type),['pointerdown','pointerup','click']);
});

test('YouTube ended ad video with enabled Skip stays covered and retries until native ad state clears',async()=>{
 const e=contentEnvironment(true),p=pressFixture();let clicks=0;
 Object.assign(p.button,{isConnected:true,getAttribute:()=>null,click(){clicks++;}});
 e.player.querySelectorAll=()=>[p.button];
 await e.tick();await e.tick();assert.equal(clicks,1);
 e.video.ended=true;e.video.paused=true;e.advance(2100);await e.tick();
 assert.equal(e.sent.at(-1).ad,true);
 assert.equal(e.frames[0].isConnected,true);assert.equal(e.frames.length,1);
 assert.equal(p.events.at(-1).type,'click');
 e.player.classList.contains=()=>false;await e.tick();
 assert.equal(e.sent.at(-1).ad,false);assert.equal(e.frames[0].isConnected,false);
});
test('ended video exception rejects missing ad marker or hidden, disabled and ambiguous Skip',()=>{
 const sites=siteContext.AdreplacerSites;
 const video={paused:true,ended:true};let marked=true;
 const button={getAttribute:()=>null};let buttons=[button];
 const player={classList:{contains:()=>marked},querySelector:()=>video,querySelectorAll:()=>buttons};
 const doc={location:{href:'https://www.youtube.com/watch?v=test'},querySelector:()=>player};
 const visible=n=>!n.hidden;
 assert.equal(sites.inspect(doc,visible).ad,true);
 for(const mutate of [()=>{marked=false;},()=>{button.hidden=true;},()=>{button.disabled=true;},()=>{buttons=[button,{...button}];},()=>{video.hidden=true;}]){
  marked=true;button.hidden=false;button.disabled=false;video.hidden=false;buttons=[button];mutate();
  assert.equal(sites.inspect(doc,visible).ad,false);
 }
});
test('inactive desktop reply shows a connection status and never clicks even if auto_skip leaks into reply',async()=>{
 const e=contentEnvironment(true,{active:false,auto_skip:true});let clicks=0;
 const button={...e.video,disabled:false,getAttribute:()=>null,click(){clicks++;}};
 e.player.querySelectorAll=()=>[button];await e.tick();await e.tick();
 assert.equal(clicks,0);assert.equal(e.frames.length,0);
 assert.match(e.badges.at(-1).textContent,/Replacement paused.*connection/);
});

// Browser-input transport tests: no real browser, audio or user profiles are touched.
function deferred(){let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b;});return {promise,resolve,reject};}
const flush=()=>new Promise(resolve=>setImmediate(resolve));
function inputEnvironment(options={}){
 const calls=[],timers=new Map(),stored=options.stored||{},context={tabId:1};let detachListener,now=10000,timerId=0;
 const point={x:100,y:200,width:1000,height:800};
 const api={storage:{local:{get:async()=>({...stored}),set:async value=>{await options.store?.(value);Object.assign(stored,value);}}},debugger:{
  onDetach:{addListener:fn=>detachListener=fn},
  attach:async target=>{calls.push(['attach',target]);return options.attach?.(target);},
  detach:async target=>{calls.push(['detach',target]);return options.detach?.(target);},
  sendCommand:async(target,method,params)=>{calls.push([params.type,params]);assert.equal(method,'Input.dispatchMouseEvent');return options.dispatch?.(params);}
 }};
 const scope={crypto:webcrypto,Date:{now:()=>now},setTimeout:fn=>{timers.set(++timerId,fn);return timerId;},clearTimeout:id=>timers.delete(id)};
 vm.runInNewContext(fs.readFileSync('browser/common/input.js','utf8'),scope);
 const create=()=>scope.AdreplacerInput(api,{authorize:async c=>{calls.push(['authorize']);return options.authorize?.(c);},probe:async(c,nonce,stage)=>{calls.push([stage]);return options.probe?options.probe(stage,point):{...point};}});
 return {input:create(),create,calls,stored,context,advance:ms=>now+=ms,detach:reason=>detachListener({tabId:1},reason),expire:()=>[...timers.values()].forEach(fn=>fn())};
}
test('browser input pairs press/release and detaches after fresh post-attach geometry',async()=>{
 let attached=false;
 const e=inputEnvironment({attach:()=>{attached=true;},probe:(stage,p)=>({...p,height:attached?700:800})});
 assert.equal((await e.input.attempt(e.context)).attempted,true);
 assert.deepEqual(e.calls.filter(c=>['mousePressed','mouseReleased'].includes(c[0])).map(c=>c[0]),['mousePressed','mouseReleased']);
 assert.equal(e.calls.filter(c=>c[0]==='detach').length,1);
 assert.equal(e.calls.find(c=>c[0]==='mousePressed')[1].x,100);
});
test('browser input rejects stale/disabled authorization without attaching',async()=>{
 const e=inputEnvironment({authorize:()=>{throw Error('lease expired');}});
 assert.equal((await e.input.attempt(e.context)).attempted,false);
 assert.equal(e.calls.some(c=>c[0]==='attach'),false);
});
test('browser input rejects changed or invalid target after attach and detaches',async()=>{
 for(const broken of [null,{x:NaN,y:200,width:1000,height:800},{x:101,y:200,width:1000,height:800}]){
  const e=inputEnvironment({probe:(stage,p)=>stage==='verify'?broken:{...p}});
  assert.equal((await e.input.attempt(e.context)).attempted,false);
  assert.equal(e.calls.some(c=>c[0]==='mousePressed'),false);
  assert.equal(e.calls.filter(c=>c[0]==='detach').length,1);
 }
});
test('attach conflict never detaches somebody else',async()=>{
 const e=inputEnvironment({attach:()=>{throw Error('Another debugger is already attached');}});
 assert.equal((await e.input.attempt(e.context)).attempted,false);
 assert.equal(e.calls.some(c=>c[0]==='detach'||c[0]==='mousePressed'),false);
});
test('late successful attach after timeout is detached without input; no overlap while pending',async()=>{
 const attached=deferred(),e=inputEnvironment({attach:()=>attached.promise});
 const pending=e.input.attempt(e.context);await flush();e.expire();
 assert.equal((await pending).attempted,false);
 await e.input.reset();assert.match((await e.input.attempt({tabId:2})).error,/still finishing/);
 attached.resolve();await flush();await flush();
 assert.equal(e.calls.some(c=>c[0]==='mousePressed'),false);
 assert.equal(e.calls.filter(c=>c[0]==='detach').length,1);
});
test('uncertain press outcome attempts off-viewport release and detach, not a new click',async()=>{
 const pressed=deferred(),e=inputEnvironment({dispatch:p=>p.type==='mousePressed'?pressed.promise:undefined});
 const pending=e.input.attempt(e.context);await flush();e.expire();assert.equal((await pending).attempted,false);await flush();
 const releases=e.calls.filter(c=>c[0]==='mouseReleased');assert.equal(releases.length,1);assert.equal(releases[0][1].x,-1);
 await e.input.reset();assert.match((await e.input.attempt({tabId:2})).error,/still finishing/);
 pressed.resolve();await flush();assert.equal(e.calls.filter(c=>c[0]==='mousePressed').length,1);
});
test('user cancellation persists across worker restart until explicit resume',async()=>{
 const attached=deferred(),stored={},e=inputEnvironment({stored,probe:(stage,p)=>stage==='prepare'?attached.promise:{...p}});
 const pending=e.input.attempt(e.context);await flush();e.detach('canceled_by_user');attached.resolve(null);await pending;
 assert.equal(stored.inputCanceled,true);assert.equal(e.calls.some(c=>c[0]==='mousePressed'),false);
 const restarted=e.create();assert.match((await restarted.attempt(e.context)).error,/canceled/);
 await restarted.reset();assert.equal(stored.inputCanceled,false);
});
test('background transport throttles repeat attempts',async()=>{
 const e=inputEnvironment();await e.input.attempt(e.context);
 assert.match((await e.input.attempt(e.context)).error,/throttled/);
 e.advance(2501);assert.equal((await e.input.attempt(e.context)).attempted,true);
});
test('failed detach blocks more input until cleanup succeeds',async()=>{
 let fail=true;const e=inputEnvironment({detach:()=>{if(fail)throw Error('detach failed');}});
 await e.input.attempt(e.context);assert.equal(e.stored.inputCanceled,true);
 await assert.rejects(e.input.reset(),/could not be released/);
 fail=false;await e.input.reset();e.advance(2501);
 assert.equal((await e.input.attempt(e.context)).attempted,true);
});
test('focus/navigation cancellation during authorization prevents attach',async()=>{
 const blocked=deferred(),e=inputEnvironment({authorize:()=>blocked.promise});
 const pending=e.input.attempt(e.context);await flush();e.input.abort(1);blocked.resolve();await pending;
 assert.equal(e.calls.some(c=>c[0]==='attach'),false);
});

function debuggerFixture(){
 const calls=[];return {calls,debugger:{onDetach:{addListener(){}},attach:async t=>calls.push(['attach',t]),detach:async t=>calls.push(['detach',t]),sendCommand:async(t,m,p)=>calls.push([p.type,p])}};
}
const nativeSender={...sender,documentId:'browser-document',documentLifecycle:'active'};
test('background browser Skip binds validation to active browser document and fresh lease',async()=>{
 const native=debuggerFixture(),probes=[];
 native.probe=async(tab,message,options)=>{probes.push({tab,message,options});return {x:100,y:200,width:1000,height:800};};
 const e=environment({},native);const tick=await e.send({type:'tick',document:doc,ad:true},nativeSender);
 assert.equal(tick.skip_mode,'browser');
 const result=await e.send({type:'browser-skip',document:doc},nativeSender);
 assert.equal(result.attempted,true);
 assert.ok(probes.every(p=>p.tab===1&&p.options.frameId===0&&p.options.documentId==='browser-document'&&p.message.document===doc));
 assert.ok(e.posts.filter(p=>p.url.endsWith('/beat')).length>=4);
 assert.deepEqual(native.calls.map(c=>c[0]),['attach','mousePressed','mouseReleased','detach']);
});
test('background rejects wrong document, lifecycle, route and arbitrary input fields',async()=>{
 for(const [source,extra] of [
  [{...nativeSender,documentId:'old'},{}],[{...nativeSender,documentLifecycle:'prerender'},{}],
  [{...nativeSender,frameId:2},{}],[{...nativeSender,url:'https://www.youtube.com/shorts/test'},{}],
  [{...nativeSender,url:'https://www.youtube.com.evil.test/watch?v=test'},{}],
  [nativeSender,{x:100,y:200}],[nativeSender,{method:'Runtime.evaluate'}]
 ]){
  const native=debuggerFixture(),e=environment({},native);
  await e.send({type:'tick',document:doc,ad:true},nativeSender);
  const result=await e.send({type:'browser-skip',document:doc,...extra},source);
  assert.notEqual(result.attempted,true);assert.equal(native.calls.length,0);
 }
});
test('background rejects stale navigation, pending navigation, focus and desktop disable',async()=>{
 for(const change of [
  e=>{e.api.tabs.get=async()=>({active:true,windowId:1,url:'https://www.youtube.com/watch?v=other'});},
  e=>{e.api.tabs.get=async()=>({active:true,windowId:1,url:sender.url,pendingUrl:'https://example.com'});},
  e=>{e.api.windows.get=async()=>({focused:false});},e=>{e.state.auto_skip=false;},e=>{e.state.enabled=false;}
 ]){
  const native=debuggerFixture(),e=environment({},native);
  await e.send({type:'tick',document:doc,ad:true},nativeSender);change(e);
  assert.equal((await e.send({type:'browser-skip',document:doc},nativeSender)).attempted,false);
  assert.equal(native.calls.length,0);
 }
});
test('navigation invalidates an attached operation outside the per-tab queue',async()=>{
 const blocked=deferred(),native=debuggerFixture();
 native.probe=async(tab,message)=>message.stage==='prepare'?blocked.promise:{x:100,y:200,width:1000,height:800};
 const e=environment({},native);await e.send({type:'tick',document:doc,ad:true},nativeSender);
 const skipping=e.send({type:'browser-skip',document:doc},nativeSender);await flush();
 native.updated(1,{status:'loading'});blocked.resolve({x:100,y:200,width:1000,height:800});
 assert.equal((await skipping).attempted,false);assert.equal(native.calls.some(c=>c[0]==='mousePressed'),false);
 assert.equal(native.calls.filter(c=>c[0]==='detach').length,1);
});
test('ad-end tick cancels input before that tick reaches the serialized queue',async()=>{
 const blocked=deferred(),native=debuggerFixture();
 native.probe=async(tab,message)=>message.stage==='prepare'?blocked.promise:{x:100,y:200,width:1000,height:800};
 const e=environment({},native);await e.send({type:'tick',document:doc,ad:true},nativeSender);
 const skipping=e.send({type:'browser-skip',document:doc},nativeSender);await flush();
 const ending=e.send({type:'tick',document:doc,ad:false},nativeSender);
 blocked.resolve({x:100,y:200,width:1000,height:800});
 assert.equal((await skipping).attempted,false);await ending;
 assert.equal(native.calls.some(c=>c[0]==='mousePressed'),false);
});
async function validatorFixture(){
 const e=contentEnvironment(),p=pressFixture();
 Object.assign(p.button,{isConnected:true,getAttribute:()=>null});
 e.player.querySelectorAll=()=>[p.button];e.doc.elementFromPoint=()=>p.button;
 await e.tick();
 const message={type:'validate-browser-skip',document:e.sent[0].document,nonce:doc};
 return {...e,button:p.button,probe:stage=>e.validate({...message,stage}),message};
}
test('isolated validator preserves button identity and stable post-attachment geometry',async()=>{
 const e=await validatorFixture();assert.equal(e.probe('locate').x,140);
 e.win.scrollY=5;assert.equal(e.probe('prepare').x,140); // Rebaseline only for the same button after attach.
 assert.equal(e.probe('verify').y,215);
 e.win.scrollY=6;assert.equal(e.probe('verify'),null);
});
test('isolated validator rejects replaced, occluded, disabled, zoomed and unmarked controls',async()=>{
 for(const change of [
  e=>{e.player.querySelectorAll=()=>[{...e.button}];},e=>{e.doc.elementFromPoint=()=>({});},
  e=>{e.button.disabled=true;},e=>{e.win.visualViewport.scale=2;},e=>{e.player.classList.contains=()=>false;},
  e=>{e.button.getBoundingClientRect=()=>({left:900,top:700,width:80,height:30});}
 ]){
  const e=await validatorFixture();e.probe('locate');e.probe('prepare');change(e);assert.equal(e.probe('verify'),null);
 }
});
test('isolated validator ignores foreign sender and wrong document',async()=>{
 const e=await validatorFixture();
 assert.equal(e.validate({...e.message,stage:'locate'},{id:'another-extension'}),undefined);
 assert.equal(e.validate({...e.message,stage:'locate',document:'wrong'}),undefined);
});
test('browser-input error leaves the documentary overlay in place',async()=>{
 const e=contentEnvironment(true,message=>message.type==='browser-skip'?{attempted:false,error:'Browser Skip canceled'}:message.ad?{active:true,auto_skip:true,skip_mode:'browser'}:{active:false});
 const button={...e.video,disabled:false,getAttribute:()=>null,click(){throw Error('DOM fallback must not run');}};
 e.player.querySelectorAll=()=>[button];await e.tick();await e.tick();
 assert.ok(e.sent.some(m=>m.type==='browser-skip'));
 assert.equal(e.frames[0].isConnected,true);assert.match(e.badges.at(-1).textContent,/Browser Skip canceled/);
});

test('cancellation during each validation await prevents press',async()=>{
 for(const stopAt of ['authorize1','locate','authorize2','authorize3','prepare','authorize4','verify']){
  const blocked=deferred();let count=0;
  const e=inputEnvironment({authorize:()=>++count && ('authorize'+count===stopAt?blocked.promise:undefined),probe:(stage,p)=>stage===stopAt?blocked.promise:{...p}});
  const pending=e.input.attempt(e.context);await flush();e.input.abort(1);blocked.resolve({x:100,y:200,width:1000,height:800});await pending;
  assert.equal(e.calls.some(c=>c[0]==='mousePressed'),false,stopAt);
 }
});
test('release failure uses best-effort cleanup and detaches',async()=>{
 const e=inputEnvironment({dispatch:p=>{if(p.type==='mouseReleased'&&p.x!==-1)throw Error('release failed');}});
 assert.equal((await e.input.attempt(e.context)).attempted,false);
 assert.ok(e.calls.some(c=>c[0]==='mouseReleased'&&c[1].x===-1));
 assert.equal(e.calls.filter(c=>c[0]==='detach').length,1);
});
test('user detach before attach acknowledgement never detaches a replacement debugger',async()=>{
 const attached=deferred(),e=inputEnvironment({attach:()=>attached.promise});
 const pending=e.input.attempt(e.context);await flush();e.detach('canceled_by_user');attached.resolve();await pending;
 assert.equal(e.calls.some(c=>c[0]==='detach'||c[0]==='mousePressed'),false);
 assert.equal(e.stored.inputCanceled,true);
});

test('external detach after failed cleanup permits explicit Resume and subsequent input',async()=>{
 let fail=true;const e=inputEnvironment({detach:()=>{if(fail)throw Error('detach failed');}});
 await e.input.attempt(e.context);assert.equal(e.stored.inputCanceled,true);
 e.detach('target_closed');fail=false;
 await e.input.reset();e.advance(2501);
 assert.equal((await e.input.attempt({tabId:2})).attempted,true);
});

test('expired desktop heartbeat prevents browser attachment',async()=>{
 const native=debuggerFixture();let expired=false;native.rejectBeat=()=>expired;
 const e=environment({},native);await e.send({type:'tick',document:doc,ad:true},nativeSender);
 expired=true;const result=await e.send({type:'browser-skip',document:doc},nativeSender);
 assert.equal(result.attempted,false);assert.match(result.error,/Lease expired/);assert.equal(native.calls.length,0);
});

test('browser Cancel received after operation retirement remains latched on worker restart',async()=>{
 const e=inputEnvironment();await e.input.attempt(e.context);
 e.detach('canceled_by_user');await flush();assert.equal(e.stored.inputCanceled,true);
 const restarted=e.create();assert.match((await restarted.attempt({tabId:2})).error,/canceled/);
});

test('a new browser Cancel wins over an in-flight explicit Resume',async()=>{
 const writing=deferred(),e=inputEnvironment({store:value=>value.inputCanceled===false?writing.promise:undefined});
 const resuming=e.input.reset();await flush();e.detach('canceled_by_user');writing.resolve();
 await assert.rejects(resuming,/canceled again/);assert.equal(e.stored.inputCanceled,true);
 assert.match((await e.input.attempt(e.context)).error,/canceled/);
});
