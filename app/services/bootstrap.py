from sqlalchemy import select
from app.models.governance import Role, User
from app.core.rbac import Role as RoleName
from app.core.security import hash_password
from app.services.audit.logger import log

def bootstrap(db, username, password):
    if not username.strip(): raise ValueError('Username required')
    roles={r.name:r for r in db.scalars(select(Role))}
    for name in (RoleName.ADMIN,):
        if name not in roles:
            roles[name]=Role(name=name); db.add(roles[name])
    db.flush()
    if db.scalar(select(User.id).limit(1)): return None
    user=User(username=username,password_hash=hash_password(password),role_id=roles[RoleName.ADMIN].id,active=True)
    db.add(user); log(db,None,'bootstrap',user); return user
