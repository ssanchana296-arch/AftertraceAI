from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.api.deps import get_db
from app.db.base import Base
from app.db.session import build_engine
from app.services.bootstrap import bootstrap
from app.core.config import get_settings

def test_new_api(tmp_path,monkeypatch):
    monkeypatch.setenv('JWT_SECRET','test-only-secret-not-for-production-123456789');get_settings.cache_clear()
    engine=build_engine('sqlite:///'+str(tmp_path/'empty.db'));Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine)
    with factory() as db:
        bootstrap(db,'admin','test-password-1234');db.commit()
    def dependency():
        with factory() as db: yield db
    app.dependency_overrides[get_db]=dependency
    try:
        with TestClient(app) as client:
            r=client.post('/api/v1/auth/login',json={'username':'admin','password':'test-password-1234'});assert r.status_code==200,r.text
            h={'Authorization':'Bearer '+r.json()['access_token']}
            assert client.get('/api/v1/dashboard/totals',headers=h).json()=={'candidates':0,'investigations':0}
            assert client.get('/api/v1/ingestion/versions',headers=h).json()==[]
            roles=client.get('/api/v1/admin/roles',headers=h).json();assert [r['name'] for r in roles]==['admin']
            r=client.post('/api/v1/admin/users',headers=h,json={'username':'other','password':'test-password-1234','role_id':roles[0]['id']});assert r.status_code==409,r.text
            users=client.get('/api/v1/admin/users',headers=h).json()
            assert len(users)==1 and 'password_hash' not in users[0]
            assert client.get('/api/v1/admin/settings',headers=h).json()['offline'] is True
    finally:
        app.dependency_overrides.clear();engine.dispose();get_settings.cache_clear()
