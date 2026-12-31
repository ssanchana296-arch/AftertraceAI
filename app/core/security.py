from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import HTTPException
from app.core.config import get_settings
_hasher=PasswordHasher()
def hash_password(password: str) -> str:
    if len(password)<12: raise ValueError('Password must contain at least 12 characters')
    return _hasher.hash(password)
def verify_password(password: str, encoded: str) -> bool:
    try: return _hasher.verify(encoded,password)
    except (VerificationError, InvalidHashError): return False
def issue_token(user_id: str) -> str:
    s=get_settings(); now=datetime.now(timezone.utc)
    return jwt.encode({'sub':user_id,'iss':s.jwt_issuer,'iat':now,'exp':now+timedelta(minutes=s.token_minutes)},s.signing_key(),algorithm='HS256')
def decode_token(token: str) -> str:
    s=get_settings()
    try:
        return jwt.decode(token,s.signing_key(),algorithms=['HS256'],issuer=s.jwt_issuer,options={'require':['sub','iss','iat','exp']})['sub']
    except jwt.InvalidTokenError as exc: raise HTTPException(401,'Invalid or expired token') from exc
