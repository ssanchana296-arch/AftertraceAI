from .forensic import Contract
from app.core.rbac import Role
from pydantic import Field
class UserCreate(Contract):
    username: str=Field(min_length=1,max_length=100)
    password: str=Field(min_length=12,max_length=1024)
    role: Role
