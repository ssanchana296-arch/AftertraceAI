from test_hardening import db
from app.services.bootstrap import bootstrap
from app.services.chatbot.orchestrator import answer
from app.services.chatbot.record_queries import MODELS
from fastapi import HTTPException
import pytest

def test_10000_empty_database_variations(db):
    user=bootstrap(db,'admin','test-password-1234');db.flush()
    session=None
    kinds=list(MODELS)
    for i in range(10000):
        kind=kinds[i%len(kinds)]
        question=f'{["show","count","how many","list"][i%4]} {kind} id: absent-{i}'
        if i%10==1:question='count them'
        result=answer(db,user.id,question,session_id=session);session=result['session_id']
        assert result['status']=='no_data' and result['answer']=='No matching record found in uploaded datasets'
        if i%100==0:
            with pytest.raises(HTTPException) as exc:answer(db,user.id,question,'unauthorized',session)
            assert exc.value.status_code==403
        if i%100==0:db.flush()

# Populated acceptance is separate from the legacy empty-database regression.
