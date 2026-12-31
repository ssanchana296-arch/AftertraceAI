import {useEffect,useMemo,useRef,useState,type PointerEvent as ReactPointerEvent,type KeyboardEvent} from 'react';
import {Link} from 'react-router-dom';
import {useQuery} from '../api/client';
import {Row,show,label} from '../types/api';
import {Status} from './shared';
import {Icon} from './WorkbenchIcon';

type Point={x:number;y:number};
type Tone='cyan'|'green'|'amber'|'red'|'neutral';
type Node={id:string;type:string;title:string;sub:string;detail:string;icon:string;tone:Tone;x:number;y:number;recordId?:string;recordKind?:'missing_persons'|'unidentified_remains';pair?:Row;agreement?:Row;route?:string};
type Edge={id:string;a:string;b:string;text:string;tone:Tone;vertical?:boolean};
const W=960,H=520,NW=236,NH=88;
const compact=(s:unknown,n=25)=>{const value=String(s??'Not recorded');return value.length>n?value.slice(0,n-1)+'…':value};
const pct=(v:unknown,coverage=false)=>typeof v==='number'?(v*(coverage?100:1)).toFixed(1)+'%':'Not available';
const flags=(r:Row)=>Array.isArray(r.flags)?r.flags.map(String).filter(x=>!x.startsWith('INPUT_HASH:')):[];
const toneFor=(r:Row):Tone=>r.state==='exclusion'?'red':r.state==='investigator_confirmed_identification'?'green':r.state==='insufficient_information'?'neutral':'amber';
const agreementTone=(value:unknown):Tone=>value==='EXACT_MATCH'||value==='PARTIAL_MATCH'?'green':value==='CONFLICT'||value==='HARD_EXCLUSION'?'red':'neutral';
const recordLabel=(record:Row|undefined,id:string)=>record?String(record.full_name||record.source_record_id||record.body_part_or_type||id):id;
const recordMeta=(record:Row|undefined)=>record?[record.sex,record.age_min??record.estimated_age_min,record.last_seen_location??record.discovery_location??record.district].filter(x=>x!==null&&x!==undefined&&x!=='').map(String).join(' · ')||'Recorded attributes': 'Open record for details';

