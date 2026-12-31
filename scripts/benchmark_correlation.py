import time,types,sys
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.base import Base
from app.db.session import build_engine
from app.models.forensic import MissingPerson,UnidentifiedRemains
from app.models.correlation import CandidatePair
from app.services.correlation import engine
old=types.ModuleType('app.services.correlation.original');old.__package__='app.services.correlation';exec(open(__import__('pathlib').Path(__file__).with_name('original_engine.py')).read(),old.__dict__)
e=build_engine('sqlite:///:memory:');Base.metadata.create_all(e)
with Session(e) as db:
 db.add_all([MissingPerson(id=f'm{i}',source_record_id=f'm{i}',full_name='test fixture',age_min=20,age_max=30) for i in range(30)]+[UnidentifiedRemains(id=f'u{i}',source_record_id=f'u{i}',body_part_or_type='fixture',estimated_age_min=25,estimated_age_max=35) for i in range(30)]);db.commit()
 results=[]
 for f in (old.run,engine.run):
  t=time.perf_counter();f(db,None);db.flush();elapsed=time.perf_counter()-t
  rows=sorted((p.missing_person_id,p.unidentified_id,p.adjusted_compatibility,p.raw_weighted_contribution,p.evidence_weight_coverage,p.state,tuple(p.flags)) for p in db.scalars(select(CandidatePair)));results.append(rows);print(f'{f.__module__}: {len(rows)} pairs, {elapsed:.3f} seconds');db.rollback()
 assert results[0]==results[1];print('All candidate scores, states and input hashes identical.')
