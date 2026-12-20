import {useEffect,useRef,useState} from 'react';
import {api} from '../api.js';
import {useAuth} from '../AuthContext.jsx';

let scriptPromise;
function loadGoogle(){
  if(window.google?.accounts?.id)return Promise.resolve();
  if(!scriptPromise)scriptPromise=new Promise((resolve,reject)=>{const script=document.createElement('script');script.src='https://accounts.google.com/gsi/client';script.async=true;script.onload=resolve;script.onerror=()=>{scriptPromise=null;script.remove();reject(new Error('Google sign-in could not load. Please use email or try again.'));};document.head.appendChild(script);});
  return scriptPromise;
}
export default function GoogleSignIn({onComplete,register=false,connecting=false}){
  const {fetchMe}=useAuth();
  const container=useRef(null),complete=useRef(onComplete);
  complete.current=onComplete;
  const [message,setMessage]=useState('Loading Google sign-in…');
  const [configured,setConfigured]=useState(null);
  const [retry,setRetry]=useState(0),[busy,setBusy]=useState(false);
  useEffect(()=>{
    let active=true;
    const initialize=async()=>{
      try{
        const cfg=await api('/auth/google/config/');
        if(!active)return;
        setConfigured(cfg.enabled);
        if(!cfg.enabled){setMessage('Google sign-in is coming soon. Email sign-in and registration remain available.');return;}
        await loadGoogle();if(!active)return;
        const challenge=await api('/auth/google/challenge/');if(!active)return;
        window.google.accounts.id.initialize({client_id:cfg.client_id,nonce:challenge.nonce,auto_select:false,callback:async result=>{
          if(!active)return;setBusy(true);
          try{const response=await api('/auth/google/',{method:'POST',body:{credential:result.credential}});if(!active)return;await fetchMe();complete.current?.(response.user);}
          catch(e){if(active){setMessage(e.message);container.current?.replaceChildren();}}
          finally{if(active)setBusy(false);}
        }});
        container.current.replaceChildren();
        window.google.accounts.id.renderButton(container.current,{theme:'outline',size:'large',text:register?'signup_with':'continue_with',shape:'rectangular',width:Math.max(200,Math.min(340,container.current.clientWidth))});
        setMessage('');
      }catch(e){if(active)setMessage(e.message);}
    };
    initialize();return()=>{active=false;};
  },[register,fetchMe,retry]);
  return <div className="rc-google-signin">{configured===false&&<button className="rc-button" type="button" disabled style={{width:'100%'}}>Continue with Google</button>}<div ref={container} aria-label={connecting?'Connect your Google account':'Google sign-in'} style={busy?{pointerEvents:'none',opacity:.5}:undefined}/>{busy&&<p role="status">Completing Google sign-in…</p>}{message&&<p role="status">{message}</p>}{message&&!message.includes('coming soon')&&!message.includes('Loading')&&<button className="rc-text-button" onClick={()=>setRetry(v=>v+1)}>Try Google again</button>}</div>;
}
