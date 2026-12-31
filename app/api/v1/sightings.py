from fastapi import APIRouter,Depends
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.forensic import Sighting
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.get('/')
def records(db=Depends(get_db),uid=Depends(actor),page:int=1,page_size:int|None=None):
    authorize(db,uid,'read');q=select(Sighting)
    if hasattr(Sighting,'deleted_at'):q=q.where(Sighting.deleted_at.is_(None))
    if page<1 or (page_size is not None and not 1<=page_size<=1000):raise ValueError('Invalid pagination')
    q=q.order_by(next(iter(q.column_descriptions))['entity'].id)
    if page_size is not None:q=q.offset((page-1)*page_size).limit(page_size)
    return [snapshot(x) for x in db.scalars(q)]

from app.services.mutation import mutate_workflow
@router.post('/')
def create(body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,Sighting,None,'create',body);db.commit();return snapshot(obj)
@router.patch('/{record_id}/{action}')
def change(record_id:str,action:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,Sighting,record_id,action,body);db.commit();return snapshot(obj)
