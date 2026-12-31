import pytest
from sqlalchemy import select,text,func
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from app.db.base import Base
from app.db.session import build_engine
from app.models.governance import AuditLog
from app.models.forensic import MissingPerson
from app.services.bootstrap import bootstrap
from app.services.chatbot.orchestrator import answer
from fastapi import HTTPException
@pytest.fixture
def db(tmp_path,monkeypatch):
    from app.core.config import get_settings
    monkeypatch.setenv('JWT_SECRET','test-only-secret-not-for-production-123456789');get_settings.cache_clear()
    engine=build_engine('sqlite:///'+str(tmp_path/'test.db'));Base.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    engine.dispose();get_settings.cache_clear()
def test_empty(db):
    for table in Base.metadata.sorted_tables: assert db.scalar(select(func.count()).select_from(table))==0
def test_audit_trigger(db):
    bootstrap(db,'admin','test-password-1234');db.commit()
    for action in ('UPDATE','DELETE'):
        db.execute(text(f"CREATE TRIGGER audit_no_{action.lower()} BEFORE {action} ON audit_logs BEGIN SELECT RAISE(ABORT, 'Immutable audit'); END"))
    db.commit()
    for sql in ('UPDATE audit_logs SET action=\'x\'','DELETE FROM audit_logs'):
        with pytest.raises(DBAPIError):db.execute(text(sql))
        db.rollback()
def test_private_denied(db):
    user=bootstrap(db,'admin','test-password-1234');db.flush()
    with pytest.raises(HTTPException) as exc:answer(db,user.id,'show missing persons','absent')
    assert exc.value.status_code==403
