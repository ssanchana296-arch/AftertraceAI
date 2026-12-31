from fastapi import APIRouter,Depends
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.forensic import Investigation
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.get('/')
def records(db=Depends(get_db),uid=Depends(actor),page:int=1,page_size:int|None=None):
    authorize(db,uid,'read');q=select(Investigation)
    if hasattr(Investigation,'deleted_at'):q=q.where(Investigation.deleted_at.is_(None))
    if page<1 or (page_size is not None and not 1<=page_size<=1000):raise ValueError('Invalid pagination')
    q=q.order_by(next(iter(q.column_descriptions))['entity'].id)
    if page_size is not None:q=q.offset((page-1)*page_size).limit(page_size)
    return [snapshot(x) for x in db.scalars(q)]

from app.services.mutation import mutate_workflow
@router.post('/')
def create(body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,Investigation,None,'create',body);db.commit();return snapshot(obj)
@router.patch('/{record_id}/{action}')
def change(record_id:str,action:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,Investigation,record_id,action,body);db.commit();return snapshot(obj)

from app.models.forensic import CaseRelationship
from app.services.chatbot.authorization import resolve_scope
from app.services.chatbot.record_queries import query
@router.get('/{record_id}/relationships')
def relationships(record_id:str,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read')
    return [snapshot(x) for x in db.scalars(select(CaseRelationship).where(CaseRelationship.investigation_id==record_id,CaseRelationship.deleted_at.is_(None)))]
@router.post('/{record_id}/relationships')
def link(record_id:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,CaseRelationship,None,'create',{**body,'investigation_id':record_id});db.commit();return snapshot(obj)
@router.patch('/{record_id}/relationships/{link_id}/{action}')
def edit_link(record_id:str,link_id:str,action:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=db.get(CaseRelationship,link_id)
    if not obj or obj.investigation_id!=record_id or 'investigation_id' in body:raise ValueError('Invalid relationship')
    obj=mutate_workflow(db,uid,CaseRelationship,link_id,action,body);db.commit();return snapshot(obj)
@router.get('/{record_id}/candidates')
def candidates(record_id:str,db=Depends(get_db),uid=Depends(actor)):
    _,links=resolve_scope(db,uid,record_id);return query(db,'matches',links,record_id)
