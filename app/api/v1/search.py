from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.chatbot.record_queries import query,MODELS
from app.services.audit.logger import authorize
router=APIRouter()
@router.get('/')
def search(q:str,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return {k:query(db,k,None,None,q) for k in MODELS}
