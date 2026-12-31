from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.quality.service import report
from app.services.audit.logger import authorize
router=APIRouter()
@router.get('/')
def quality(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return report(db)
