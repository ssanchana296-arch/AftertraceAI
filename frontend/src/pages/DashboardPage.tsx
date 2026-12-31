import {LinkWorkbench} from '../components/LinkWorkbench';
import {Row,Summary,kinds,label} from '../types/api';
import {useQuery} from '../api/client';
import {Status} from '../components/shared';
import {Icon} from '../components/WorkbenchIcon';
import {Link} from 'react-router-dom';
export default function DashboardPage(){
 const q=useQuery<Summary>('/dashboard/'),c=useQuery<{candidates:number;investigations:number}>('/dashboard/totals');
 const activity=useQuery<Row[]>('/admin/audit'),graph=useQuery<Row[]>('/correlations/?page=1&page_size=100');
 const routes=['/upload/missing','/upload/remains','/dna','/dna','/evaluation'];
 const metrics=[{name:'Missing persons',value:q.data?.missing_persons?.records,icon:'person',to:'/people'},{name:'Unidentified remains',value:q.data?.unidentified_remains?.records,icon:'remains',to:'/people'},{name:'Reference DNA',value:q.data?.missing_person_dna?.records,icon:'dna',to:'/dna'},{name:'Forensic DNA',value:q.data?.unidentified_person_dna?.records,icon:'dna',to:'/dna'},{name:'Investigations',value:c.data?.investigations,icon:'folder',to:'/investigations'},{name:'Candidate pairs',value:c.data?.candidates,icon:'link',to:'/correlations'}];
 return <div className="dashboard">
  <div className="workbench-title"><div><div className="eyebrow">Investigation workspace</div><h1>Investigation overview</h1></div><div className="quick-actions"><Link to="/assistant" className="subtle-button"><Icon name="chat" size={15}/>General Assistant</Link><Link to="/case-assistant" className="subtle-button"><Icon name="casechat" size={15}/>Case Assistant</Link><Link className="subtle-button" to="/initialize"><Icon name="upload" size={15}/>Import dataset</Link><Link className="primary-button" to="/correlations"><Icon name="link" size={15}/>Correlation lab</Link></div></div>
  <div className="metrics-strip">{metrics.map(({name,value,icon,to},i)=><Link key={name} to={to} style={{animationDelay:`${i*35}ms`}}><span className="metric-icon"><Icon name={icon} size={18}/></span><div><small>{name}</small><strong>{value?.toLocaleString()??'—'}</strong></div></Link>)}</div>
  <Status {...graph}/><Status {...q}/><Status {...c}/>
  <LinkWorkbench rows={graph.data||[]} loading={graph.loading}/>
  <div className="dashboard-bottom"><section className="panel command-inventory"><div className="section-heading"><Icon name="database"/><h2>Forensic record pools</h2><Link to="/initialize">Data hub <Icon name="chevron" size={13}/></Link></div>{kinds.map((k,i)=><Link className="inventory-row" to={routes[i]} key={k}><span>{label(k)}</span><strong>{q.data?.[k]?.records?.toLocaleString()??'—'}</strong><Icon name="chevron" size={13}/></Link>)}</section>
   <section className="panel command-tools"><div className="section-heading"><Icon name="chat"/><h2>Investigation intelligence</h2></div><Link className="assistant-quick" to="/assistant"><span className="record-symbol tone-cyan"><Icon name="chat" size={21}/></span><div><b>General Assistant</b><small>Database-wide intelligence</small></div><Icon name="arrow" size={17}/></Link><Link className="assistant-quick" to="/case-assistant"><span className="record-symbol tone-amber"><Icon name="casechat" size={21}/></span><div><b>Case Assistant</b><small>Selected investigation context</small></div><Icon name="arrow" size={17}/></Link><div className="quick-links">{[['/search','Search records'],['/quality','Data quality'],['/evidence','Evidence registry'],['/audit','Audit logs']].map(([to,name])=><Link key={to} to={to}>{name}<Icon name="chevron" size={13}/></Link>)}</div></section>
   <section className="panel activity-panel"><div className="section-heading"><Icon name="clock"/><h2>Recent recorded activity</h2><Link to="/audit">Audit ledger <Icon name="chevron" size={13}/></Link></div><Status {...activity}/>{(activity.data||[]).length===0&&!activity.loading&&!activity.error&&<p className="empty">No recorded activity.</p>}{(activity.data||[]).slice(0,5).map(r=><div className="activity-row" key={r.id}><span className="activity-dot"/><div><b>{String(r.action??'—')}</b><small>{String(r.entity_type??'—')}</small></div><time>{String(r.created_at??'—').replace('T',' ').slice(0,19)}</time></div>)}</section>
  </div>
 </div>
}
