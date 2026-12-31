from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.ingestion.initialization_service import status
from app.services.audit.logger import authorize
router=APIRouter()
@router.get('/')
def summary(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return status(db)
