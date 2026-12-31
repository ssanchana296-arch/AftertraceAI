from app.services.phase2.engine import unify,forward_chain,backward_chain
from app.services.phase2.knowledge_base import RULES
if __name__=='__main__':
    assert unify(('p','?x'),('p','symbol'))=={'?x':'symbol'}
    assert not backward_chain(('review_dna','?x'),[],RULES)
    print('Empty knowledge base and unification passed')
