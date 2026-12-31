from sqlalchemy import select, or_
def active(db, model): return list(db.scalars(select(model).where(model.deleted_at.is_(None))))
def resolve(db, model, value, key='source_record_id'):
    if not value: return None
    rows=list(db.scalars(select(model).where(model.deleted_at.is_(None),or_(model.id==value,getattr(model,key)==value))))
    return rows[0] if len(rows)==1 else None
