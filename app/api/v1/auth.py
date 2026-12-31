from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.governance import User,Role
from app.core.security import verify_password,issue_token
from app.schemas.auth import LoginInput
router=APIRouter()
@router.post('/login')
def login(body:LoginInput,db=Depends(get_db)):
    u=db.scalar(select(User).where(User.username==body.username))
    if not u or not u.active or not verify_password(body.password,u.password_hash):raise HTTPException(401,'Invalid credentials')
    if db.get(Role,u.role_id).name != "admin":raise HTTPException(403,"Local administrator account required")
    return {'access_token':issue_token(u.id),'token_type':'bearer'}
