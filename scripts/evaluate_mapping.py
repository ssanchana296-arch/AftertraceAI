from app.db.session import SessionLocal
from app.models.correlation import EvaluationMetric
from sqlalchemy import select
from app.services.audit.logger import snapshot
import json
if __name__=='__main__':
    with SessionLocal() as db:print(json.dumps([snapshot(x) for x in db.scalars(select(EvaluationMetric))],indent=2))
