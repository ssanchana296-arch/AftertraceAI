from .forensic import Contract
from pydantic import Field
class LoginInput(Contract):
    username: str=Field(min_length=1,max_length=100)
    password: str=Field(min_length=1,max_length=1024)
class TokenResponse(Contract):
    access_token: str
    token_type: str='bearer'
