from fastapi import Depends,HTTPException
from fastapi.security import HTTPBearer
from app.db.session import get_db
from app.core.security import decode_token
from app.models.governance import User,Role
bearer=HTTPBearer()
def actor(token=Depends(bearer),db=Depends(get_db)):
    uid=decode_token(token.credentials);u=db.get(User,uid)
    if not u or not u.active:raise HTTPException(401,'Inactive account')
    if db.get(Role,u.role_id).name != "admin":raise HTTPException(403,"Local administrator account required")
    return uid
