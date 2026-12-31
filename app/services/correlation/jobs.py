"""Single-process background correlation; persisted results committed atomically."""
from threading import Lock, Thread
from app.db.session import SessionLocal
from .engine import run
lock=Lock()
state={'status':'idle'}
def status():
    with lock:return dict(state)
def start(actor):
    with lock:
        if state['status']=='running':return dict(state)
        state.clear();state.update(status='running',processed=0)
    def progress(n):
        with lock:state['processed']=n
    def work():
        try:
            with SessionLocal() as db:
                result=run(db,actor,progress=progress);db.commit();rid=result.id
            outcome={'status':'completed','run_id':rid,'processed':status().get('processed',0)}
        except Exception as exc:
            outcome={'status':'failed','error':str(exc)}
        with lock:state.clear();state.update(outcome)
    Thread(target=work,daemon=True).start()
    return status()
