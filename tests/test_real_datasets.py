"""No generated records: provide five original files and independent expectations."""
import os,json
from pathlib import Path
import pytest
from test_hardening import db
from app.services.bootstrap import bootstrap
from app.services.ingestion.pipeline import upload
from app.services.chatbot.orchestrator import answer
from app.services.chatbot.record_queries import MODELS
from app.services.relationships.manager import active
from app.services.ingestion.canonical_fields import MODELS as DATASETS

@pytest.fixture
def populated(db):
    root=os.environ.get('AFTERTRACE_TEST_DATA')
    if not root:pytest.skip('Set AFTERTRACE_TEST_DATA to user-supplied dataset directory')
    root=Path(root); manifest=json.loads((root/'manifest.json').read_text())
    admin=bootstrap(db,'test-admin','test-password-1234');db.flush()
    for kind in DATASETS:
        spec=manifest['datasets'][kind];path=root/spec['file']
        upload(db,admin.id,kind,path.name,path.read_bytes(),mapping=spec.get('mapping'));db.commit()
        assert len(active(db,DATASETS[kind]))==spec['expected_count']
    return db,admin,manifest

def test_populated_ingestion(populated):
    db,admin,manifest=populated
    from app.models.correlation import CandidatePair
    assert sum(x.current for x in db.query(CandidatePair))==manifest['expected_current_pairs']

def test_populated_10000(populated):
    db,admin,manifest=populated
    cases=manifest['chat_expectations'];assert cases
    questions=[]
    for case in cases:
        for q in case['questions']:questions.append((q,case))
    assert len({q for q,c in questions})>=10000, 'Supply 10,000 distinct independently labeled questions'
    sessions={}
    for q,case in questions[:10000]:
        group=case.get('session_group');result=answer(db,admin.id,q,case.get('scope_id'),sessions.get(group) if group else None)
        if group:sessions[group]=result['session_id']
        assert result['status']==case['status'],q
        assert result['answer']==case['answer'],q
        db.commit()
