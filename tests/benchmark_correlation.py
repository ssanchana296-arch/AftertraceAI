"""Isolated test-only comparison; never runs against the operational database.
Run from the repository root: python tests/benchmark_correlation.py --records 40
"""
import argparse,hashlib,json,sys,tempfile,time
from pathlib import Path
from datetime import date,datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.base import Base
from app.db.session import build_engine
from app.models.forensic import MissingPerson,UnidentifiedRemains,MissingPersonDNA,UnidentifiedPersonDNA
from app.models.correlation import CandidatePair,AttributeAgreement,DNAMatch,ReviewerDecision,GroundTruthMapping,EvaluationMetric
from app.models.ingestion import DatasetVersion
from app.services.bootstrap import bootstrap
from app.services.correlation.engine import run,ranked,review
from app.services.audit.logger import snapshot
def benchmark(n):
    when=datetime(2024,1,1,tzinfo=timezone.utc)
    with tempfile.TemporaryDirectory() as folder:
        engine=build_engine('sqlite:///'+str(Path(folder)/'isolated.db'));Base.metadata.create_all(engine)
        with Session(engine,expire_on_commit=False) as db:
            admin=bootstrap(db,'test-only-admin','test-only-password-1234')
            # Explicit artificial fixture records inside a disposable test DB;
            # no fixture data is installed into the application.
            stamp={'created_at':when,'updated_at':when}
            for i in range(n):
                a=MissingPerson(id=f'mp-{i}',source_record_id=f'FIXTURE-M{i}',full_name='TEST ONLY',age_min=20+i%15,age_max=22+i%15,sex='female' if i%2 else 'male',state='TEST',district='TEST',last_seen_date=date(2024,1,1),latitude=10,longitude=20,distinctive_marks='test mark',**stamp)
                b=UnidentifiedRemains(id=f'ub-{i}',source_record_id=f'FIXTURE-U{i}',body_part_or_type='test fixture',estimated_age_min=20+i%15,estimated_age_max=22+i%15,sex='female' if i%2 else 'male',state='TEST',district='TEST',discovery_date=date(2024,1,2),latitude=10,longitude=20,distinctive_marks='test mark',**stamp)
                db.add_all([a,b])
            db.flush()
            for i in range(min(n,12)):
                profile={'D3S1358':['12',str(15+i%3)],'vWA':['15','17']}
                db.add_all([MissingPersonDNA(id=f'md-{i}',source_record_id=f'FIXTURE-MD{i}',dna_sample_id=f'FIXTURE-MD{i}',linked_missing_person_id=f'mp-{i}',str_profile_json=profile,verified_status='verified',**stamp),UnidentifiedPersonDNA(id=f'ud-{i}',source_record_id=f'FIXTURE-UD{i}',dna_sample_id=f'FIXTURE-UD{i}',linked_unidentified_id=f'ub-{i}',str_profile_json=profile,verified_status='verified',**stamp)])
            db.commit()
            t=time.perf_counter();run(db,admin.id);db.commit();first=time.perf_counter()-t
            previous=db.scalar(select(CandidatePair).where(CandidatePair.missing_person_id=='mp-0',CandidatePair.unidentified_id=='ub-0',CandidatePair.current.is_(True)))
            review(db,admin.id,previous.id,'confirm','TEST ONLY');db.commit()
            t=time.perf_counter();r=run(db,admin.id);db.commit();second=time.perf_counter()-t
            pairs=list(db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True))))
            def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,default=str).encode()).hexdigest()
            pair_keys={p.id:(p.missing_person_id,p.unidentified_id) for p in pairs}
            pair_values=sorted([(p.missing_person_id,p.unidentified_id,p.raw_weighted_contribution,p.adjusted_compatibility,p.evidence_weight_coverage,p.state,p.flags) for p in pairs])
            rank_values=[(p.missing_person_id,p.unidentified_id) for p in ranked(db)]
            # Ranking ties across distinct missing records do not imply order;
            # within each missing person's candidate ranking must be identical.
            ranks={a:[b for x,b in rank_values if x==a] for a in sorted({a for a,b in rank_values})}
            agreements=sorted([(pair_keys[a.candidate_id],a.attribute,a.status,a.score,a.weight,a.left_value,a.right_value,a.reason) for a in db.scalars(select(AttributeAgreement).join(CandidatePair).where(CandidatePair.current.is_(True)))])
            dna=sorted([(pair_keys[a.candidate_id],a.missing_dna_id,a.unidentified_dna_id,a.match_type,a.score,a.matched_loci,a.compared_loci,a.mismatch_count,a.breakdown) for a in db.scalars(select(DNAMatch).join(CandidatePair).where(CandidatePair.current.is_(True)))])
            decisions=sorted([(pair_keys[a.candidate_id],a.decision,a.reason) for a in db.scalars(select(ReviewerDecision).join(CandidatePair).where(CandidatePair.current.is_(True)))])
            print(json.dumps({'records_per_pool':n,'current_pairs':len(pairs),'first_seconds':first,'rerun_seconds':second,'pair_sha256':digest(pair_values),'rank_sha256':digest(ranks),'agreements_sha256':digest(agreements),'dna_sha256':digest(dna),'decisions_sha256':digest(decisions)},indent=2))
        engine.dispose()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--records',type=int,default=40);benchmark(p.parse_args().records)
