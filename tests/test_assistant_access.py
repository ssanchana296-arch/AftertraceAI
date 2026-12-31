from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.api.deps import get_db
from app.db.base import Base
from app.db.session import build_engine
from app.services.bootstrap import bootstrap
from app.core.config import get_settings
from app.models.forensic import Investigation

def test_case_history_isolation(tmp_path,monkeypatch):
    monkeypatch.setenv('JWT_SECRET','test-only-secret-not-for-production-123456789');get_settings.cache_clear()
    engine=build_engine('sqlite:///'+str(tmp_path/'fixture.db'));Base.metadata.create_all(engine);factory=sessionmaker(bind=engine)
    with factory() as db:
        bootstrap(db,'admin','test-password-1234');a=Investigation(title='Fixture A');b=Investigation(title='Fixture B');db.add_all([a,b]);db.flush();aid,bid=a.id,b.id;db.commit()
    def dependency():
        with factory() as db:yield db
    app.dependency_overrides[get_db]=dependency
    try:
        with TestClient(app) as client:
            h={'Authorization':'Bearer '+client.post('/api/v1/auth/login',json={'username':'admin','password':'test-password-1234'}).json()['access_token']}
            for path in ['global','private/'+aid,'private/'+bid]:
                r=client.post('/api/v1/chat/'+path,headers=h,json={'question':'List investigations'});assert r.status_code==200,r.text
            for case in [aid,bid]:
                r=client.get('/api/v1/chat/history',headers=h,params={'case_id':case});assert r.status_code==200,r.text
                rows=r.json()['messages'][-1]['response']['structured']['rows'];assert [x['id'] for x in rows]==[case]
            r=client.get('/api/v1/chat/history',headers=h);assert len(r.json()['messages'][-1]['response']['structured']['rows'])==2
            assert client.get('/api/v1/chat/history').status_code in (401,403)
    finally:
        app.dependency_overrides.clear();engine.dispose();get_settings.cache_clear()
