from fastapi import APIRouter,Depends,Request,HTTPException
from collections import OrderedDict,deque
from threading import Lock
from time import monotonic
_buckets=OrderedDict();_lock=Lock()
def guard(request):
    key=request.client.host if request.client else "unknown";now=monotonic()
    with _lock:
        if key not in _buckets and len(_buckets)>=10000:raise HTTPException(429,"Tip capacity reached")
        bucket=_buckets.setdefault(key,deque())
        while bucket and bucket[0]<=now-60:bucket.popleft()
        if len(bucket)>=5:raise HTTPException(429,"Tip rate limit exceeded")
        bucket.append(now)
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.public_reports import PublicReport
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.get('/')
def records(db=Depends(get_db),uid=Depends(actor),page:int=1,page_size:int|None=None):
    authorize(db,uid,'read');q=select(PublicReport)
    if hasattr(PublicReport,'deleted_at'):q=q.where(PublicReport.deleted_at.is_(None))
    if page<1 or (page_size is not None and not 1<=page_size<=1000):raise ValueError('Invalid pagination')
    q=q.order_by(next(iter(q.column_descriptions))['entity'].id)
    if page_size is not None:q=q.offset((page-1)*page_size).limit(page_size)
    return [snapshot(x) for x in db.scalars(q)]
from pydantic import BaseModel,Field
from datetime import datetime
from app.services.audit.logger import log
from app.services.mutation import mutate_workflow
from app.models.forensic import Sighting
class Tip(BaseModel):
    description:str=Field(min_length=1,max_length=4000)
    contact:str|None=Field(None,max_length=300)
    location:str|None=Field(None,max_length=500)
    observed_at:datetime|None=None
@router.post('/')
def submit(body:Tip,request:Request,db=Depends(get_db)):
    guard(request)
    if not body.description.strip():raise ValueError("Description required")
    obj=PublicReport(**body.model_dump(),status='pending_review');db.add(obj);log(db,None,'public_tip',obj);db.commit();return {'id':obj.id,'status':obj.status}
@router.post('/{record_id}/review')
def review_tip(record_id:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'review_tip');obj=db.get(PublicReport,record_id)
    if not obj or obj.deleted_at or obj.status!='pending_review': raise ValueError('Pending tip required')
    old=snapshot(obj);decision=body['decision']
    if decision=='promote':
        if not obj.observed_at or not obj.location: raise ValueError('Observation date and location required')
        sight=mutate_workflow(db,uid,Sighting,None,'create',dict(missing_person_id=body['missing_person_id'],observed_at=obj.observed_at,location=obj.location,notes=obj.description,verification_status='unverified'));obj.sighting_id=sight.id
    elif decision not in ('reject','verify'): raise ValueError('Invalid decision')
    obj.status={'promote':'promoted','reject':'rejected','verify':'verified'}[decision];obj.reviewer_id=uid;log(db,uid,'review_tip',obj,old);db.commit();return snapshot(obj)
