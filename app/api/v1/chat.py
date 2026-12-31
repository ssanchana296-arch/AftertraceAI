from datetime import timedelta
import json
from cryptography.fernet import InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, union_all, literal, or_, func
from app.api.deps import actor, get_db
from app.db.base import utcnow
from app.schemas.chat import ChatRequest
from app.models.governance import ChatSession, ChatMessage
from app.services.chatbot.orchestrator import answer
from app.services.chatbot.rate_limit import check
from app.services.chatbot.authorization import resolve_scope, scope_signature
from app.services.chatbot.encryption import decrypt
from app.services.chatbot.table_results import table_result

router=APIRouter()

@router.post('/global')
def global_chat(body:ChatRequest,db=Depends(get_db),uid=Depends(actor)):
    check(db,uid);r=answer(db,uid,body.question,None,body.session_id);db.commit();return r

@router.post('/private/{case_id}')
def private_chat(case_id:str,body:ChatRequest,db=Depends(get_db),uid=Depends(actor)):
    resolve_scope(db,uid,case_id)
    check(db,uid);r=answer(db,uid,body.question,case_id,body.session_id);db.commit();return r

def read_context(s):
    try:return json.loads(decrypt(s.context['encrypted'])) if s.context and 'encrypted' in s.context else {}
    except (InvalidToken,ValueError,KeyError,TypeError):
        raise HTTPException(409,'Saved conversation cannot be decoded. Start a new conversation; retain your original encryption key.')

def same_links(ctx,links):
    return 'link_signature' not in ctx or ctx['link_signature']==[list(x) for x in scope_signature(links) or []]


@router.get('/scopes')
def available_scopes(search:str=Query('',max_length=200),page:int=Query(1,ge=1),size:int=Query(100,ge=1,le=500),selected_id:str|None=None,db=Depends(get_db),uid=Depends(actor)):
    """Lightweight, paginated selector; never download entire forensic dossiers."""
    from app.models.forensic import Investigation,MissingPerson,UnidentifiedRemains
    from app.services.audit.logger import authorize
    authorize(db,uid,'read')
    models=((Investigation,'Investigations',Investigation.title,None,(Investigation.status,)),
            (MissingPerson,'Missing persons',MissingPerson.full_name,MissingPerson.source_record_id,(MissingPerson.district,MissingPerson.state)),
            (UnidentifiedRemains,'Unidentified remains',UnidentifiedRemains.body_part_or_type,UnidentifiedRemains.source_record_id,(UnidentifiedRemains.district,UnidentifiedRemains.state)))
    def selections(term=None,identity=None):
        queries=[]
        for model,category,label,source,extra in models:
            q=select(model.id.label('id'),literal(category).label('category'),label.label('name'),(source if source is not None else literal('')).label('source_id')).where(model.deleted_at.is_(None))
            if term:
                fields=[model.id,label,*extra]+([source] if source is not None else [])
                q=q.where(or_(*(c.icontains(term,autoescape=True) for c in fields)))
            if identity:q=q.where(model.id==identity)
            queries.append(q)
        return union_all(*queries).subquery()
    def serialize(row):
        return {'id':row.id,'category':row.category,'label':' · '.join(x for x in (row.source_id,row.name) if x) or row.id}
    u=selections(search.strip())
    rows=[serialize(r) for r in db.execute(select(u).order_by(u.c.category,u.c.name,u.c.id).offset((page-1)*size).limit(size))]
    selected=None
    if selected_id:
        s=selections(identity=selected_id)
        row=db.execute(select(s).limit(1)).first()
        if row:selected=serialize(row)
    return {'rows':rows,'total':db.scalar(select(func.count()).select_from(u)),'selected':selected}

@router.get('/results/{session_id}')
def results(session_id:str,case_id:str|None=None,page:int=Query(1,ge=1),size:int=Query(25,ge=1,le=100),sort:str|None=None,descending:bool=False,search:str=Query('',max_length=200),db=Depends(get_db),uid=Depends(actor)):
    _,links=resolve_scope(db,uid,case_id)
    s=db.get(ChatSession,session_id)
    if not s or s.user_id!=uid or s.scope!=('private' if case_id else 'global'):raise HTTPException(403,'Invalid session')
    ctx=read_context(s)
    if ctx.get('scope_id')!=case_id or not ctx.get('kind'):raise HTTPException(403,'Invalid result scope')
    if not same_links(ctx,links):raise HTTPException(409,'Case links changed; repeat the question in a new conversation')
    if ctx.get('case_action'):raise HTTPException(422,'The last answer is not a paginated result')
    return table_result(db,ctx['kind'],links,case_id,ctx.get('filters',{}),page,size,sort,descending,search)

@router.get('/history')
def history(case_id:str|None=None,db=Depends(get_db),uid=Depends(actor)):
    _,links=resolve_scope(db,uid,case_id)
    sessions=db.scalars(select(ChatSession).where(ChatSession.user_id==uid,ChatSession.scope==('private' if case_id else 'global')).order_by(ChatSession.created_at.desc(),ChatSession.id.desc()))
    warning=None
    for s in sessions:
        try:ctx=read_context(s)
        except HTTPException:
            warning='Some saved conversations cannot be decoded with the current key.'
            continue
        if ctx.get('scope_id')!=case_id:continue
        if not same_links(ctx,links):
            return {'session_id':None,'messages':[],'warning':'Case links changed. Start a new conversation for the current scope.'}
        messages=[]
        try:
            for m in db.scalars(select(ChatMessage).where(ChatMessage.session_id==s.id,ChatMessage.created_at>=utcnow()-timedelta(days=30)).order_by(ChatMessage.created_at,ChatMessage.id)):
                content=decrypt(m.content)
                if m.role=='user':messages.append({'role':'user','text':content})
                elif m.role=='assistant':
                    r=json.loads(content);messages.append({'role':'assistant','text':r['answer'],'response':{'session_id':s.id,'answer':r['answer'],'intent':'historical','status':'saved','proof':r.get('proof',[]),'structured':r.get('structured')}})
        except (InvalidToken,ValueError,KeyError,TypeError):
            return {'session_id':None,'messages':[],'warning':'Saved conversation cannot be decoded. A new conversation can still be started.'}
        if messages:return {'session_id':s.id,'messages':messages}
    return {'session_id':None,'messages':[],'warning':warning}
