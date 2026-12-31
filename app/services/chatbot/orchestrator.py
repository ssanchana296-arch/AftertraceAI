import json,re
from functools import lru_cache
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.services.phase2.query_filters import normalize
from app.services.phase2.engine import backward_chain
from app.services.phase2.knowledge_base import RULES,facts_for
from .authorization import resolve_scope, scope_signature
from .record_queries import MODELS,query
from .redactor import redact
from .logic import facts_for_row, forward_chain, backward_chain as goal_chain, resolution
from .table_results import table_result
from .structured import parse_age, age_matches, explain_candidate
from .encryption import encrypt,decrypt
from .retention import purge
from . import case_queries
from cryptography.fernet import InvalidToken
from app.models.governance import ChatSession,ChatMessage
from fastapi import HTTPException
@lru_cache(maxsize=1)
def index():
    phrases=['missing people disappeared persons','unidentified bodies remains corpse','reference dna missing genetic sample','forensic dna unidentified genetic sample','matches candidates correlation','evidence exhibits files','sightings observations witnesses','tasks assignments duties','investigations cases dossiers']
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5));return v,v.fit_transform(phrases)
def intent(q):
    q=re.sub(r'\bmissing (children|people|person)\b','missing persons',q)
    q=re.sub(r'\bunidentified (bodies|persons|people)\b','unidentified remains',q)
    direct=next((k for k in MODELS if k in q),None)
    if direct:return direct
    v,m=index();scores=cosine_similarity(v.transform([q]),m)[0];return list(MODELS)[scores.argmax()] if scores.max()>=.25 else None
def slots(q):
    out={}
    if re.search(r"\bactive (?:cases|investigations)\b|investigations are active",q):out["investigation_status"]="active"
    if 'score' not in q and '%' not in q and (age:=parse_age(q)):out['age_condition']=age
    for key,pattern in [('term',r'\bid\s*[:=]\s*([\w-]+)'),('location',r'\b(?:in|to)\s+([a-z][a-z ]+?)(?=\s+(?:with|aged|above|below|after|before)\b|$)'),('age',r'\b(?:age|aged)\s*(\d+)\s*[-–]\s*(\d+)'),('score',r'\b(?:score\s*)?above\s*(\d+)\s*%'),('after',r'\bafter\s*(\d{4}-\d{2}-\d{2})'),('before',r'\bbefore\s*(\d{4}-\d{2}-\d{2})')]:
        m=re.search(pattern,q,re.I)
        if m:out[key]=list(map(int,m.groups())) if key=='age' else int(m.group(1)) if key=='score' else m.group(1).strip()
    return out
def filter_rows(rows,s):
    def ok(r):
        if s.get("age_condition") and not age_matches(r,s["age_condition"]):return False
        if 'location' in s and not any(s['location'].casefold() in str(r.get(k) or '').casefold() for k in ('district','state','location','last_seen_location','discovery_location')):return False
        if 'age' in s:
            lo=r.get('age_min',r.get('estimated_age_min'));hi=r.get('age_max',r.get('estimated_age_max'))
            if lo is None or hi is None or hi<s['age'][0] or lo>s['age'][1]:return False
        if 'score' in s and (r.get('adjusted_compatibility') is None or r['adjusted_compatibility']<=s['score']):return False
        date=next((r.get(k) for k in ('last_seen_date','discovery_date','observed_at','collection_date') if r.get(k)),None)
        if 'after' in s and (not date or date[:10]<=s['after']):return False
        if 'before' in s and (not date or date[:10]>=s['before']):return False
        return True
    return [r for r in rows if ok(r)]
