from app.services.phase2.engine import backward_chain
from app.services.phase2.knowledge_base import RULES,facts_for
def explain(goal,rows):return backward_chain(goal,facts_for(rows),RULES)
