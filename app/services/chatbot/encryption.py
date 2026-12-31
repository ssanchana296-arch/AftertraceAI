from cryptography.fernet import Fernet
import os,hashlib,base64
from app.core.config import get_settings
def cipher():
    key=os.environ.get('CHAT_ENCRYPTION_KEY')
    return Fernet(key.encode() if key else base64.urlsafe_b64encode(hashlib.sha256(('aftertrace-chat:'+get_settings().signing_key()).encode()).digest()))
def encrypt(text):return cipher().encrypt(text.encode()).decode()
def decrypt(text):return cipher().decrypt(text.encode()).decode()
