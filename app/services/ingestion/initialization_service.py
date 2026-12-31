from sqlalchemy import select, func
from .canonical_fields import MODELS
from .parsers import parse
from .discovery import discover
from app.services.relationships.manager import active
from app.models.ingestion import DatasetVersion

def status(db):
    return {k:{'records':db.scalar(select(func.count()).select_from(m).where(m.deleted_at.is_(None))),'versions':[v.id for v in active(db,DatasetVersion) if v.dataset_type==k]} for k,m in MODELS.items()}
def preview(kind,filename,content):
    from .pipeline import normalize_row
    from fastapi.encoders import jsonable_encoder
    rows=parse(filename,content); columns=list(dict.fromkeys(k for r in rows for k in r)); mapping=discover(kind,columns)
    errors=[]; cleaned=[]; valid=0
    for i,r in enumerate(rows,2):
        try:
            data=normalize_row(kind,r,mapping);valid+=1
            if len(cleaned)<20:cleaned.append(jsonable_encoder(data))
        except ValueError as exc:
            if len(errors)<20:errors.append({'row':i,'error':str(exc)})
    return {'columns':columns,'mapping':mapping,'row_count':len(rows),'preview':rows[:20],'cleaned_preview':cleaned,'valid_count':valid,'invalid_count':len(rows)-valid,'errors':errors,'unmapped_columns':[c for c in columns if c not in mapping]}
