'use strict';
const api=globalThis.browser || chrome;
const video=document.querySelector('video'), caption=document.querySelector('#caption');
let film='',busy=false,desiredPlaying=false,failed=false,playSucceeded=false,lastTime=-1,lastAdvance=0;
video.muted=true;
async function poll(){
  if(busy)return;busy=true;
  try {
    const now=performance.now();
    if(video.currentTime>lastTime+.01){lastAdvance=now;lastTime=video.currentTime;}
    const progressing=playSucceeded && !video.paused && now-lastAdvance<1000;
    const ready=!!film && !failed && !video.error && video.readyState >= (desiredPlaying?3:2) && (!desiredPlaying || progressing) && document.visibilityState==='visible';
    const state=await api.runtime.sendMessage({type:'renderer',film,ready});
    if(!state?.active || state.error){video.pause();caption.textContent='Waiting for desktop connection';return;}
    if(state.film && film!==state.film){
      film=state.film;failed=false;playSucceeded=false;lastTime=-1;lastAdvance=0;
      video.pause();video.src=state.media;video.load();
      caption.textContent=state.title+'\n'+state.credit;
    }
    desiredPlaying=state.playing;
    if(failed){video.pause();caption.textContent='Overlay playback failed. Audio restored; restart replacement to retry.';return;}
    if(video.readyState>=1 && Math.abs(video.currentTime-state.position)>.65){video.currentTime=state.position;lastTime=state.position;}
    if(state.playing){
      try{await video.play();playSucceeded=true;}
      catch(error){
        failed=true;playSucceeded=false;video.pause();
        await api.runtime.sendMessage({type:'renderer',film,ready:false});
        caption.textContent='Overlay playback failed. Audio restoration requested.';
      }
    }else{video.pause();playSucceeded=false;}
  }catch{video.pause();playSucceeded=false;caption.textContent='Desktop connection interrupted';}finally{busy=false;}
}
setInterval(poll,300);void poll();
