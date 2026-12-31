from . import missing_persons_engine,unidentified_bodies_engine,dna_engine
from sqlalchemy import select
from app.models.correlation import CandidatePair

def report(db):
    issues=missing_persons_engine.check(db)+unidentified_bodies_engine.check(db)+dna_engine.check(db)
    for p in db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True))):
        issues.extend({'record_id':p.id,'code':f} for f in p.flags if 'CONTRADICTION' in f)
    return issues
