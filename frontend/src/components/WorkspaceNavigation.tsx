import {NavLink,useLocation} from 'react-router-dom';
import {Icon} from './WorkbenchIcon';

export const primary=[
 ['/','Overview','overview'],['/people','Person registry','people'],['/investigations','Investigations','folder'],
 ['/correlations','Correlation lab','link'],['/assistant','General Intelligence Assistant','chat'],
 ['/case-assistant','Case-Specific Investigation Assistant','casechat'],['/initialize','Dataset import','upload']
];
export const secondary=[
 ['/cases','Cases relationships','link'],['/dna','DNA evidence','dna'],['/quality','Data quality','quality'],
 ['/upload/missing','Missing persons upload','person'],['/upload/remains','Unidentified bodies upload','remains'],
 ['/upload/dna','DNA upload','upload'],['/evidence','Evidence','evidence'],['/sightings','Investigation sightings','target'],
 ['/tips','Public report review','report'],['/reports','Reports','report'],['/audit','Audit logs','clock'],['/settings','Settings','settings'],
 ['/evaluation','Evaluation archive','chart'],['/search','Global search','search'],['/public-report','Public tip submission','report'],
 ['/users','Users','people'],['/synthetic','Synthetic records','database']
];
export function WorkspaceNavigation({onNavigate}:{onNavigate?:()=>void}){
 const {pathname}=useLocation();
 const render=(items:string[][])=>items.map(([to,name,icon])=><NavLink key={to} to={to} end={to==='/'||to==='/investigations'} onClick={onNavigate}><Icon name={icon}/><span>{name}</span></NavLink>);
 return <nav aria-label="Main navigation">
  <div className="nav-heading">Investigation workspace</div>{render(primary.slice(0,4))}
  <div className="nav-heading">Intelligence</div>{render(primary.slice(4,6))}
  <div className="nav-heading">Data management</div>{render(primary.slice(6))}
  <details className="secondary-nav" open={secondary.some(([to])=>pathname===to)||undefined}><summary><Icon name="menu" size={15}/><span>Additional tools</span><Icon name="down" size={13}/></summary>{render(secondary)}</details>
 </nav>
}
