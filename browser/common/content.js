'use strict';
(() => {
  const api=globalThis.browser || chrome;
  const documentId=crypto.randomUUID();
  const version=api.runtime.getManifest?.().version || "dev";
  let overlay=null, badge=null, skipStatus="", skipAttempts=0, skipFailed=false, skipMethod="click", pending=false, lastSkip=-Infinity, confirmed=0, stopped=false, needsReset=false;
  function visible(node) {
    if (!node || !node.isConnected) return false;
    const r=node.getBoundingClientRect(), s=getComputedStyle(node);
    return r.width>8 && r.height>8 && s.display!=='none' && s.visibility!=='hidden' && Number(s.opacity)>0 && r.bottom>0 && r.right>0 && r.top<innerHeight && r.left<innerWidth;
  }
  function inspect() {
    const state=AdreplacerSites.inspect(document,visible);
    state.ad=!!(state.ad && document.visibilityState==='visible' && document.hasFocus());
    return state;
  }
  let inputTarget=null;
  api.runtime.onMessage?.addListener((message,sender,respond)=>{
    if(!message || !sender || sender.id!==api.runtime.id || message.type!=='validate-browser-skip' || message.document!==documentId || typeof message.nonce!=='string' || !/^[a-f0-9-]{36}$/.test(message.nonce))return false;
    if(message.stage==='clear'){
      if(inputTarget?.nonce===message.nonce)inputTarget=null;
      respond(null);return false;
    }
    const state=inspect(),url=new URL(document.location.href),viewport=window.visualViewport;
    if(stopped || state.site!=='youtube' || !state.ad || url.origin!=='https://www.youtube.com' || url.pathname!=='/watch' || !url.searchParams.get('v') ||
       (viewport && (viewport.scale!==1 || viewport.offsetLeft!==0 || viewport.offsetTop!==0))){respond(null);return false;}
    const button=AdreplacerSites.skipButton(state.player,visible),r=button?.getBoundingClientRect();
    if(!button || !r){respond(null);return false;}
    const x=r.left+r.width/2,y=r.top+r.height/2,hit=document.elementFromPoint(x,y),vr=state.video.getBoundingClientRect();
    if(!hit || (hit!==button&&!button.contains(hit)) || ![x,y,r.width,r.height].every(Number.isFinite) ||
       x<0 || y<0 || x>=innerWidth || y>=innerHeight || x<vr.left || x>=vr.right || y<vr.top || y>=vr.bottom){respond(null);return false;}
    const snapshot={button,nonce:message.nonce,x,y,width:innerWidth,height:innerHeight,
      left:r.left,top:r.top,buttonWidth:r.width,buttonHeight:r.height,scrollX:window.scrollX,scrollY:window.scrollY};
    if(message.stage==='locate')inputTarget=snapshot;
    else if(message.stage==='prepare'){
      if(!inputTarget || inputTarget.nonce!==message.nonce || inputTarget.button!==button){respond(null);return false;}
      inputTarget=snapshot;
    }
    else if(message.stage!=='verify' || !inputTarget || Object.keys(snapshot).some(k=>snapshot[k]!==inputTarget[k])){respond(null);return false;}
    respond({x,y,width:innerWidth,height:innerHeight});return false;
  });
  function remove() {overlay?.remove();overlay=null;badge?.remove();badge=null;}
  function show(player,video) {
    const root=document.fullscreenElement || document.documentElement;
    if(overlay?.parentElement!==root)remove();
    if(!overlay) {
      overlay=document.createElement('iframe');
      overlay.src=api.runtime.getURL('overlay.html');
      overlay.title='Adreplacer documentary';
      overlay.setAttribute('aria-label','Documentary playing during video advertisement');
      overlay.setAttribute('tabindex','-1');
      overlay.setAttribute('allow','autoplay');
      overlay.referrerPolicy='no-referrer';
      root.appendChild(overlay);
    }
    showBadge(video);
    const r=video.getBoundingClientRect();
    overlay.style.cssText=`position:fixed!important;left:${r.left}px!important;top:${r.top}px!important;width:${r.width}px!important;height:${r.height}px!important;border:0!important;z-index:2147483646!important;pointer-events:none!important;background:#000!important;`;
  }
  function showBadge(video) {
    const root=document.fullscreenElement || document.documentElement;
    if(!badge){badge=document.createElement('div');root.appendChild(badge);}
    badge.textContent=`Adreplacer ${version} · ${skipStatus}`;
    const r=video.getBoundingClientRect();
    badge.style.cssText=`position:fixed!important;left:${r.left+12}px!important;top:${r.top+12}px!important;z-index:2147483647!important;pointer-events:none!important;background:#111e!important;color:white!important;font:13px sans-serif!important;padding:6px 10px!important;border-radius:5px!important;`;

  }
  async function tick() {
    if(pending || stopped)return;
    pending=true;
    try {
      const state=inspect();
      if(needsReset || (overlay && (!overlay.isConnected || overlay.parentElement!==(document.fullscreenElement || document.documentElement)))){
        remove();
        await api.runtime.sendMessage({type:'tick',document:documentId,ad:false});
        needsReset=false;confirmed=0;return;
      }
      confirmed=state.ad?confirmed+1:0;
      if(!state.ad){remove();skipAttempts=0;skipFailed=false;}
      const reply=await api.runtime.sendMessage({type:'tick',document:documentId,ad:confirmed>=2});
      // Recheck after asynchronous work: never cover content after an ad ended.
      const fresh=inspect();
      skipStatus='Documentary playing';
      if(fresh.site==='youtube' && fresh.ad){
        const button=AdreplacerSites.skipButton(fresh.player,visible);
        skipStatus=!reply?.active?'Replacement paused · check desktop/companion connection':!reply.auto_skip?'Auto-skip is off':!button?'Waiting for a Skip button':'Skip button found';
        if(reply?.active && reply.auto_skip && button){
          if(performance.now()-lastSkip>2000){
            lastSkip=performance.now();skipAttempts++;skipFailed=false;
            try{
              skipMethod=reply.skip_mode==='browser'?'browser input':skipAttempts===1?'click':'press/release';
              if(reply.skip_mode==='browser'){
                const result=await api.runtime.sendMessage({type:'browser-skip',document:documentId});
                skipFailed=!result?.attempted;
                if(skipFailed)skipStatus=result?.error || 'Browser Skip failed';
              }
              else if(skipAttempts===1)button.click();
              else {
                const valid=()=>{const now=inspect();return now.site==='youtube'&&now.ad&&AdreplacerSites.skipButton(now.player,visible)===button;};
                skipFailed=!AdreplacerSites.pressSkip(button,valid);
              }
            }catch{skipFailed=true;skipStatus='Browser Skip connection failed';}
          }
          skipStatus=skipFailed?(skipMethod==='browser input'?skipStatus:'Skip click failed'):skipAttempts?`Skip ${skipMethod} attempted (${skipAttempts}) · ad still showing`:'Skip button found · waiting to retry';
        }
      }
      // A click attempt alone does not end the break. Verify the player state.
      const after=inspect();
      if(reply?.active && after.ad) show(after.player,after.video);
      else {
        remove();
        if(after.site==='youtube' && after.ad) showBadge(after.video);
      }
    } catch {remove();needsReset=true;} finally {pending=false;}
  }
  setInterval(tick,350);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)remove();void tick();});
  window.addEventListener('pageshow',event=>{if(event.persisted){stopped=false;needsReset=true;confirmed=0;void tick();}});
  window.addEventListener('pagehide',()=>{stopped=true;remove();void api.runtime.sendMessage({type:'tick',document:documentId,ad:false}).catch(()=>{});});
})();
