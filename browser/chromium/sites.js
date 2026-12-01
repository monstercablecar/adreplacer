'use strict';
// Experimental services use explicit player-scoped ad labels, never page-wide text.
globalThis.AdreplacerSites = (() => {
  const hosts={
    'www.youtube.com':'youtube',
    'www.primevideo.com':'prime','primevideo.com':'prime','www.amazon.com':'prime',
    'play.hbomax.com':'max','www.hbomax.com':'max','play.max.com':'max','www.max.com':'max',
    'www.hulu.com':'hulu','www.peacocktv.com':'peacock',
    'app.plex.tv':'plex',
    'www.paramountplus.com':'paramount','tubitv.com':'tubi','www.tubitv.com':'tubi'
  };
  const markers='[data-testid*="ad-count"],[data-testid*="ad-timer"],[data-testid*="ad-label"],[data-testid*="ad-badge"],[data-testid*="ad-break"],[data-test*="ad-count"],[data-test*="ad-timer"],.ad-countdown,.ad-counter,.ad-label,.ad-timer,.AdUnitView,.bmpui-ui-admessage-label,[aria-label^="Advertisement"],[aria-label^="Ad "],[aria-live]';
  const players='#movie_player,[data-testid="video-player"],[data-testid="player"],[data-testid="player-container"],#video-player,.video-player,.video-player-container,.bmpui-ui-uicontainer';
  function siteFor(url){
    try{
      const u=new URL(url);
      if(u.protocol!=='https:')return null;
      if(u.hostname==='www.amazon.com'&&!u.pathname.startsWith('/gp/video/'))return null;
      // Plex's hosted app also exposes personal servers and rentals. Only VOD routes qualify.
      if(u.hostname==='app.plex.tv'){
        if(!u.pathname.startsWith('/desktop/'))return null;
        if(!/^#!\/(?:provider|media)\/tv\.plex\.provider\.vod(?:\/|\?)/.test(u.hash))return null;
        const params=new URLSearchParams(u.hash.split('?')[1]||'');
        if(params.get('source')==='store'||params.get('pivot')==='vod.store')return null;
      }
      return hosts[u.hostname]||null;
    }catch{return null;}
  }
  function adLabel(text){
    text=String(text||'').replace(/\s+/g,' ').trim();
    return /^(?:ad(?:vertisement)?\s*\d+\s*(?:of|\/)\s*\d+)(?:\s*[·:|–-]?\s*(?:\d{1,2}:\d{2}|\d+\s*s(?:ec(?:onds)?)?))?$/i.test(text)
      || /^(?:ad(?:vertisement)?|ads? remaining|ad break)\s*[·:|–-]?\s*(?:\d{1,2}:\d{2}|\d+\s*s(?:ec(?:onds)?)?)(?:\s*(?:remaining|left))?$/i.test(text)
      || /^(?:advertisement|commercial break)$/i.test(text);
  }
  function skipButton(player,visible){
    if(!player)return null;
    const usable=b=>visible(b)&&!b.disabled&&b.getAttribute('aria-disabled')!=='true';
    const known=[...player.querySelectorAll('.ytp-skip-ad-button,.ytp-ad-skip-button,.ytp-ad-skip-button-modern,.ytp-ad-skip-button-container button')].filter(usable);
    if(known.length)return known.length===1?known[0]:null;
    // Limit the fallback to actionable controls inside an identified ad player.
    // Exact labels exclude countdowns, Skip intro, and advertiser links.
    const matches=[...player.querySelectorAll('button,[role="button"]')].filter(b=>{
      const label=(b.getAttribute('aria-label')||b.textContent||'').replace(/\s+/g,' ').trim();
      return usable(b)&&/^skip(?:\s+ads?)?$/i.test(label);
    });
    return matches.length===1?matches[0]:null;
  }
  function pressSkip(button,stillValid){
    // A DOM click alone omits press/release events and meaningful coordinates.
    // These remain synthetic events; no debugger or system-input permission is used.
    if(!stillValid())return false;
    const doc=button.ownerDocument,view=doc.defaultView,r=button.getBoundingClientRect();
    const x=r.left+r.width/2,y=r.top+r.height/2;
    const hit=doc.elementFromPoint(x,y);
    if(!hit || (hit!==button&&!button.contains(hit)))return false;
    const base={bubbles:true,cancelable:true,composed:true,view,clientX:x,clientY:y,button:0,detail:1};
    let suppressMouse=false;
    for(const [type,buttons] of [['pointerdown',1],['mousedown',1],['pointerup',0],['mouseup',0],['click',0]]){
      if(!stillValid())return false;
      if(suppressMouse&&(type==='mousedown'||type==='mouseup'))continue;
      const pointer=type.startsWith('pointer');
      if(pointer&&!view.PointerEvent)continue;
      const EventType=pointer?view.PointerEvent:view.MouseEvent;
      const event=new EventType(type,{...base,buttons,...(pointer?{pointerId:1,pointerType:'mouse',isPrimary:true}:{} )});
      const uncanceled=button.dispatchEvent(event);
      // preventDefault is not a rejected click. A canceled pointerdown suppresses
      // compatibility mouse down/up; a canceled mousedown still needs release/click.
      if(type==='pointerdown'&&!uncanceled)suppressMouse=true;
    }
    return true;
  }
  function inspect(doc,visible){
    const site=siteFor(doc.location.href);if(!site)return {site:null,ad:false};
    if(site==='youtube'){
      const player=doc.querySelector('#movie_player'),video=player?.querySelector('video.html5-main-video');
      // An ad end card can keep its enabled Skip control after the media ends.
      // Require both the native ad marker and a visible video; never treat Skip alone as an ad.
      const marked=player&&(player.classList.contains('ad-showing')||player.classList.contains('ad-interrupting'));
      return {site,player,video,ad:!!(marked&&video&&visible(video)&&((!video.paused&&!video.ended)||skipButton(player,visible)))};
    }
    const candidates=[...doc.querySelectorAll('video')].filter(v=>!v.paused&&!v.ended&&visible(v));
    const video=candidates.length===1?candidates[0]:null;
    if(!video || doc.fullscreenElement===video)return {site,ad:false};
    if(site==='plex'){
      const player=video.closest('[class*="Player-fullPlayerContainer-"]');
      if(!player)return {site,video,ad:false};
      const vr=video.getBoundingClientRect();
      // Observed Plex message is in the control bar just below the video, not inside it.
      const ad=[...doc.querySelectorAll('[class*="AdInfoBar-message-"]')].some(el=>{
        if(!visible(el)||el.textContent.trim()!=='Video will play after this advertisement')return false;
        const r=el.getBoundingClientRect();
        return r.left>=vr.left-20&&r.right<=vr.right+20&&r.top>=vr.top&&r.bottom<=vr.bottom+80;
      });
      return {site,video,player,ad};
    }
    let player=video.closest(players);
    if(!player){
      // Find a tight wrapper, not the page body or a sidebar containing unrelated ads.
      const vr=video.getBoundingClientRect();let p=video.parentElement;
      for(let depth=0;p&&depth<4;depth++,p=p.parentElement){
        if(p===doc.body||p===doc.documentElement)break;
        const r=p.getBoundingClientRect();
        if(r.width*r.height<=vr.width*vr.height*1.5&&r.width>=vr.width*.9&&r.height>=vr.height*.9)player=p;
      }
    }
    if(!player)return {site,video,ad:false};
    const vr=video.getBoundingClientRect();
    const ad=[...player.querySelectorAll(markers)].some(el=>{
      if(!visible(el))return false;
      const r=el.getBoundingClientRect();
      const within=r.left>=vr.left-20&&r.right<=vr.right+20&&r.top>=vr.top-20&&r.bottom<=vr.bottom+20;
      return within&&adLabel(el.getAttribute('aria-label')||el.textContent);
    });
    return {site,video,player,ad};
  }
  return {siteFor,adLabel,inspect,skipButton,pressSkip,hosts};
})();
