from fastapi import APIRouter,Depends
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.forensic import EvidenceItem
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.get('/')
def records(db=Depends(get_db),uid=Depends(actor),page:int=1,page_size:int|None=None):
    authorize(db,uid,'read');q=select(EvidenceItem)
    if hasattr(EvidenceItem,'deleted_at'):q=q.where(EvidenceItem.deleted_at.is_(None))
    if page<1 or (page_size is not None and not 1<=page_size<=1000):raise ValueError('Invalid pagination')
    q=q.order_by(next(iter(q.column_descriptions))['entity'].id)
    if page_size is not None:q=q.offset((page-1)*page_size).limit(page_size)
    return [snapshot(x) for x in db.scalars(q)]
from fastapi import UploadFile
from fastapi.responses import Response
from app.services.dna.storage import attach,read_verified,transition
from app.api.v1.ingestion import read
@router.post('/{record_id}/file')
def attach_file(record_id:str,file:UploadFile,db=Depends(get_db),uid=Depends(actor)):
    e=attach(db,uid,record_id,file.filename,read(file));db.commit();return snapshot(e)
@router.get('/{record_id}/file')
def download_file(record_id:str,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');e=db.get(EvidenceItem,record_id)
    if not e or e.deleted_at: raise ValueError('Active evidence required')
    return Response(read_verified(e),media_type='application/octet-stream')
@router.post('/{record_id}/custody')
def custody(record_id:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    e=transition(db,uid,record_id,body['state'],body['location'],body.get('notes'));db.commit();return snapshot(e)

from app.services.mutation import mutate_workflow
@router.post('/')
def create(body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,EvidenceItem,None,'create',body);db.commit();return snapshot(obj)
@router.patch('/{record_id}/{action}')
def change(record_id:str,action:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    obj=mutate_workflow(db,uid,EvidenceItem,record_id,action,body);db.commit();return snapshot(obj)

from fastapi import Form
import json
@router.post('/with-file')
def create_with_file(metadata:str=Form(...),file:UploadFile=... ,db=Depends(get_db),uid=Depends(actor)):
    data=json.loads(metadata)
    if not isinstance(data,dict): raise ValueError('Metadata object required')
    content=read(file)
    obj=mutate_workflow(db,uid,EvidenceItem,None,'create',data)
    try:
        attach(db,uid,obj.id,file.filename,content);db.commit()
    except Exception:
        db.rollback();raise
    return snapshot(obj)

@router.get('/{record_id}/custody')
def history(record_id:str,db=Depends(get_db),uid=Depends(actor)):
    from app.models.forensic import ChainOfCustodyEvent
    authorize(db,uid,'read');e=db.get(EvidenceItem,record_id)
    if not e or e.deleted_at: raise ValueError('Active evidence required')
    return [snapshot(x) for x in db.scalars(select(ChainOfCustodyEvent).where(ChainOfCustodyEvent.evidence_id==record_id).order_by(ChainOfCustodyEvent.event_time,ChainOfCustodyEvent.id))]
