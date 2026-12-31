import hashlib,json,re,uuid
from pathlib import Path
from fastapi.encoders import jsonable_encoder
from app.models.ingestion import DatasetVersion,UploadBatch,ColumnMapping,SchemaDiscovery,StagingRow
from app.services.audit.logger import authorize,log,snapshot
from app.services.relationships.manager import active
from app.db.base import utcnow
from .canonical_fields import MODELS,CONTRACTS,LOCI
from .discovery import discover
from .parsers import parse
from .cleaning import clean_value

def normalize_row(kind,raw,mapping):
    data={}; loci={}
    for source,target in mapping.items():
        value=clean_value(target,raw.get(source))
        if value is None or str(value).strip().lower() in ('','nan','null','n/a','unknown','not available'): continue
        allele=re.fullmatch(r'(.+)_allele_[12]',target)
        if allele and allele[1] in LOCI:
            loci.setdefault(allele[1],[]).append(str(value));continue
        if target in LOCI:
            loci[target]=[str(x) for x in value] if isinstance(value,list) else re.split(r'[,;/\s]+',str(value).strip()); continue
        if target not in CONTRACTS[kind].model_fields: raise ValueError('Unknown canonical field '+target)
        if target in ('str_profile_json','y_str_markers','aliases') and isinstance(value,str):
            value=json.loads(value) if target!='aliases' or value.startswith('[') else [x.strip() for x in value.split(',')]
        if target.endswith('_id') or target in ('full_name','body_part_or_type'): value=str(value)
        data[target]=value
    if loci: data['str_profile_json']={**(data.get('str_profile_json') or {}),**loci}
    if kind=='missing_persons':
        data.setdefault('full_name','Name not supplied')
        if 'age_min' in data and 'age_max' not in data and any(k in mapping for k in ('age','clean_age')):data['age_max']=data['age_min']
    if kind=='unidentified_remains':data.setdefault('body_part_or_type','Not specified')
    if kind=='ground_truth_mapping' and data.get('relationship_label') in ('High Overlap','Partial Overlap','Low Overlap','Unrelated Distractor'):
        data['relationship_label']={'High Overlap':'high_overlap','Partial Overlap':'partial_overlap','Low Overlap':'low_overlap','Unrelated Distractor':'unrelated_distractor'}[data['relationship_label']]

    return CONTRACTS[kind].model_validate(data).model_dump()
def deactivate(db,actor,version):
    old=snapshot(version); version.deleted_at=utcnow(); version.status='deleted'; log(db,actor,'delete_dataset',version,old)
    for obj in active(db,MODELS[version.dataset_type]):
        if obj.dataset_version_id==version.id:
            old=snapshot(obj); obj.deleted_at=utcnow(); log(db,actor,'delete_owned',obj,old)
def upload(db,actor,kind,filename,content,mode='append',mapping=None):
    authorize(db,actor,'manage_datasets')
    if mode not in ('append','replace'): raise ValueError('Invalid import mode')
    raw=parse(filename,content)
    if not raw: raise ValueError('Dataset contains no records')
    columns=list(dict.fromkeys(k for r in raw for k in r)); mapping=discover(kind,columns) if mapping is None else mapping
    if not mapping: raise ValueError('No recognized columns; review mapping')
    if len(set(mapping.values()))!=len(mapping) or not set(mapping)<=set(columns): raise ValueError('Invalid mapping')
    normalized=[]
    for i,r in enumerate(raw,2):
        try: normalized.append(normalize_row(kind,r,mapping))
        except ValueError as exc: raise ValueError(f'Row {i}: {exc}') from exc
    model=MODELS[kind]
    keys=[]
    for data in normalized:
        keys.append(data.get('source_record_id') or data.get('dna_sample_id') or hashlib.sha256(json.dumps(jsonable_encoder(data),sort_keys=True).encode()).hexdigest())
    if len(set(keys))!=len(keys): raise ValueError('Duplicate source IDs in upload')
    existing=[r for r in active(db,model) if mode=='append' or r.dataset_version_id is None]
    if set(keys)&{r.source_record_id for r in existing}: raise ValueError('Source ID collision; existing records preserved')
    if mode=='replace':
        for v in active(db,DatasetVersion):
            if v.dataset_type==kind: deactivate(db,actor,v)
    v=DatasetVersion(dataset_type=kind,filename=Path(filename).name,sha256=hashlib.sha256(content).hexdigest(),mode=mode,status='active',mapping=mapping,row_count=len(raw)); db.add(v); log(db,actor,'upload',v)
    db.add(UploadBatch(dataset_version_id=v.id,status='completed',errors=[])); db.add(SchemaDiscovery(dataset_version_id=v.id,columns=columns)); db.add_all([ColumnMapping(dataset_version_id=v.id,source_column=k,canonical_column=x) for k,x in mapping.items()])
    imported=[]
    for i,(original,data,key) in enumerate(zip(raw,normalized,keys),1):
        db.add(StagingRow(dataset_version_id=v.id,row_number=i,raw_data=jsonable_encoder(original),normalized_data=jsonable_encoder(data),validation_errors=[])); data=dict(data)
        if kind=='ground_truth_mapping': data['source_links']={k:data.pop(k,None) for k in ('missing_person_id','unidentified_id','missing_dna_sample_id','unidentified_dna_sample_id')}
        elif 'dna' in kind: data['source_link_id']=data.pop('linked_missing_person_id' if kind=='missing_person_dna' else 'linked_unidentified_id',None)
        data['source_record_id']=key; obj=model(id=str(uuid.uuid4()),dataset_version_id=v.id,source_row=i,**data); db.add(obj); imported.append(obj)
    db.flush()
    from app.models.governance import AuditLog
    from app.services.audit.logger import actor_role
    role=actor_role(db,actor)
    db.add_all([AuditLog(user_id=actor,role=role,action="import",entity_type=obj.__tablename__,entity_id=obj.id,new_value_json=snapshot(obj)) for obj in imported])
    from app.services.mutation import refresh
    refresh(db,actor,correlate=False); return v

def delete_dataset(db,actor,version_id):
    authorize(db,actor,'manage_datasets'); v=db.get(DatasetVersion,version_id)
    if not v or v.deleted_at: raise ValueError('Active dataset required')
    deactivate(db,actor,v)
    from app.services.mutation import refresh
    refresh(db,actor,correlate=False)

def restore_dataset(db,actor,version_id):
    from sqlalchemy import select
    authorize(db,actor,'manage_datasets')
    v=db.get(DatasetVersion,version_id)
    if not v or not v.deleted_at: raise ValueError('Deleted dataset required')
    model=MODELS[v.dataset_type]
    rows=list(db.scalars(select(model).where(model.dataset_version_id==v.id)))
    # Only restore rows deleted by the dataset operation, not earlier manual deletions.
    from app.models.governance import AuditLog
    owned=[]
    for row in rows:
        last=db.scalar(select(AuditLog).where(AuditLog.entity_type==model.__tablename__,AuditLog.entity_id==row.id).order_by(AuditLog.created_at.desc()).limit(1))
        if row.deleted_at and last and last.action=='delete_owned': owned.append(row)
    if {r.source_record_id for r in owned}&{r.source_record_id for r in active(db,model)}: raise ValueError('Active source ID collision')
    old=snapshot(v);v.deleted_at=None;v.status='active';log(db,actor,'restore_dataset',v,old)
    for row in owned:
        old=snapshot(row);row.deleted_at=None;log(db,actor,'restore_owned',row,old)
    from app.services.mutation import refresh
    refresh(db,actor,correlate=False);return v
