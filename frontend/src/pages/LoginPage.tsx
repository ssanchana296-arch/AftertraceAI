import {useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {Status} from '../components/shared';
import {Icon} from '../components/WorkbenchIcon';
export default function LoginPage(){
 const {login}=useAuth();const [error,E]=useState(''),[busy,B]=useState(false);
 return <div className="entry-stage">
  <section className="entry-art">
   <div className="entry-brand"><span className="brand-mark"><Icon name="brand" size={32}/></span><div>AFTERTRACE <span>AI</span><small>Forensic intelligence workbench</small></div></div>
   <div className="login-visual" aria-hidden="true"><svg viewBox="0 0 680 410" className="portal-network">
    <defs><pattern id="portal-grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" stroke="#1B2832" fill="none"/></pattern></defs>
    <rect width="680" height="410" fill="url(#portal-grid)"/>
    <g fill="none" strokeWidth="1.7">
     <path className="relationship-path" pathLength="1" stroke="#65B8CC" d="M170 106C250 106 217 204 285 204"/>
     <path className="relationship-path" pathLength="1" stroke="#C8A05D" d="M170 304C245 304 215 204 285 204"/>
     <path className="relationship-path" pathLength="1" stroke="#62B49B" d="M413 204C470 204 450 105 510 105"/>
     <path className="relationship-path" pathLength="1" stroke="#71828F" d="M413 204C470 204 450 304 510 304"/>
    </g>
    {[[38,71,'Record'],[38,269,'Record'],[285,169,'Link analysis'],[510,70,'Attributes'],[510,269,'Context']].map(([x,y,name],i)=><g key={i} className="portal-node" style={{animationDelay:`${i*85}ms`}} transform={`translate(${x} ${y})`}><rect width="132" height="70" rx="5" fill="#18232D" stroke={i===2?'#65B8CC':'#2B3944'}/><rect width="3" height="70" rx="1" fill={i===2?'#65B8CC':i===3?'#62B49B':'#71828F'}/><circle cx="22" cy="22" r="7" stroke="#8D9DA8" fill="none"/><path d="M34 21h74M15 51h99" stroke="#2B3944"/><text x="15" y="42" fill="#DDE6EB" fontSize="12">{name}</text><circle cx="132" cy="35" r="3" fill="#65B8CC"/><circle cx="0" cy="35" r="3" fill="#71828F"/></g>)}
   </svg><small>Abstract interface illustration · not investigation data</small></div>
   <div className="entry-caption"><h1>Forensic intelligence.<br/>Connected records.</h1><p>Investigate, compare and examine your uploaded records within one local workspace.</p></div>
  </section>
  <div className="login-side"><section className="login panel">
   <div className="login-icon"><Icon name="shield" size={24}/></div>
   <div className="eyebrow">Administrator sign-in</div><h1>Welcome back.</h1><p>Sign in to the local forensic workspace.</p>
   <form onSubmit={async e=>{e.preventDefault();const f=new FormData(e.currentTarget);B(true);E('');try{await login(String(f.get('username')),String(f.get('password')))}catch(e){E((e as Error).message)}finally{B(false)}}}>
    <label>Username<input name="username" autoComplete="username" required/></label><label>Password<input name="password" type="password" autoComplete="current-password" required/></label>
    <button className="primary-button" disabled={busy}>{busy?'Signing in…':'Sign in'}<Icon name="arrow"/></button><Status error={error} loading={busy}/>
   </form><div className="login-foot"><span className="offline-indicator"><i/>Local operation</span><span>No external AI services</span></div>
  </section></div>
 </div>
}
