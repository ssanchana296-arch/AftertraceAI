from fastapi import APIRouter,Depends,UploadFile,Form,HTTPException
import json
from app.api.deps import actor,get_db
from app.core.config import get_settings
from app.services.ingestion.pipeline import upload,delete_dataset
from app.services.ingestion.initialization_service import preview
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.post('/{kind}/preview')
def inspect(kind:str,file:UploadFile,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'manage_datasets');return preview(kind,file.filename,read(file))
def read(file):
    limit=get_settings().upload_max_bytes;b=file.file.read(limit+1)
    if len(b)>limit:raise HTTPException(413,'File too large')
    return b
@router.post('/{kind}')
def ingest(kind:str,file:UploadFile,mode:str=Form('append'),mapping:str|None=Form(None),db=Depends(get_db),uid=Depends(actor)):
    v=upload(db,uid,kind,file.filename,read(file),mode,json.loads(mapping) if mapping else None);db.commit();return snapshot(v)
@router.delete('/versions/{version_id}')
def remove(version_id:str,db=Depends(get_db),uid=Depends(actor)):
    delete_dataset(db,uid,version_id);db.commit();return {'deleted':version_id}
@router.post('/versions/{version_id}/restore')
def restore(version_id:str,db=Depends(get_db),uid=Depends(actor)):
    from app.services.ingestion.pipeline import restore_dataset
    v=restore_dataset(db,uid,version_id);db.commit();return snapshot(v)

from sqlalchemy import select
from app.models.ingestion import DatasetVersion
@router.get('/versions')
def versions(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return [snapshot(v) for v in db.scalars(select(DatasetVersion).order_by(DatasetVersion.created_at.desc()))]