function GraphCanvas({nodes,edges,selected,onSelect,expanded,onExpand,footer,heading}:{nodes:Node[];edges:Edge[];selected:string;onSelect:(id:string)=>void;expanded:boolean;onExpand:()=>void;footer:React.ReactNode;heading:string}){
 const [zoom,Z]=useState(1),[pan,P]=useState<Point>({x:0,y:0}),[positions,Pos]=useState<Record<string,Point>>({});
 const svg=useRef<SVGSVGElement>(null);
 const drag=useRef<{id:string|null;last:Point;pointer:number}|null>(null);
 const key=nodes.map(n=>n.id).join('|');
 useEffect(()=>{Pos({});P({x:0,y:0});Z(1)},[key]);
 const nodeById=useMemo(()=>new Map(nodes.map(n=>[n.id,n])),[nodes]);
 const connected=useMemo(()=>new Set([selected,...edges.filter(e=>e.a===selected||e.b===selected).flatMap(e=>[e.a,e.b])]),[selected,edges]);
 const location=(n:Node)=>positions[n.id]||{x:n.x,y:n.y};
 const point=(x:number,y:number)=>{const el=svg.current;const m=el?.getScreenCTM();return m?new DOMPoint(x,y).matrixTransform(m.inverse()):{x,y}};
 const changeZoom=(next:number,center:Point={x:W/2,y:H/2})=>{const v=Math.max(.35,Math.min(2.6,next));P(p=>({x:center.x-(center.x-p.x)*v/zoom,y:center.y-(center.y-p.y)*v/zoom}));Z(v)};
 useEffect(()=>{const el=svg.current;if(!el)return;const wheel=(e:WheelEvent)=>{e.preventDefault();changeZoom(zoom*(e.deltaY>0?.9:1.1),point(e.clientX,e.clientY))};el.addEventListener('wheel',wheel,{passive:false});return()=>el.removeEventListener('wheel',wheel)},[zoom]);
 const fit=()=>{if(!nodes.length)return;const xs=nodes.map(n=>location(n).x),ys=nodes.map(n=>location(n).y);const minX=Math.min(...xs),minY=Math.min(...ys),maxX=Math.max(...xs)+NW,maxY=Math.max(...ys)+NH;const z=Math.min(1.45,(W-52)/(maxX-minX),(H-52)/(maxY-minY));Z(z);P({x:(W-(maxX-minX)*z)/2-minX*z,y:(H-(maxY-minY)*z)/2-minY*z})};
 const reset=()=>{Pos({});P({x:0,y:0});Z(1)};
 function begin(e:ReactPointerEvent<SVGElement>,id:string|null){if(e.button!==0)return;e.stopPropagation();if(id)onSelect(id);drag.current={id,last:point(e.clientX,e.clientY),pointer:e.pointerId};svg.current?.setPointerCapture(e.pointerId)}
 function move(e:ReactPointerEvent<SVGSVGElement>){const d=drag.current;if(!d||d.pointer!==e.pointerId)return;const now=point(e.clientX,e.clientY),dx=now.x-d.last.x,dy=now.y-d.last.y;d.last=now;if(!d.id){P(p=>({x:p.x+dx,y:p.y+dy}));return}const n=nodeById.get(d.id);if(!n)return;Pos(p=>{const prev=p[n.id]||n;return {...p,[n.id]:{x:prev.x+dx/zoom,y:prev.y+dy/zoom}}})}
 const finish=()=>{drag.current=null};
 function keySelect(e:KeyboardEvent<SVGGElement>,id:string){if(e.key==='Enter'||e.key===' '){e.preventDefault();onSelect(id)}}
 return <section className="graph-panel">
  <div className="graph-toolbar"><div className="graph-heading"><Icon name="link" size={17}/><div><strong>{heading}</strong><small>{nodes.length} visible nodes · {edges.length} connections</small></div></div><div className="graph-controls"><button title="Zoom out" aria-label="Zoom out" onClick={()=>changeZoom(zoom/1.18)}><Icon name="minus"/></button><span className="zoom-value" data-testid="graph-zoom">{Math.round(zoom*100)}%</span><button title="Zoom in" aria-label="Zoom in" onClick={()=>changeZoom(zoom*1.18)}><Icon name="plus"/></button><span className="control-divider"/><button title="Fit to view" aria-label="Fit to view" onClick={fit}><Icon name="fit"/></button><button title="Reset visual layout" aria-label="Reset visual layout" onClick={reset}><Icon name="reset"/></button><button title={expanded?'Exit expanded view':'Expand workspace'} aria-label={expanded?'Exit expanded view':'Expand workspace'} aria-pressed={expanded} onClick={onExpand}><Icon name="expand"/></button></div></div>
  <div className="graph-canvas">
   <svg ref={svg} className="forensic-graph" viewBox={`0 0 ${W} ${H}`} aria-label={heading} onPointerDown={e=>begin(e,null)} onPointerMove={move} onPointerUp={finish} onPointerCancel={finish} onLostPointerCapture={finish}>
    <defs><pattern id="scientific-grid" width="28" height="28" patternUnits="userSpaceOnUse"><path d="M28 0H0V28" fill="none" stroke="#1B2832" strokeWidth="1"/></pattern></defs>
    <rect width={W} height={H} fill="url(#scientific-grid)" className="graph-grid"/>
    <g transform={`translate(${pan.x} ${pan.y}) scale(${zoom})`}>
     {edges.map((e,i)=>{const a=nodeById.get(e.a),b=nodeById.get(e.b);if(!a||!b)return null;const p=location(a),q=location(b);
       let x1=p.x+NW,y1=p.y+NH/2,x2=q.x,y2=q.y+NH/2;
       if(e.vertical){x1=p.x+NW/2;y1=p.y+NH;x2=q.x+NW/2;y2=q.y}
       else if(q.x<p.x){x1=p.x;y1=p.y+NH/2;x2=q.x+NW;y2=q.y+NH/2}
       const path=e.vertical?`M${x1} ${y1}C${x1} ${(y1+y2)/2},${x2} ${(y1+y2)/2},${x2} ${y2}`:`M${x1} ${y1}C${(x1+x2)/2} ${y1},${(x1+x2)/2} ${y2},${x2} ${y2}`;
       const active=selected===e.a||selected===e.b;
       return <g className={`graph-edge tone-${e.tone} ${active?'edge-active':selected?'edge-muted':''}`} key={e.id} data-testid="relationship-edge"><path d={path} pathLength="1" className="relationship-path" style={{animationDelay:`${160+i*55}ms`}}/><circle cx={x1} cy={y1} r="3"/><circle cx={x2} cy={y2} r="3"/>{active&&<path d={path} pathLength="1" className="edge-emphasis"/>}<g className="edge-label" transform={`translate(${(x1+x2)/2} ${(y1+y2)/2})`}><rect x={-Math.max(30,e.text.length*3.2)} y="-10" width={Math.max(60,e.text.length*6.4)} height="20" rx="3"/><text textAnchor="middle" dy="4">{e.text}</text></g></g>
     })}
     {nodes.map((n,i)=>{const p=location(n),active=n.id===selected;return <g key={n.id} transform={`translate(${p.x} ${p.y})`}><g className={`graph-node tone-${n.tone} ${active?'node-selected':!connected.has(n.id)?'node-muted':''}`} role="button" tabIndex={0} aria-label={`${n.type}: ${n.title}`} aria-pressed={active} data-testid="graph-node" onPointerDown={e=>begin(e,n.id)} onKeyDown={e=>keySelect(e,n.id)} onClick={()=>onSelect(n.id)} style={{animationDelay:`${Math.min(i,6)*65}ms`}}>
      <title>{n.type} — {n.title} — {n.sub} — {n.detail}</title><rect className="node-body" width={NW} height={NH} rx="5"/><rect className="node-accent" width="3" height={NH} rx="1.5"/>
      <g transform="translate(13 12)" className="node-icon"><rect width="25" height="25" rx="3"/><g transform="translate(4 4)"><Icon name={n.icon} size={17}/></g></g>
      <text className="node-kind" x="46" y="21">{compact(n.type,28)}</text><text className="node-title" x="46" y="37">{compact(n.title,25)}</text>
      <path d="M13 49H223" className="node-rule"/><text x="13" y="64" className="node-id">{compact(n.sub,31)}</text><text x="13" y="79" className="node-detail">{compact(n.detail,35)}</text>
      <circle className="port" cx="0" cy={NH/2} r="3.8"/><circle className="port" cx={NW} cy={NH/2} r="3.8"/>
     </g></g>})}
    </g>
   </svg>
   <div className="graph-coordinate"><Icon name="target" size={14}/> Visual positions only</div><div className="graph-instructions">Drag nodes · drag canvas to pan · scroll to zoom</div>
  </div>
  <div className="graph-footer">{footer}</div>
 </section>
}

