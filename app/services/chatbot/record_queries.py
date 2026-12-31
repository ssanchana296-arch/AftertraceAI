from sqlalchemy import select,or_
from app.models.forensic import MissingPerson,UnidentifiedRemains,MissingPersonDNA,UnidentifiedPersonDNA,EvidenceItem,Sighting,Investigation
from app.models.correlation import CandidatePair
from app.models.tasks import Task
from app.services.audit.logger import snapshot
MODELS={'missing persons':MissingPerson,'unidentified remains':UnidentifiedRemains,'reference dna':MissingPersonDNA,'forensic dna':UnidentifiedPersonDNA,'matches':CandidatePair,'evidence':EvidenceItem,'sightings':Sighting,'tasks':Task,'investigations':Investigation}
def statement(kind,links,case_id,term=None):
    m=MODELS[kind];q=select(m)
    if hasattr(m,'deleted_at'):q=q.where(m.deleted_at.is_(None))
    if m is CandidatePair:q=q.where(m.current.is_(True))
    if links is not None:
        a=[x.missing_person_id for x in links if x.missing_person_id];b=[x.unidentified_id for x in links if x.unidentified_id]
        filters={MissingPerson:MissingPerson.id.in_(a),UnidentifiedRemains:UnidentifiedRemains.id.in_(b),Investigation:Investigation.id==case_id}
        if m in filters:q=q.where(filters[m])
        elif m is MissingPersonDNA:q=q.where(m.linked_missing_person_id.in_(a))
        elif m is UnidentifiedPersonDNA:q=q.where(m.linked_unidentified_id.in_(b))
        elif m is CandidatePair:q=q.where(or_(m.missing_person_id.in_(a),m.unidentified_id.in_(b)),
            m.missing_person_id.in_(select(MissingPerson.id).where(MissingPerson.deleted_at.is_(None))),
            m.unidentified_id.in_(select(UnidentifiedRemains.id).where(UnidentifiedRemains.deleted_at.is_(None))))
        elif m is EvidenceItem:q=q.where(or_(m.missing_person_id.in_(a),m.unidentified_id.in_(b),m.investigation_id==case_id))
        elif m is Sighting:q=q.where(m.missing_person_id.in_(a))
        elif m is Task:q=q.where(m.investigation_id==case_id)
    if term:
        cols=[getattr(m,k) for k in ('id','source_record_id','full_name','dna_sample_id','title') if hasattr(m,k)]
        q=q.where(or_(*(c.icontains(term,autoescape=True) if links is not None else c.contains(term,autoescape=True) for c in cols)))
    return q

def query(db,kind,links,case_id,term=None):
    return [snapshot(x) for x in db.scalars(statement(kind,links,case_id,term).order_by(MODELS[kind].id))]
