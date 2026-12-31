from app.db.session import SessionLocal
from app.models.correlation import AttributeAgreement
from sqlalchemy import select
if __name__=='__main__':
    with SessionLocal() as db:
        rows=list(db.scalars(select(AttributeAgreement)));assert all(x.score is None for x in rows if x.status=='MISSING_DATA');print(len(rows),'agreements checked')
