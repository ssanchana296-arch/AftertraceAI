"""Verify review preservation, invalidation and ground-truth evaluation on temporary fixtures."""
from test_hardening import db
from sqlalchemy import select,func
from app.models.forensic import MissingPerson,UnidentifiedRemains
from app.models.correlation import CandidatePair,ReviewerDecision,AttributeAgreement,EvaluationMetric,GroundTruthMapping
from app.models.ingestion import DatasetVersion
from app.services.bootstrap import bootstrap
from app.services.correlation.engine import run,review

def test_scoped_review_and_evaluation(db):
    admin=bootstrap(db,'admin','test-password-1234')
    a=MissingPerson(source_record_id='FIXTURE-M1',full_name='TEST ONLY',sex='female')
    b=UnidentifiedRemains(source_record_id='FIXTURE-U1',body_part_or_type='test only',sex='female')
    c=UnidentifiedRemains(source_record_id='FIXTURE-U2',body_part_or_type='test only',sex='male')
    v=DatasetVersion(dataset_type='ground_truth_mapping',filename='test-only.csv',sha256='0'*64,mode='append',status='active',mapping={},row_count=2)
    db.add_all([a,b,c,v]);db.flush()
    db.add_all([GroundTruthMapping(dataset_version_id=v.id,source_record_id='test-gt1',missing_person_id=a.id,unidentified_id=b.id,source_links={},relationship_label='confirmed_match'),GroundTruthMapping(dataset_version_id=v.id,source_record_id='test-gt2',missing_person_id=a.id,unidentified_id=c.id,source_links={},relationship_label='non_match')]);db.commit()
    def current(target):
        return db.scalar(select(CandidatePair).where(CandidatePair.current.is_(True),CandidatePair.unidentified_id==target.id))
    r=run(db,admin.id);db.commit()
    p=current(b);other=current(c).id
    assert p.adjusted_compatibility==100 and p.evidence_weight_coverage==.025
    assert db.scalar(select(func.count()).select_from(AttributeAgreement).where(AttributeAgreement.candidate_id==p.id))==15
    review(db,admin.id,p.id,'confirm','test review');db.commit()
    r2=run(db,admin.id,unidentified_ids=[b.id]);db.commit()
    p2=current(b)
    assert current(c).id==other
    assert p2.state=='investigator_confirmed_identification' and 'REVIEW_INPUT_CHANGED' not in p2.flags
    assert db.scalar(select(ReviewerDecision).where(ReviewerDecision.candidate_id==p2.id)).decision=='confirm'
    a.sex='male';db.commit()
    r3=run(db,admin.id,missing_ids=[a.id]);db.commit()
    assert 'REVIEW_INPUT_CHANGED' in current(b).flags
    assert current(b).state=='compatibility'
    metric=db.scalar(select(EvaluationMetric).where(EvaluationMetric.run_id==r3.id))
    assert metric.metrics['stale'] is False and metric.metrics['top1_accuracy']==0
    assert metric.errors['false_positives'] and metric.errors['false_negatives']
    assert db.scalar(select(EvaluationMetric).where(EvaluationMetric.run_id==r2.id)).metrics['stale'] is True

def test_large_shortlist_order_matches_existing_rules():
    from collections import Counter,defaultdict
    from types import SimpleNamespace as NS
    from app.services.correlation.shortlist import candidate_pairs
    missing=[NS(id=f'm{i}',state='test',district='test',age_min=i%25) for i in range(105)]
    remains=[NS(id=f'u{i}',state='test',district='test',estimated_age_min=i%25) for i in range(105)]
    mp=[NS(linked_missing_person_id='m0',str_profile_json={'D3S1358':['12','15']})]
    up=[NS(linked_unidentified_id=x.id,str_profile_json={'D3S1358':['12','15']}) for x in remains]
    # Reference order: existing rule sorts all STR votes and all local ages,
    # truncates 12 DNA and 4 local candidates, deduplicates in that order.
    expected=[]
    for a in missing:
        dna_ids=sorted((b.id for b in remains))[:12] if a.id=='m0' else []
        local=sorted(remains,key=lambda b:(abs((b.estimated_age_min or 0)-(a.age_min or 0)),b.id))[:4]
        expected.extend((a.id,b) for b in dict.fromkeys([*dna_ids,*(x.id for x in local)]))
    assert [(a.id,b.id) for a,b in candidate_pairs(missing,remains,mp,up)]==expected
