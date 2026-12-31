from app.services.audit.logger import authorize,log,snapshot
from app.services.relationships.materialiser import materialise
from app.services.correlation.engine import run
from app.services.ingestion.canonical_fields import MODELS,CONTRACTS
from app.db.base import utcnow

def refresh(db,actor,correlate=False):
    materialise(db,actor)
    if correlate:return run(db,actor)
    from sqlalchemy import update,select
    from app.models.correlation import CandidatePair,EvaluationMetric
    db.execute(update(CandidatePair).where(CandidatePair.current.is_(True)).values(current=False))
    for metric in db.scalars(select(EvaluationMetric)):metric.metrics={**metric.metrics,'stale':True}

def mutate(db,actor,kind,record_id=None,action='create',values=None):
    if kind=='ground_truth_mapping': raise ValueError('Evaluation data is ingestion-only')
    dna='dna' in kind; authorize(db,actor,'edit_evidence' if dna else 'delete_case' if action in ('delete','restore') else 'edit_case')
    model=MODELS[kind]; obj=db.get(model,record_id) if record_id else None
    if action!='create' and not obj: raise ValueError('Record not found')
    old=snapshot(obj)
    if action in ('create','edit'):
        schema=CONTRACTS[kind]; base={k:getattr(obj,k) for k in schema.model_fields if hasattr(obj,k)} if obj else {}; base.update(values or {}); data=schema.model_validate(base).model_dump()
        if dna:
            if data['verified_status']!='unverified' or (obj and obj.verified_status!='unverified'): authorize(db,actor,'verify_dna')
            field='linked_missing_person_id' if kind=='missing_person_dna' else 'linked_unidentified_id'; data['source_link_id']=data.pop(field); data['source_record_id']=data['dna_sample_id']
        if obj is None: obj=model(**data); db.add(obj)
        else:
            for k,v in data.items(): setattr(obj,k,v)
    elif action=='delete': obj.deleted_at=utcnow()
    elif action=='restore': obj.deleted_at=None
    else: raise ValueError('Unknown mutation')
    log(db,actor,action,obj,old); refresh(db,actor); return obj

def mutate_workflow(db,actor,model,record_id,action,values):
    from app.models.forensic import Investigation,EvidenceItem,Sighting,MissingPerson,UnidentifiedRemains,CaseRelationship
    from app.models.tasks import Task
    from sqlalchemy import inspect
    from pydantic import TypeAdapter
    authorize(db,actor,'edit_evidence' if model is EvidenceItem else 'manage_tasks' if model is Task else 'edit_case')
    obj=db.get(model,record_id) if record_id else None
    if action!='create' and not obj: raise ValueError('Record not found')
    old=snapshot(obj)
    allowed={CaseRelationship:{'investigation_id','missing_person_id','unidentified_id'},Investigation:{'title','status','priority','assigned_user_id'},Task:{'title','status','due_date','notes','assigned_user_id','investigation_id'},Sighting:{'missing_person_id','observed_at','location','latitude','longitude','verification_status','notes'},EvidenceItem:{'missing_person_id','unidentified_id','investigation_id','evidence_type','notes'}}[model]
    if action in ('create','edit'):
        if set(values)-allowed: raise ValueError('Unsupported fields')
        if obj is None: obj=model();db.add(obj)
        for k,v in values.items(): setattr(obj,k,TypeAdapter(inspect(model).columns[k].type.python_type).validate_python(v) if v is not None else None)
    elif action=='delete': obj.deleted_at=utcnow()
    elif action=='restore': obj.deleted_at=None
    else: raise ValueError('Unknown action')
    if action!='delete':
        for key,parent in [('missing_person_id',MissingPerson),('unidentified_id',UnidentifiedRemains),('investigation_id',Investigation)]:
            if getattr(obj,key,None):
                p=db.get(parent,getattr(obj,key))
                if not p or p.deleted_at: raise ValueError('Active parent required')
        if model is CaseRelationship and (not obj.investigation_id or sum(bool(getattr(obj,k)) for k in ('missing_person_id','unidentified_id'))!=1): raise ValueError('Exactly one linked case required')
        if model is EvidenceItem and sum(bool(getattr(obj,k)) for k in ('missing_person_id','unidentified_id','investigation_id'))!=1: raise ValueError('Exactly one evidence parent required')
    log(db,actor,action,obj,old);refresh(db,actor);return obj