function Score({title,value,coverage=false,tone='cyan'}:{title:string;value:unknown;coverage?:boolean;tone?:Tone}){const width=typeof value==='number'?Math.max(0,Math.min(100,value*(coverage?100:1))):null;return <div className={`score-row tone-${tone}`}><div className="line"><small>{title}</small><strong>{pct(value,coverage)}</strong></div>{width!==null&&<div className="score-track"><i style={{width:`${width}%`}}/></div>}</div>}
function RecordLookup({id,kind}:{id:string;kind:'missing_persons'|'unidentified_remains'}){
 const q=useQuery<Record<string,Row[]>>('/search/?q='+encodeURIComponent(id));
 const r=q.data?.[kind==='missing_persons'?'missing persons':'unidentified remains']?.find(x=>x.id===id);
 const attrs=kind==='missing_persons'?['source_record_id','full_name','case_status','age_min','age_max','sex','height_cm','weight_kg','blood_group','last_seen_location','last_seen_date','district','state','distinctive_marks','dental_notes']:['source_record_id','body_part_or_type','case_status','estimated_age_min','estimated_age_max','sex','estimated_height_cm','estimated_weight_kg','blood_group','discovery_location','discovery_date','district','state','distinctive_marks','dental_notes'];
 return <section className="inspector-section"><h3>Recorded attributes</h3><Status {...q}/>{r?<dl className="inspector-attributes">{attrs.filter(k=>k in r).map(k=><div key={k}><dt>{label(k)}</dt><dd>{show(r[k])}</dd></div>)}</dl>:!q.loading&&!q.error?<p>Record detail unavailable.</p>:null}<Link className="action-link" to={`/board/${kind}/${encodeURIComponent(id)}`}>Open source record <Icon name="arrow" size={14}/></Link><Link className="action-link" to={`/case-assistant/${encodeURIComponent(id)}`}>Ask about this case <Icon name="arrow" size={14}/></Link></section>
}
function Inspector({node,pair}:{node:Node;pair:Row}){
 const agreements=useQuery<Row[]>(`/correlations/${pair.id}/agreements`);
 const list=agreements.data||[];const marked=flags(pair);
 const match=list.filter(a=>['EXACT_MATCH','PARTIAL_MATCH'].includes(String(a.status))),conflict=list.filter(a=>['CONFLICT','HARD_EXCLUSION'].includes(String(a.status))),missing=list.filter(a=>a.status==='MISSING_DATA');
 return <aside className="record-inspector"><div className="inspector-header"><Icon name="target"/><strong>Record inspector</strong><span className="badge">Selected</span></div><div className="inspector-content" key={node.id}>
  <div className="inspector-identity"><span className={`record-symbol tone-${node.tone}`}><Icon name={node.icon} size={23}/></span><div><small>{node.type}</small><h2>{node.title}</h2></div></div>
  <code className="identifier">{node.recordId||node.agreement?.id||pair.id}</code>
  {node.agreement&&<section className="inspector-section"><h3>{label(String(node.agreement.attribute))}</h3><dl className="inspector-attributes">{['status','score','weight','left_value','right_value','reason'].map(k=><div key={k}><dt>{label(k)}</dt><dd>{show(node.agreement?.[k])}</dd></div>)}</dl></section>}
  <section className="inspector-section"><div className="line"><h3>Correlation overview</h3><span className={`state-pill tone-${toneFor(pair)}`}>{label(String(pair.state))}</span></div><div className="hero-score"><span>Adjusted compatibility</span><b>{pct(pair.adjusted_compatibility)}</b><div className="score-track"><i style={{width:typeof pair.adjusted_compatibility==='number'?`${pair.adjusted_compatibility}%`:'0%'}}/></div></div><Score title="Raw weighted contribution" value={pair.raw_weighted_contribution}/><Score title="Evidence weight coverage" value={pair.evidence_weight_coverage} coverage tone="green"/><p className="scientific-note"><Icon name="info" size={14}/> Compatibility is not identification.</p></section>
  <section className="inspector-section"><h3>Attribute agreements</h3><Status {...agreements}/>{agreements.data&&<><div className="agreement-summary"><div className="tone-green"><b>{match.length}</b><small>Matches</small></div><div className="tone-red"><b>{conflict.length}</b><small>Conflicts</small></div><div className="tone-neutral"><b>{missing.length}</b><small>Missing</small></div></div>
   {[{title:'Matching attributes',rows:match,tone:'green'},{title:'Contradictions',rows:conflict,tone:'red'},{title:'Missing information',rows:missing,tone:'neutral'}].filter(s=>s.rows.length).map(s=><details className="agreement-group" key={s.title}><summary><span className={`dot tone-${s.tone}`}/>{s.title}<span>{s.rows.length}</span></summary>{s.rows.map(a=><div className="agreement-mini" key={a.id}><b>{label(String(a.attribute))}</b><small>{show(a.status)} · {pct(a.score)}</small><div>{show(a.left_value)} ↔ {show(a.right_value)}</div><small>{show(a.reason)}</small></div>)}</details>)}
  </>}</section>
  {!!marked.length&&<section className="inspector-section"><h3>Recorded flags</h3><div className="flag-list">{marked.map(f=><span className={`badge ${f==='REVIEW_INPUT_CHANGED'?'warning':''}`} key={f}>{f}</span>)}</div></section>}
  {node.recordKind&&node.recordId&&<RecordLookup id={node.recordId} kind={node.recordKind}/>}
  <section className="inspector-section"><h3>Source records &amp; review</h3><Link className="action-link" to={`/board/missing_persons/${String(pair.missing_person_id)}`}>Missing-person dossier <Icon name="arrow" size={14}/></Link><Link className="action-link" to={`/board/unidentified_remains/${String(pair.unidentified_id)}`}>Unidentified-remains dossier <Icon name="arrow" size={14}/></Link><Link className="primary-button action-link" to="/correlations">Open correlation lab <Icon name="arrow" size={15}/></Link></section>
 </div></aside>
}

