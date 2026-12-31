from app.services.chatbot.structured import parse_age,age_matches
from app.services.chatbot.orchestrator import intent,slots

def test_age_boundaries():
    for phrase,expected in [('below ten',False),('at most 10',True),('above 10',False),('at least 10',True),('exactly 10',True)]:
        assert age_matches({'age_min':10,'age_max':10},parse_age(phrase)) is expected
    assert not age_matches({'age_min':None,'age_max':None},parse_age('under 10'))
    assert not age_matches({'age_min':8,'age_max':12},parse_age('under 10'))

def test_intents():
    assert intent('show missing children younger than ten')=='missing persons'
    assert intent('list unidentified bodies')=='unidentified remains'
    assert slots('missing persons below ten')['age_condition']==('below',10)