def answer(db,actor,question,case_id=None,session_id=None):
    investigation_id,links=resolve_scope(db,actor,case_id);purge(db,30)
    s=db.get(ChatSession,session_id) if session_id else None
    mode='private' if case_id else 'global'
    if session_id and (not s or s.user_id!=actor or s.scope!=mode):raise HTTPException(403,'Invalid session')
    if not s:s=ChatSession(user_id=actor,investigation_id=investigation_id,scope=mode,context={});db.add(s);db.flush()
    try:
        context=json.loads(decrypt(s.context['encrypted'])) if s.context and 'encrypted' in s.context else {}
    except (InvalidToken,ValueError,KeyError,TypeError):
        raise HTTPException(409,'Saved conversation cannot be decoded. Start a new conversation; preserve your original encryption key.')
    if session_id and context.get('scope_id')!=case_id:raise HTTPException(403,'Invalid session scope')
    signature=scope_signature(links)
    if 'link_signature' in context and context['link_signature']!=[list(x) for x in signature or []] and case_id:
        raise HTTPException(409,'Case links changed. Start a new conversation to use the current case scope.')
    q=normalize(question)
    follow=q in ('why?','why','count them','show them') or q.startswith(('filter those','only show those','only those','sort them','explain #'))
    case_action=None
    if case_id:
        explicit_kind,case_action=case_queries.select_intent(q,links,case_id,context)
        if follow and q in ('why','why?') and context.get('kind')=='matches':case_action='explain_match'
        if q.startswith('explain #') and context.get('kind')=='matches':
            case_action='explain_match';q=q.replace('explain #','explain candidate #',1)
        kind=explicit_kind or (context.get('kind') if follow else intent(q))
    else:kind=context.get('kind') if follow else intent(q)
    filters={**(context.get('filters',{}) if follow else {}),**slots(case_queries.clean_question(q) if case_id else q)}
    if case_id and kind=='matches' and 'age_condition' in filters:
        filters.pop('age_condition')
        score=re.search(r'\b(?:above|over)\s*(\d+)\b',q)
        if score:filters['score']=int(score[1])
    def save(text,status,proof,structured=None,extra=None):
        ctx={'kind':kind,'filters':filters,'scope_id':case_id}
        if case_id:ctx.update(link_signature=signature,case_action=case_action,**(extra or {}))
        s.context={'encrypted':encrypt(json.dumps(ctx))}
        db.add_all([ChatMessage(session_id=s.id,role='user',content=encrypt(question)),ChatMessage(session_id=s.id,role='assistant',content=encrypt(json.dumps({'answer':text,'proof':proof,'structured':structured})))])
        return dict(session_id=s.id,answer=text,intent=kind or case_action or 'clarify',status=status,proof=proof,structured=structured)
    if case_id and case_action:
        text,status,proof,structured,extra=case_queries.respond(db,case_action,q,links,case_id,filters,context)
        return save(text,status,proof,structured,extra)
    proof=[]; structured=None
    if not kind:text='Specify a record type: '+', '.join(MODELS);status='clarification'
    else:
        ordinary=not any(x in q for x in ('why','explain','requires review','require review','proof by contradiction','backward chaining','forward chaining','compare','summar'))
        if ordinary:
            structured=table_result(db,kind,links,case_id,filters)
            count=structured['total_count'];text=f'{count} matching records' if count else case_queries.NO_DATA;status='answered' if count else 'no_data'
            if any(x in q for x in ('count','how many')):structured={**structured,'response_type':'number','rows':[]}
            return save(text,status,[],structured)
        rows=filter_rows(query(db,kind,links,case_id,filters.get('term')),filters)
        if kind=='matches':rows.sort(key=lambda r:(r.get('adjusted_compatibility') is not None,r.get('adjusted_compatibility') or 0),reverse=True)
        proof=[{'table':kind,'record_id':r['id']} for r in rows[:100]]
        if kind=='matches' and rows and ('why' in q or 'explain' in q):
            detail=explain_candidate(db,rows[0]);proof=[detail];text=json.dumps(detail,ensure_ascii=False)
        elif kind=='matches' and rows and any(x in q for x in ('strongest','highest','best match')):text=json.dumps(redact(rows[0]),ensure_ascii=False)
        elif rows and any(x in q for x in ('requires review','require review','proof by contradiction','backward chaining','forward chaining')):
            proof=[]
            for row in rows[:20]:
                facts=facts_for_row(row);goal=('requires_review',row['id'])
                if 'proof by contradiction' in q: result=resolution(goal,facts)
                elif 'backward chaining' in q: result=goal_chain(goal,facts)
                else: result=list(forward_chain(facts).values())
                proof.append({'record_id':row['id'],'trace':result})
            text=json.dumps(proof,ensure_ascii=False)
        elif q in ('why','why?'):
            facts=facts_for(rows);proof.extend(backward_chain(('review_timeline','?pair'),facts,RULES));text=json.dumps(proof) if proof else 'No matching record found in uploaded datasets'
        elif not rows:text='No matching record found in uploaded datasets'
        elif any(x in q for x in ('count','how many')):text=str(len(rows))+' records'
        else:text=json.dumps([redact(r) for r in rows[:20]],ensure_ascii=False)
        status='answered' if rows else 'no_data'
    return save(text,status,proof)
