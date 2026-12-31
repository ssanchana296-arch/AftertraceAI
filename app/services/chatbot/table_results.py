from sqlalchemy import select,func,or_,cast,String
from app.models.forensic import CaseRelationship,Investigation,MissingPerson
from app.services.audit.logger import snapshot
from .record_queries import MODELS,statement
from .redactor import redact
from fastapi import HTTPException

FIELDS={'missing persons':['source_record_id','full_name','age_min','age_max','sex','last_seen_location','last_seen_date','case_status'],'unidentified remains':['source_record_id','estimated_age_min','estimated_age_max','sex','discovery_location','discovery_date','case_status'],'matches':['missing_person_id','unidentified_id','adjusted_compatibility','evidence_weight_coverage','state'],'investigations':['id','title','status','priority'],'reference dna':['source_record_id','dna_sample_id','sample_type'],'forensic dna':['source_record_id','dna_sample_id','sample_type'],'evidence':['id','evidence_type','filename'],'sightings':['id','missing_person_id','location'],'tasks':['id','title','status']}
def table_result(db,kind,links,case_id,filters,page=1,size=25,sort=None,descending=False,search=''):
    m=MODELS[kind];q=statement(kind,links,case_id,filters.get('term'))
    fields=[k for k in FIELDS[kind] if hasattr(m,k)]
    lo=getattr(m,'age_min',getattr(m,'estimated_age_min',None));hi=getattr(m,'age_max',getattr(m,'estimated_age_max',None))
    if 'age_condition' in filters:
        if lo is None:raise HTTPException(422,'Age unavailable for this record type')
        op,n=filters['age_condition'];q=q.where(lo.is_not(None),hi.is_not(None),{'below':hi<n,'under':hi<n,'younger than':hi<n,'less than':hi<n,'at most':hi<=n,'above':lo>n,'over':lo>n,'older than':lo>n,'at least':lo>=n,'exactly':(lo==n)&(hi==n)}[op])
    if 'age' in filters:
        if lo is None:raise HTTPException(422,'Age unavailable')
        q=q.where(lo>=filters['age'][0],hi<=filters['age'][1])
    if 'investigation_status' in filters:
        if m is Investigation:q=q.where(func.lower(m.status)==filters['investigation_status'])
        elif m is not MissingPerson:raise HTTPException(422,'Investigation status filter unavailable for this record type')
        if m is MissingPerson:q=q.where(m.id.in_(select(CaseRelationship.missing_person_id).join(Investigation,Investigation.id==CaseRelationship.investigation_id).where(CaseRelationship.deleted_at.is_(None),Investigation.deleted_at.is_(None),func.lower(Investigation.status)==filters['investigation_status'])))
    if 'location' in filters:
        cols=[getattr(m,k) for k in ('district','state','location','last_seen_location','discovery_location') if hasattr(m,k)]
        if not cols:raise HTTPException(422,'Location unavailable')
        q=q.where(or_(*(c.icontains(filters['location'],autoescape=True) for c in cols)))
    if 'score' in filters:
        if not hasattr(m,'adjusted_compatibility'):raise HTTPException(422,'Score unavailable')
        q=q.where(m.adjusted_compatibility>filters['score'])
    for key in ('after','before'):
        if key in filters:
            from datetime import date
            col=next((getattr(m,k) for k in ('last_seen_date','discovery_date','observed_at','collection_date') if hasattr(m,k)),None)
            if col is None:raise HTTPException(422,'Date unavailable')
            value=date.fromisoformat(filters[key]);q=q.where(col>value if key=='after' else col<value)
    if search:q=q.where(or_(*(cast(getattr(m,k),String).icontains(search,autoescape=True) for k in fields)))
    total=db.scalar(select(func.count()).select_from(q.subquery()))
    if sort and sort not in fields:raise HTTPException(422,'Invalid sort column')
    col=getattr(m,sort or ('adjusted_compatibility' if kind=='matches' else 'id'))
    if links is not None and kind=='matches' and not sort:
        q=q.order_by(m.adjusted_compatibility.desc().nulls_last(),m.evidence_weight_coverage.desc(),m.unidentified_id.asc(),m.missing_person_id.asc(),m.id.asc())
    else:q=q.order_by((col.desc() if descending or (not sort and kind=='matches') else col.asc()).nulls_last(),m.id.asc())
    rows=[redact(snapshot(x)) for x in db.scalars(q.offset((page-1)*size).limit(size))]
    return {'response_type':'table','title':kind.title(),'total_count':total,'columns':[{'key':k,'label':k.replace('_',' ').title()} for k in fields],'rows':[{k:r.get(k) for k in ['id',*fields]} for r in rows],'page':page,'page_size':size,'filters':filters,'sort':sort,'descending':descending,'search':search}
