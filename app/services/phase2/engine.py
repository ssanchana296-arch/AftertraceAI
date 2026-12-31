def unify(a,b,bindings=None):
    env=dict(bindings or {})
    def resolve(x):
        while isinstance(x,str) and x.startswith('?') and x in env: x=env[x]
        return x
    def occurs(v,x):
        x=resolve(x)
        return v==x or isinstance(x,tuple) and any(occurs(v,i) for i in x)
    def visit(x,y):
        x,y=resolve(x),resolve(y)
        if x==y:return True
        if isinstance(x,str) and x.startswith('?'):
            if occurs(x,y):return False
            env[x]=y;return True
        if isinstance(y,str) and y.startswith('?'):return visit(y,x)
        return isinstance(x,tuple) and isinstance(y,tuple) and len(x)==len(y) and all(visit(i,j) for i,j in zip(x,y))
    return env if visit(a,b) else None

def substitute(term,env):
    if isinstance(term,tuple):return tuple(substitute(x,env) for x in term)
    return substitute(env[term],env) if isinstance(term,str) and term in env else term

def forward_chain(facts,rules):
    proof={f:{'fact':f} for f in facts}
    changed=True
    while changed:
        changed=False
        for name,body,head in rules:
            states=[({},[])]
            for atom in body:
                states=[(e,used+[f]) for env,used in states for f in list(proof) if (e:=unify(atom,f,env)) is not None]
            for env,used in states:
                result=substitute(head,env)
                if result not in proof:
                    proof[result]={'rule':name,'bindings':env,'premises':used};changed=True
    return proof

def backward_chain(goal,facts,rules):
    # Finite Datalog closure with goal-directed proof extraction.
    closure=forward_chain(facts,rules)
    def trace(f):
        p=closure[f];return {**p,'children':[trace(x) for x in p.get('premises',[])]}
    return [trace(f) for f in closure if unify(goal,f) is not None]
