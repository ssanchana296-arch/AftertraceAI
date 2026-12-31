from sqlalchemy.orm import Session
from app.db.base import Base
from app.db.session import build_engine
from app.models.forensic import MissingPerson
from app.services.chatbot.table_results import table_result

def test_pagination_and_age(tmp_path):
    engine=build_engine('sqlite:///'+str(tmp_path/'fixture.db'));Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all([MissingPerson(source_record_id=str(i),full_name='TEST FIXTURE',age_min=i%20,age_max=i%20) for i in range(100)])
        db.commit()
        a=table_result(db,'missing persons',None,None,{'age_condition':('below',10)})
        b=table_result(db,'missing persons',None,None,{'age_condition':('below',10)},page=2)
        assert a['total_count']==b['total_count']==50
        assert len(a['rows'])==len(b['rows'])==25
        assert not {r['id'] for r in a['rows']} & {r['id'] for r in b['rows']}
        assert all(r['age_max']<10 for r in a['rows']+b['rows'])
