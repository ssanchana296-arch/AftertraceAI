import {useEffect,useState} from 'react';
import {useParams,useNavigate} from 'react-router-dom';
import {useQuery} from '../api/client';
import {Status} from '../components/shared';
import {ChatWindow} from '../components/chat/ChatWindow';
type Choice={id:string;label:string;category:string};
type Choices={rows:Choice[];total:number;selected:Choice|null};
export default function CaseAssistantPage(){
 const {id}=useParams(),navigate=useNavigate();
 const [search,S]=useState(''),[term,Term]=useState(''),[page,P]=useState(1);
 useEffect(()=>{const timer=setTimeout(()=>{Term(search.trim());P(1)},250);return()=>clearTimeout(timer)},[search]);
 const params=new URLSearchParams({search:term,page:String(page),size:'100'});
 if(id)params.set('selected_id',id);
 const q=useQuery<Choices>('/chat/scopes?'+params.toString());
 // Keep a mounted conversation while the selector search is loading, but
 // never retain a previous scope when switching to a different case ID.
 const [selection,SetSelection]=useState<Choice|null>(null);
 useEffect(()=>{if(q.data)SetSelection(q.data.selected)},[q.data]);
 const selected=q.data?.selected?.id===id?q.data?.selected:(q.loading&&selection?.id===id?selection:null),rows=q.data?.rows||[];
 const total=q.data?.total??0,pages=Math.max(1,Math.ceil(total/100));
 return <><div className="eyebrow">INTELLIGENCE / CASE SCOPE</div><h1>Case-Specific Investigation Assistant</h1><p>Ask about one investigation or imported case. Switching cases opens a separate conversation.</p><section className="panel case-picker"><label>Search investigations or cases<input value={search} onChange={e=>S(e.target.value)} placeholder="Name, title, source ID or case UUID"/></label><label>Select case<select value={id||''} onChange={e=>navigate(e.target.value?`/case-assistant/${encodeURIComponent(e.target.value)}`:'/case-assistant')}><option value="">Choose an investigation or case</option>{selected&&!rows.some(r=>r.id===id)&&<option value={selected.id}>{selected.label}</option>}{['Investigations','Missing persons','Unidentified remains'].map(category=><optgroup key={category} label={category}>{rows.filter(r=>r.category===category).map(r=><option key={r.id} value={r.id}>{r.label}</option>)}</optgroup>)}</select></label>{total>100&&<div className="line"><button disabled={q.loading||page<=1} onClick={()=>P(page-1)}>Previous</button><small>Page {page} / {pages} · {total} cases</small><button disabled={q.loading||page>=pages} onClick={()=>P(page+1)}>Next</button></div>}<Status {...q}/></section>{selected&&selected.id===id?<ChatWindow key={selected.id} caseId={selected.id} caseLabel={selected.label}/>:<p className="empty">{q.loading?'Loading available cases…':id?'Case unavailable. Select an active case.':total?'Select a case to begin.':term?'No cases match your search.':'No cases found. Import a dataset or create an investigation first.'}</p>}</>
}
