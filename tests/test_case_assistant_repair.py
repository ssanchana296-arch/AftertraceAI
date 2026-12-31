"""Temporary, isolated unit fixtures only; no operational dataset is seeded."""
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.api.deps import get_db
from app.db.base import Base
from app.db.session import build_engine
from app.core.config import get_settings
from app.models.forensic import MissingPerson,UnidentifiedRemains,Investigation,CaseRelationship,MissingPersonDNA,EvidenceItem
from app.models.correlation import CandidatePair
from app.services.bootstrap import bootstrap
from app.services.correlation.engine import run
from sqlalchemy import select


def test_case_assistant_live_workflow(tmp_path,monkeypatch):
    monkeypatch.setenv('JWT_SECRET','test-only-private-key-12345678901234567890')
    get_settings.cache_clear()
    engine=build_engine('sqlite:///'+str(tmp_path/'test-only.db'));Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False)
    with factory() as db:
        admin=bootstrap(db,'admin','test-password-1234')
        a=MissingPerson(source_record_id='TEST-MP-1',full_name='TEST ONLY Alpha',age_min=8,age_max=8,sex='female')
        b=MissingPerson(source_record_id='TEST-MP-2',full_name='TEST ONLY Beta',age_min=18,age_max=18,sex='male')
        u=UnidentifiedRemains(source_record_id='TEST-UB-1',body_part_or_type='test only',sex='female',estimated_age_min=8,estimated_age_max=8)
        v=UnidentifiedRemains(source_record_id='TEST-UB-2',body_part_or_type='test only',sex='male',estimated_age_min=18,estimated_age_max=18)
        inv=Investigation(title='TEST ONLY Case')
        db.add_all([a,b,u,v,inv]);db.flush()
        db.add_all([CaseRelationship(investigation_id=inv.id,missing_person_id=a.id),MissingPersonDNA(source_record_id='TEST-DNA-1',dna_sample_id='TEST-DNA-1',linked_missing_person_id=a.id),EvidenceItem(missing_person_id=a.id,evidence_type='test-only report')])
        db.flush();run(db,admin.id);db.commit()
        aid,bid,uid,vid,inv_id=a.id,b.id,u.id,v.id,inv.id
    def dep():
        with factory() as db:yield db
    app.dependency_overrides[get_db]=dep
    try:
        with TestClient(app) as client:
            login=client.post('/api/v1/auth/login',json={'username':'admin','password':'test-password-1234'});assert login.status_code==200
            h={'Authorization':'Bearer '+login.json()['access_token']}
            def ask(scope,question,session=None,expected=200):
                r=client.post('/api/v1/chat/private/'+scope,headers=h,json={'question':question,'session_id':session})
                assert r.status_code==expected,r.text
                return r.json()
            scopes=client.get('/api/v1/chat/scopes',headers=h,params={'search':'TEST-MP-2','size':1,'selected_id':aid})
            assert scopes.status_code==200,scopes.text
            assert scopes.json()['total']==1 and scopes.json()['rows'][0]['id']==bid
            assert scopes.json()['selected']['id']==aid
            assert client.get('/api/v1/chat/scopes',headers=h,params={'size':2,'page':2}).json()['total']==5
            assert client.get('/api/v1/chat/scopes').status_code in (401,403)
            # Linked and unlinked record boards, plus workflow investigation.
            for scope in (aid,inv_id,bid,uid,vid):
                assert ask(scope,'Summarize this case')['status']=='answered'
            a1=ask(aid,'List missing persons in this case')
            assert [r['id'] for r in a1['structured']['rows']]==[aid]
            b1=ask(bid,'List missing persons in this case')
            assert [r['id'] for r in b1['structured']['rows']]==[bid]
            assert ask(bid,'List missing persons',a1['session_id'],403)
            assert ask(aid,'Show DNA status')['status']=='answered'
            assert '1 linked profiles' in ask(aid,'Show DNA status')['answer']
            assert 'No linked DNA profiles' in ask(bid,'Show DNA status')['answer']
            assert 'dental notes' in ask(aid,'What evidence is missing?')['answer']
            assert 'age min: 8' in ask(aid,'What is their age?')['answer']
            assert 'missing data' in ask(aid,'What is their height?')['answer']
            filtered=ask(inv_id,'List missing persons below 10 years')
            assert filtered['structured']['total_count']==1
            assert ask(inv_id,'count them',filtered['session_id'])['structured']['response_type']=='number'
            assert ask(aid,'List missing persons id: TEST-MP-2')['status']=='no_data'
            result=ask(aid,'Show candidate matches')
            assert result['structured']['total_count']==2
            assert {r['missing_person_id'] for r in result['structured']['rows']}=={aid}
            explained=ask(aid,'Why is candidate TEST-UB-1 ranked #1?')
            assert explained['status']=='answered' and explained['proof'][0]['attributes']
            why=ask(aid,'Why?',explained['session_id']);assert why['proof'][0]['candidate_id']==explained['proof'][0]['candidate_id']
            assert ask(aid,'Why is candidate TEST-UB-999 ranked #1?')['status']=='no_data'
            assert ask(aid,'List missing persons',b1['session_id'],403)
            assert ask('unknown','Summarize this case',expected=403)
            r=client.get('/api/v1/chat/results/'+result['session_id'],headers=h,params={'case_id':aid})
            assert r.status_code==200 and r.json()['total_count']==2
            assert client.get('/api/v1/chat/results/'+result['session_id'],headers=h,params={'case_id':bid}).status_code==403
            hist=client.get('/api/v1/chat/history',headers=h,params={'case_id':bid}).json()
            assert hist['session_id']==b1['session_id'] or all(aid not in str(m) for m in hist['messages'])
            r=client.get('/api/v1/reports/dossier/'+bid+'/json',headers=h)
            assert r.status_code==200,r.text
            assert [x['id'] for x in r.json()['missing persons']]==[bid]
            global_result=client.post('/api/v1/chat/global',headers=h,json={'question':'List missing persons'}).json()
            assert global_result['structured']['total_count']==2
            # Change/remove a linked record; existing private session must not
            # silently return a former scope.
            with factory() as db:
                link=db.scalar(select(CaseRelationship).where(CaseRelationship.investigation_id==inv_id));from app.db.base import utcnow
                link.deleted_at=utcnow();db.commit()
            assert ask(inv_id,'List missing persons')['structured']['total_count']==0
    finally:
        app.dependency_overrides.clear();engine.dispose();get_settings.cache_clear()
