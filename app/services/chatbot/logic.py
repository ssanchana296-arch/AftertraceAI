"""Bounded, query-local Horn inference with explicit proof provenance."""
from app.services.phase2.engine import unify, substitute

RULES = [(f'R{i:03}', [('record', '?x'), ('missing_field','?x',field)], ('review_field','?x',field)) for i,field in enumerate(('age_min','age_max','last_seen_location','last_seen_date','estimated_age_min','estimated_age_max','discovery_location','discovery_date','case_status','sex','height_min','height_max','full_name','collection_date','storage_key'),1)]
RULES += [('R016',[('review_field','?x','?field')],('requires_review','?x'))]

def facts_for_row(row):
    return [('record',row['id'])]+[('missing_field',row['id'],k) for k,v in row.items() if v is None or v=='']

def forward_chain(facts,rules=RULES,limit=10000):
    proof={f:{'fact':f} for f in facts}
    for _ in range(64):
        old=len(proof)
        for name,body,head in rules:
            states=[({},[])]
            for atom in body:
                states=[(e,p+[f]) for env,p in states for f in proof if f[0]==atom[0] and (e:=unify(atom,f,env)) is not None]
                if len(states)>limit: raise ValueError('Inference search limit reached')
            for env,p in states:
                f=substitute(head,env);proof.setdefault(f,{'fact':f,'rule':name,'bindings':env,'premises':p})
                if len(proof)>limit: raise ValueError('Inference search limit reached')
        if len(proof)==old:return proof
    raise ValueError('Inference search limit reached')

def backward_chain(goal,facts,rules=RULES):
    def solve(g,path):
        if g in path or len(path)>=32:return
        for f in facts:
            if unify(g,f) is not None:yield f,{'fact':f}
        for name,body,head in rules:
            env=unify(head,g)
            if env is None:continue
            states=[(env,[])]
            for atom in body:
                nxt=[]
                for e,p in states:
                    for f,t in solve(substitute(atom,e),path+(g,)):
                        b=unify(atom,f,e)
                        if b is not None:nxt.append((b,p+[t]))
                states=nxt
            for e,p in states:
                f=substitute(head,e);yield f,{'fact':f,'rule':name,'bindings':e,'children':p}
    return [t for _,t in solve(goal,())]

def resolution(goal,facts,rules=RULES):
    # Ground Horn resolution: resolve each negative antecedent with a proven unit.
    closure=forward_chain(facts,rules)
    if goal not in closure:return {'status':'UNKNOWN','negated_query':goal,'steps':[]}
    steps=[];seen=set()
    def visit(f):
        if f in seen:return
        seen.add(f);p=closure[f]
        for x in p.get('premises',[]):visit(x)
        if 'rule' in p:steps.append({'rule':p['rule'],'cnf':[(False,x) for x in p['premises']]+[(True,f)],'unit_resolvent':f,'bindings':p['bindings']})
    visit(goal);steps.append({'complementary_units':[(True,goal),(False,goal)],'resolvent':[]})
    return {'status':'PROVED','negated_query':goal,'steps':steps}
