'use strict';
// Privileged transport. No page-provided method, target, selector or coordinates.
// The only protocol method emitted here is Input.dispatchMouseEvent.
globalThis.AdreplacerInput = (api, {authorize, probe}) => {
  if (!api.debugger) return null;
  let current=null, canceled=false, cancelGeneration=0;
  const lastAttempt=new Map();
  const initialized=api.storage.local.get(['inputCanceled']).then(c=>{canceled=canceled || c.inputCanceled===true;}).catch(()=>{canceled=true;});
  function persistCancel(){
    canceled=true;cancelGeneration++;
    void api.storage.local.set({inputCanceled:true}).catch(()=>{});
  }
  function dispatch(op,type,x,y){
    return api.debugger.sendCommand({tabId:op.context.tabId},'Input.dispatchMouseEvent',
      {type,x,y,button:'left',buttons:type==='mousePressed'?1:0,clickCount:1});
  }
  function cleanup(op){
    if(!op.owned || op.cleanup)return op.cleanup || Promise.resolve();
    op.intentionalDetach=true;
    const actions=[];
    // This is best-effort release, not a guarantee against pointer capture/page handlers.
    if(op.possiblePress)actions.push(Promise.resolve().then(()=>dispatch(op,'mouseReleased',-1,-1)).catch(()=>{}));
    actions.push(Promise.resolve().then(()=>api.debugger.detach({tabId:op.context.tabId})).then(()=>{op.owned=false;}).catch(()=>{persistCancel();}));
    op.cleanup=Promise.allSettled(actions);
    return op.cleanup;
  }
  function abort(tabId){
    if(current && (tabId===undefined || current.context.tabId===tabId)){
      current.canceled=true;
      void cleanup(current);
    }
  }
  api.debugger.onDetach.addListener((source,reason)=>{
    // Honor browser cancellation even if its event arrives after operation retirement.
    if(reason==='canceled_by_user')persistCancel();
    const op=current;
    if(!op || source.tabId!==op.context.tabId)return;
    op.owned=false;op.canceled=true;op.externallyDetached=true;
    if(reason!=='canceled_by_user' && !op.intentionalDetach)persistCancel();
    if(op.finished && current===op)current=null;
  });
  function valid(op){
    if(op.canceled || canceled || Date.now()>op.deadline)throw Error('Browser Skip canceled or timed out');
  }
  function geometry(point){
    return point && ['x','y','width','height'].every(k=>Number.isFinite(point[k])) && point.width>0 && point.height>0 &&
      point.x>=0 && point.y>=0 && point.x<point.width && point.y<point.height;
  }
  async function attempt(context){
    await initialized;
    if(canceled)return {attempted:false,error:'Browser Skip canceled · use Resume automatic Skip in companion settings'};
    if(current)return {attempted:false,error:'Previous browser Skip is still finishing'};
    const now=Date.now();
    if(now-(lastAttempt.get(context.tabId)||-Infinity)<2500)return {attempted:false,error:'Browser Skip retry throttled'};
    lastAttempt.set(context.tabId,now);
    const op={context,nonce:crypto.randomUUID(),deadline:now+1400,canceled:false,owned:false,possiblePress:false};
    current=op;
    let timeout;
    const expired=new Promise(resolve=>{timeout=setTimeout(()=>{
      op.canceled=true;persistCancel();void cleanup(op);
      resolve({attempted:false,error:'Browser Skip timed out · attachment cleanup requested'});
    },1400);});
    const run=(async()=>{
      try{
        await authorize(context);valid(op);
        const first=await probe(context,op.nonce,'locate');valid(op);
        if(!geometry(first))throw Error('Skip target could not be validated');
        await authorize(context);valid(op);
        // Observe the original attach promise even after the outward timeout.
        await api.debugger.attach({tabId:context.tabId},'1.3');
        op.owned=!op.externallyDetached;
        if(op.canceled || canceled){await cleanup(op);throw Error('Browser Skip canceled');}
        await authorize(context);valid(op);
        // Browser warning chrome may resize the viewport on attach. Keep the same
        // button, but establish coordinates only after attachment, then verify again.
        const prepared=await probe(context,op.nonce,'prepare');valid(op);
        if(!geometry(prepared))throw Error('Skip target could not be validated after attach');
        await authorize(context);valid(op);
        const point=await probe(context,op.nonce,'verify');valid(op);
        if(!geometry(point) || ['x','y','width','height'].some(k=>point[k]!==prepared[k]))throw Error('Skip target moved or changed');
        // No additional message round trip between paired press/release.
        op.possiblePress=true;
        await dispatch(op,'mousePressed',point.x,point.y);valid(op);
        await dispatch(op,'mouseReleased',point.x,point.y);
        op.possiblePress=false;valid(op);
        return {attempted:true}; // Ad clearance is confirmed separately by the detector.
      }catch(error){
        return {attempted:false,error:op.canceled?'Browser Skip canceled or timed out':'Browser Skip failed · '+String(error.message||error).slice(0,180)};
      }finally{
        await cleanup(op);
        void Promise.resolve().then(()=>probe(context,op.nonce,'clear')).catch(()=>{});
        clearTimeout(timeout);
        // Keep the global slot occupied until late API outcomes/cleanup settle.
        op.finished=true;
        if(current===op && !op.owned)current=null;
      }
    })();
    return Promise.race([run,expired]);
  }
  async function reset(){
    abort();await initialized;
    if(current?.owned){
      const op=current;op.cleanup=null;await cleanup(op);
      if(op.owned)throw Error('Browser attachment could not be released · close the affected tab before resuming');
      if(op.finished && current===op)current=null;
    }
    if(current?.finished && !current.owned)current=null;
    const generation=cancelGeneration;
    await api.storage.local.set({inputCanceled:false});
    if(generation!==cancelGeneration){
      canceled=true;await api.storage.local.set({inputCanceled:true});
      throw Error('Browser Skip was canceled again while resuming');
    }
    canceled=false;
  }
  return {attempt,abort,reset};
};
