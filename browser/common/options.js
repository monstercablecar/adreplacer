'use strict';
const api=globalThis.browser||chrome;
const status=document.querySelector('#status'),enabled=document.querySelector('#enabled');
async function connect(){try{const r=await api.runtime.sendMessage({type:'bootstrap'});if(r.error)throw Error(r.error);status.textContent=r.paired?'Connected to your local desktop app.':'Use desktop Setup → Prepare companions, or manual pairing below.';}catch(e){status.textContent=e.message+' Start the desktop app and retry.';}}
api.storage.local.get(['enabled','sites']).then(c=>{enabled.checked=c.enabled!==false;document.querySelectorAll('[data-site]').forEach(el=>{el.checked=c.sites?.[el.dataset.site]!==false;});});
document.querySelector('#connect').onclick=connect;void connect();
document.querySelector('#pair').onclick=async()=>{
 status.textContent='Connecting…';try{const r=await api.runtime.sendMessage({type:'pair',token:document.querySelector('#token').value.trim()});if(r.error)throw Error(r.error);document.querySelector('#token').value='';status.textContent='Connected.';enabled.checked=true;}catch(e){status.textContent=e.message;}
};
enabled.onchange=()=>api.runtime.sendMessage({type:'enabled',enabled:enabled.checked});
document.querySelectorAll('[data-site]').forEach(el=>el.onchange=()=>api.runtime.sendMessage({type:'sites',sites:Object.fromEntries([...document.querySelectorAll('[data-site]')].map(input=>[input.dataset.site,input.checked]))}));

if(api.runtime.getManifest().permissions.includes('debugger')){
 document.querySelector('#input-notice').hidden=false;
 const resume=document.querySelector('#resume-input');resume.hidden=false;
 resume.onclick=async()=>{try{const r=await api.runtime.sendMessage({type:'resume-input'});if(r.error)throw Error(r.error);status.textContent='Automatic browser Skip resumed.';}catch(e){status.textContent=e.message;}};
}
