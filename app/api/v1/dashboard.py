from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.ingestion.initialization_service import status
from app.services.audit.logger import authorize
router=APIRouter()
@router.get('/')
def summary(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return status(db)

from sqlalchemy import select,func
from app.models.correlation import CandidatePair
from app.models.forensic import Investigation
@router.get('/totals')
def totals(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read')
    return {'candidates':db.scalar(select(func.count()).select_from(CandidatePair).where(CandidatePair.current.is_(True))), 'investigations':db.scalar(select(func.count()).select_from(Investigation).where(Investigation.deleted_at.is_(None)))}
