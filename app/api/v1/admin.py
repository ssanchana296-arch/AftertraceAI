from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.governance import User,AuditLog
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.get('/users')
def users(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'manage_users');return [snapshot(x) for x in db.scalars(select(User))]
@router.get('/audit')
def audit(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'audit');return [snapshot(x) for x in db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(1000))]

from pydantic import BaseModel, Field
from app.models.governance import Role
from app.core.security import hash_password
from app.services.audit.logger import log
from app.core.config import get_settings
class NewUser(BaseModel):
    username: str = Field(min_length=1,max_length=100)
    password: str = Field(min_length=12,max_length=128)
    role_id: str
class UserAccess(BaseModel):
    active: bool
@router.get('/roles')
def roles(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'manage_users');return [snapshot(x) for x in db.scalars(select(Role))]
@router.post('/users')
def create_user(body:NewUser,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'manage_users')
    raise HTTPException(409,'Single administrator mode: account creation disabled')
@router.patch('/users/{user_id}')
def change_user(user_id:str,body:UserAccess,db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'manage_users');u=db.get(User,user_id)
    if not u or user_id==uid: raise ValueError('Cannot change own access or unknown user')
    old=snapshot(u);u.active=body.active;log(db,uid,'change_access',u,old);db.commit();return snapshot(u)
@router.get('/settings')
def settings(db=Depends(get_db),uid=Depends(actor)):
    authorize(db,uid,'read');s=get_settings();return {'offline':True,'token_minutes':s.token_minutes,'upload_max_bytes':s.upload_max_bytes,'synthetic_generation':False}
