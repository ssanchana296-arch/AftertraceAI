import {Link,useLocation} from 'react-router-dom';
import {ReactNode,useState} from 'react';
import {useAuth} from '../context/AuthContext';
import {WorkspaceNavigation,primary,secondary} from './WorkspaceNavigation';
import {Icon} from './WorkbenchIcon';
export function Layout({children}:{children:ReactNode}){
 const {logout}=useAuth(),{pathname}=useLocation();const [mobile,M]=useState(false);
 const parts=pathname.split('/').filter(Boolean),area=parts[0]||'overview';
 const base=parts[0]==='board'?'/people':parts[0]==='investigations'&&parts[2]==='assistant'?'/case-assistant':('/'+(parts[0]==='upload'?parts.slice(0,2).join('/'):parts[0]||''));
 const title=[...primary,...secondary].find(x=>x[0]===base)?.[1]||'Workspace';
 const context=parts[0]==='board'?parts[2]:parts[0]==='investigations'||parts[0]==='case-assistant'?parts[1]:undefined;
 return <div className="shell">
  <header className="topbar">
   <button className="mobile-menu icon-button" aria-label="Toggle navigation" aria-expanded={mobile} onClick={()=>M(!mobile)}><Icon name="menu"/></button>
   <Link to="/" className="brand"><span className="brand-mark"><Icon name="brand" size={25}/></span><strong>AFTERTRACE <span>AI</span></strong></Link>
   <span className="app-subtitle">Forensic intelligence workbench</span>
   <div className="topbar-tools"><Link className="top-search" to="/search"><Icon name="search" size={16}/><span>Search records</span></Link><div className="offline-indicator"><i/>Offline</div></div>
  </header>
  <div className="page-folio"><Link to="/"><Icon name="overview" size={13}/> Workspace</Link><Icon name="chevron" size={13}/><Link className={!context?'current':''} to={base}>{title}</Link>{context&&<><Icon name="chevron" size={13}/><span className="current breadcrumb-id" title={context}>{context}</span></>}</div>
  <aside className={mobile?'sidebar nav-open':'sidebar'}><WorkspaceNavigation onNavigate={()=>M(false)}/><div className="sidebar-footer"><div className="local-account"><span className="brand-mark"><Icon name="shield" size={17}/></span><div><b>Administrator</b><small>Local workspace</small></div></div><button className="sign-out" onClick={logout}><Icon name="exit" size={16}/>Sign out</button></div></aside>
  <section className="workspace"><main data-area={area}><div className="page-content">{children}</div></main></section>
 </div>
}
