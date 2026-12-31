from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.ingestion.canonical_fields import MODELS
from app.services.mutation import mutate
from app.services.audit.logger import authorize,snapshot
from app.services.relationships.manager import active
router=APIRouter()
@router.get('/{kind}')
def records(kind:str,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return [snapshot(x) for x in active(db,MODELS[kind])]
@router.post('/{kind}')
def create(kind:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    x=mutate(db,uid,kind,values=body);db.commit();return snapshot(x)
@router.patch('/{kind}/{record_id}/{action}')
def change(kind:str,record_id:str,action:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    x=mutate(db,uid,kind,record_id,action,body);db.commit();return snapshot(x)
