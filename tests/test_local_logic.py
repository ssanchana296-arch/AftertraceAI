from app.services.chatbot.logic import *
def test_inference():
    facts=facts_for_row({'id':'fixture','age_min':None})
    goal=('requires_review','fixture')
    assert goal in forward_chain(facts)
    assert backward_chain(goal,facts)
    assert resolution(goal,facts)['steps'][-1]['resolvent']==[]
    assert resolution(('requires_review','other'),facts)['status']=='UNKNOWN'
