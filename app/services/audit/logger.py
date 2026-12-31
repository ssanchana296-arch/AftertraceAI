from sqlalchemy import inspect, event
from sqlalchemy.orm import Session
from fastapi.encoders import jsonable_encoder
from app.models.governance import AuditLog, User, Role
from app.core.rbac import require_permission

def actor_role(db, actor):
    user=db.get(User, actor)
    if not user or not user.active: raise PermissionError('Inactive or unknown actor')
    return db.get(Role,user.role_id).name

def authorize(db, actor, permission):
    require_permission(actor_role(db,actor),permission)

def snapshot(obj):
    return jsonable_encoder({c.key:getattr(obj,c.key) for c in inspect(obj).mapper.column_attrs if c.key!='password_hash'}) if obj is not None else None

def log(db, actor, action, obj, old=None):
    db.flush()
    db.add(AuditLog(user_id=actor,role=actor_role(db,actor) if actor else 'system',action=action,entity_type=obj.__tablename__,entity_id=obj.id,old_value_json=old,new_value_json=snapshot(obj)))

@event.listens_for(Session,'before_flush')
def protect_audit(session, *_):
    if any(isinstance(x,AuditLog) for x in session.deleted) or any(isinstance(x,AuditLog) and session.is_modified(x) for x in session.dirty):
        raise ValueError('Audit entries are immutable')
