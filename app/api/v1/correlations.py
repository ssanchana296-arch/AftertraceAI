from fastapi import APIRouter,Depends
from app.api.deps import actor,get_db
from app.services.correlation.engine import run,ranked,review
from app.services.audit.logger import authorize,snapshot
from app.models.correlation import AttributeAgreement,CandidatePair
from sqlalchemy import select
router=APIRouter()
@router.get('/')
def list_pairs(page:int=1,page_size:int=100,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return [snapshot(x) for x in db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True)).order_by(CandidatePair.adjusted_compatibility.desc(),CandidatePair.evidence_weight_coverage.desc(),CandidatePair.id).offset((max(1,page)-1)*min(500,max(1,page_size))).limit(min(500,max(1,page_size))))]
@router.post('/run')
def calculate(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'review_candidate')
    from app.services.correlation.jobs import start
    return start(uid)
@router.get('/status')
def job_status(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read')
    from app.services.correlation.jobs import status
    return status()
@router.get('/{candidate_id}/agreements')
def agreements(candidate_id:str,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');return [snapshot(x) for x in db.scalars(select(AttributeAgreement).where(AttributeAgreement.candidate_id==candidate_id))]
@router.post('/{candidate_id}/review')
def decide(candidate_id:str,body:dict,db=Depends(get_db),uid=Depends(actor)):
    p=review(db,uid,candidate_id,body['decision'],body['reason']);db.commit();return snapshot(p)
