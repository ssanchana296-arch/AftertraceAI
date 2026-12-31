"""Exercise all five upload contracts using literal, temporary test fixtures only."""
import json
from sqlalchemy import select,func,text
import pytest
from test_hardening import db
from app.services.bootstrap import bootstrap
from app.services.ingestion.pipeline import upload,delete_dataset,restore_dataset
from app.services.ingestion.initialization_service import status
from app.services.dna.evidence_service import add_inline
from app.services.correlation.engine import run
from app.models.forensic import MissingPerson,UnidentifiedRemains,MissingPersonDNA,UnidentifiedPersonDNA,ChainOfCustodyEvent
from app.models.correlation import CandidatePair,EvaluationMetric
from app.models.governance import AuditLog

def test_upload_persistence_and_linkage(db):
    admin=bootstrap(db,'admin','test-password-1234')
    fixtures={
        'missing_persons':{'source_record_id':'TEST-M','full_name':'TEST ONLY','sex':'female','age_min':20,'age_max':20},
        'unidentified_remains':{'source_record_id':'TEST-U','body_part_or_type':'TEST ONLY','sex':'female','estimated_age_min':20,'estimated_age_max':20},
        'missing_person_dna':{'dna_sample_id':'TEST-MDNA','linked_missing_person_id':'TEST-M','str_profile_json':{'D3S1358':['12','15']},'verified_status':'verified'},
        'unidentified_person_dna':{'dna_sample_id':'TEST-UDNA','linked_unidentified_id':'TEST-U','str_profile_json':{'D3S1358':['12','15']},'verified_status':'verified'},
        'ground_truth_mapping':{'missing_person_id':'TEST-M','unidentified_id':'TEST-U','relationship_label':'confirmed_match'},
    }
    versions={}
    for kind,row in fixtures.items():
        v=upload(db,admin.id,kind,'test-only.json',json.dumps([row]).encode(),mapping={k:k for k in row});db.commit()
        versions[kind]=v.id
        assert status(db)[kind]['records']==1
    a=db.scalar(select(MissingPerson));b=db.scalar(select(UnidentifiedRemains))
    assert db.scalar(select(MissingPersonDNA)).linked_missing_person_id==a.id
    assert db.scalar(select(UnidentifiedPersonDNA)).linked_unidentified_id==b.id
    r=run(db,admin.id);db.commit()
    assert db.scalar(select(CandidatePair).where(CandidatePair.current.is_(True))).adjusted_compatibility==pytest.approx(100)
    assert db.scalar(select(EvaluationMetric).where(EvaluationMetric.run_id==r.id)).metrics['top1_accuracy']==1
    manual=MissingPerson(source_record_id='TEST-MANUAL',full_name='TEST ONLY MANUAL');db.add(manual);db.commit()
    delete_dataset(db,admin.id,versions['missing_persons']);db.commit()
    assert status(db)['missing_persons']['records']==1 and db.get(MissingPerson,manual.id).deleted_at is None
    restore_dataset(db,admin.id,versions['missing_persons']);db.commit()
    assert status(db)['missing_persons']['records']==2 and db.scalar(select(MissingPersonDNA)).linked_missing_person_id==a.id
    inline=add_inline(db,admin.id,'missing_persons',a.id,{'dna_sample_id':'TEST-INLINE','str_profile_json':{'D3S1358':['12','15']}},{'event_type':'collected','event_time':'2024-01-01T00:00:00Z','storage_location':'TEST ONLY'});db.commit()
    assert inline.linked_missing_person_id==a.id and db.scalar(select(func.count()).select_from(ChainOfCustodyEvent))==1
    assert status(db)['missing_person_dna']['records']==2 and status(db)['unidentified_person_dna']['records']==1
    assert db.scalar(select(func.count()).select_from(AuditLog))>5
    assert db.execute(text('PRAGMA integrity_check')).scalar()=='ok'
    assert db.execute(text('PRAGMA foreign_key_check')).all()==[]
