from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.dna.evidence_service import add_inline
from app.services.audit.logger import snapshot
router=APIRouter()
@router.post('/{kind}/{case_id}/inline')
def inline(kind:str,case_id:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    x=add_inline(db,uid,kind,case_id,body['profile'],body['custody'],body.get('notes'));db.commit();return snapshot(x)