function CandidateGraph({rows,index,setIndex,expanded,onExpand}:{rows:Row[];index:number;setIndex:(i:number)=>void;expanded:boolean;onExpand:()=>void}){
 const focus=rows[Math.min(index,rows.length-1)];const mp=String(focus.missing_person_id),ub=String(focus.unidentified_id);
 const missing=useQuery<Record<string,Row[]>>('/search/?q='+encodeURIComponent(mp)); const remains=useQuery<Record<string,Row[]>>('/search/?q='+encodeURIComponent(ub));
 const ag=useQuery<Row[]>(`/correlations/${focus.id}/agreements`);
 const mr=missing.data?.['missing persons']?.find(x=>x.id===mp),ur=remains.data?.['unidentified remains']?.find(x=>x.id===ub);
 const [selection,S]=useState('c:'+focus.id);
 useEffect(()=>S('c:'+focus.id),[focus.id]);
 const graph=useMemo(()=>{
  const sameMissing=rows.filter(r=>r.id!==focus.id&&r.missing_person_id===focus.missing_person_id),sameRemains=rows.filter(r=>r.id!==focus.id&&r.unidentified_id===focus.unidentified_id);
  const anchorMissing=sameMissing.length>=sameRemains.length;
  const pairs=[focus,...(anchorMissing?sameMissing:sameRemains).slice(0,2)];
  const nodes:Node[]=[],edges:Edge[]=[];
  const add=(n:Node)=>{if(!nodes.some(x=>x.id===n.id))nodes.push(n)};
  const yy=pairs.length===1?142:pairs.length===2?106:56,spacing=pairs.length===2?190:158;
  pairs.forEach((r,i)=>{
   const y=yy+i*spacing, mid=yy+(pairs.length-1)*spacing/2;
   const a=String(r.missing_person_id),b=String(r.unidentified_id),aRecord=a===mp?mr:undefined,bRecord=b===ub?ur:undefined;
   add({id:'m:'+a,type:'Missing person',title:recordLabel(aRecord,a),sub:String(aRecord?.source_record_id??a),detail:recordMeta(aRecord),icon:'person',tone:'cyan',x:24,y:anchorMissing?mid:y,recordKind:'missing_persons',recordId:a,pair:r});
   add({id:'c:'+r.id,type:'Correlation candidate',title:pct(r.adjusted_compatibility),sub:r.id,detail:label(String(r.state)),icon:'link',tone:toneFor(r),x:362,y,pair:r});
   add({id:'u:'+b,type:'Unidentified remains',title:recordLabel(bRecord,b),sub:String(bRecord?.source_record_id??b),detail:recordMeta(bRecord),icon:'remains',tone:'neutral',x:700,y:anchorMissing?y:mid,recordKind:'unidentified_remains',recordId:b,pair:r});
   edges.push({id:r.id+'-a',a:'m:'+a,b:'c:'+r.id,text:'Association',tone:toneFor(r)},{id:r.id+'-b',a:'c:'+r.id,b:'u:'+b,text:pct(r.adjusted_compatibility),tone:toneFor(r)});
  });
  if(pairs.length===1){
   const visible=ag.data||[];const chosen:Row[]=[];
   for(const group of [['EXACT_MATCH','PARTIAL_MATCH'],['CONFLICT','HARD_EXCLUSION'],['MISSING_DATA']]){const a=visible.find(v=>group.includes(String(v.status)));if(a)chosen.push(a)}
   for(const a of visible){if(chosen.length>=3)break;if(!chosen.some(x=>x.id===a.id))chosen.push(a)}
   chosen.forEach((a,i)=>{
    const x=chosen.length===1?362:chosen.length===2?193+i*338:24+i*338;
    add({id:'a:'+a.id,type:'Attribute agreement',title:label(String(a.attribute)),sub:label(String(a.status)),detail:typeof a.score==='number'?pct(a.score):'Score unavailable',icon:'quality',tone:agreementTone(a.status),x,y:365,pair:focus,agreement:a});
    edges.push({id:'ae:'+a.id,a:'c:'+focus.id,b:'a:'+a.id,text:a.status==='MISSING_DATA'?'Missing':a.status==='CONFLICT'||a.status==='HARD_EXCLUSION'?'Conflict':'Agreement',tone:agreementTone(a.status),vertical:true});
   })
  }
  return {nodes,edges};
 },[focus,rows,mp,ub,mr,ur,ag.data]);
 const selected=graph.nodes.find(n=>n.id===selection)||graph.nodes.find(n=>n.id==='c:'+focus.id)!;
 return <><GraphCanvas {...graph} selected={selected.id} onSelect={S} expanded={expanded} onExpand={onExpand} heading="Forensic link analysis" footer={<><div className="graph-legend"><span><i className="dot tone-amber"/> Candidate</span><span><i className="dot tone-green"/> Agreement</span><span><i className="dot tone-red"/> Conflict</span><span><i className="dot tone-neutral"/> Context / missing</span></div><div className="candidate-pagination"><button disabled={index<=0} onClick={()=>setIndex(index-1)}>Previous</button><span>{index+1}/{rows.length}</span><button disabled={index>=rows.length-1} onClick={()=>setIndex(index+1)}>Next</button></div></>}/><Inspector node={selected} pair={selected.pair||focus}/></>
}
const navNodes:Node[]=[
 {id:'import',type:'Data management',title:'Dataset import',sub:'Open data hub',detail:'Upload and map files',icon:'upload',tone:'cyan',x:24,y:108,route:'/initialize'},
 {id:'registry',type:'Record exploration',title:'Person registry',sub:'Open uploaded records',detail:'Missing persons & remains',icon:'people',tone:'cyan',x:362,y:108,route:'/people'},
 {id:'correlation',type:'Comparative analysis',title:'Correlation lab',sub:'Open candidate review',detail:'Run and examine correlations',icon:'link',tone:'amber',x:700,y:108,route:'/correlations'},
 {id:'general',type:'Intelligence',title:'General assistant',sub:'Database-wide queries',detail:'Query all uploaded records',icon:'chat',tone:'cyan',x:193,y:346,route:'/assistant'},
 {id:'case',type:'Intelligence',title:'Case-specific assistant',sub:'Selected case queries',detail:'Choose a case to investigate',icon:'casechat',tone:'amber',x:531,y:346,route:'/case-assistant'},
];
const navEdges:Edge[]=[{id:'nav1',a:'import',b:'registry',text:'Browse',tone:'neutral'},{id:'nav2',a:'registry',b:'correlation',text:'Review',tone:'neutral'},{id:'nav3',a:'registry',b:'general',text:'Query',tone:'cyan',vertical:true},{id:'nav4',a:'registry',b:'case',text:'Select case',tone:'amber',vertical:true}];
function EmptyGraph({expanded,onExpand,loading}:{expanded:boolean;onExpand:()=>void;loading:boolean}){
 const [id,S]=useState('import');const n=navNodes.find(v=>v.id===id)||navNodes[0];
 return <><GraphCanvas nodes={navNodes} edges={navEdges} selected={id} onSelect={S} expanded={expanded} onExpand={onExpand} heading="Workspace navigation" footer={<span className="graph-empty-note"><Icon name="info" size={16}/>{loading?'Checking for current correlations…':'No current correlation candidates. Connections above represent application navigation only.'}</span>}/>
 <aside className="record-inspector"><div className="inspector-header"><Icon name="target"/><strong>Record inspector</strong></div><div className="inspector-content" key={id}><div className="inspector-empty-marker"><Icon name={n.icon} size={28}/></div><small className="eyebrow">Workspace navigation</small><h2>{n.title}</h2><p>{n.detail}.</p><Link className="primary-button action-link" to={n.route!}>Open workspace <Icon name="arrow"/></Link><section className="inspector-section"><h3>Investigation data</h3><p>No record is selected. When stored candidate relationships are available, the graph will display genuine missing-person and unidentified-remains records and their existing comparison scores.</p><p>Import your datasets and run the correlation engine to populate the analysis canvas.</p><Link className="action-link" to="/initialize">Dataset import <Icon name="arrow" size={15}/></Link><Link className="action-link" to="/correlations">Correlation lab <Icon name="arrow" size={15}/></Link></section></div></aside></>
}
export function LinkWorkbench({rows,loading=false}:{rows:Row[];loading?:boolean}){
 const [expanded,Expand]=useState(false),[index,I]=useState(0);const current=Math.min(index,Math.max(0,rows.length-1));
 useEffect(()=>{if(!expanded)return;const handler=(e:globalThis.KeyboardEvent)=>{if(e.key==='Escape')Expand(false)};window.addEventListener('keydown',handler);return()=>window.removeEventListener('keydown',handler)},[expanded]);
 return <div className={`link-workbench ${expanded?'graph-expanded':''}`}>{rows.length?<CandidateGraph rows={rows} index={current} setIndex={I} expanded={expanded} onExpand={()=>Expand(v=>!v)}/>:<EmptyGraph expanded={expanded} onExpand={()=>Expand(v=>!v)} loading={loading}/>}</div>
}
