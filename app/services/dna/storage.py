import hashlib, os, tempfile
from pathlib import Path
from sqlalchemy import select
from app.core.config import get_settings
from app.models.forensic import EvidenceItem,ChainOfCustodyEvent
from app.services.audit.logger import authorize,log,snapshot
from app.db.base import utcnow
STATES=('collected','sealed','in_transit','lab_received','analyzed','verified','archived')
def attach(db,actor,evidence_id,filename,data):
    authorize(db,actor,'edit_evidence'); e=db.get(EvidenceItem,evidence_id)
    if not e or e.deleted_at or e.storage_key: raise ValueError('Active evidence without an existing file required')
    if not data or len(data)>get_settings().upload_max_bytes: raise ValueError('Invalid file size')
    digest=hashlib.sha256(data).hexdigest(); root=Path(get_settings().storage_dir)/'evidence';root.mkdir(parents=True,exist_ok=True)
    key=e.id+"-"+digest; target=root/key
    with tempfile.NamedTemporaryFile(dir=root,delete=False) as f: f.write(data); temp=f.name
    try:
        os.replace(temp,target)
    finally:
        if os.path.exists(temp): os.unlink(temp)
    db.info.setdefault("pending_evidence_files",set()).add(target)
    old=snapshot(e);e.filename=Path(filename).name;e.sha256=digest;e.storage_key=key;log(db,actor,'attach_file',e,old);return e
def read_verified(e):
    if not e.storage_key or e.storage_key not in (e.sha256,e.id+"-"+e.sha256) or len(e.sha256)!=64 or any(c not in '0123456789abcdef' for c in e.sha256): raise ValueError('Invalid storage key')
    data=(Path(get_settings().storage_dir)/'evidence'/e.storage_key).read_bytes()
    if hashlib.sha256(data).hexdigest()!=e.sha256: raise ValueError('Evidence integrity failure')
    return data
def transition(db,actor,evidence_id,state,location,notes=None):
    authorize(db,actor,'verify_dna' if state=='verified' else 'edit_evidence');e=db.get(EvidenceItem,evidence_id)
    if not e or e.deleted_at or not location.strip(): raise ValueError('Active evidence and location required')
    last=db.scalar(select(ChainOfCustodyEvent).where(ChainOfCustodyEvent.evidence_id==e.id).order_by(ChainOfCustodyEvent.event_time.desc()).limit(1))
    index=STATES.index(last.event_type)+1 if last else 0
    if index>=len(STATES) or STATES[index]!=state: raise ValueError('Invalid custody transition')
    if e.storage_key: read_verified(e)
    event=ChainOfCustodyEvent(evidence_id=e.id,actor_id=actor,event_type=state,event_time=utcnow(),storage_location=location,notes=notes);db.add(event);log(db,actor,'custody',event);return event

from sqlalchemy import event
from sqlalchemy.orm import Session
@event.listens_for(Session,'after_commit')
def committed_files(session):
    session.info.pop('pending_evidence_files',None)
@event.listens_for(Session,'after_rollback')
def rollback_files(session):
    for path in session.info.pop('pending_evidence_files',set()):
        path.unlink(missing_ok=True)
