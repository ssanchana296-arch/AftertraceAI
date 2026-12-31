from sqlalchemy import delete,select
from app.models.governance import ChatMessage,ChatSession
from app.db.base import utcnow
from datetime import timedelta
def purge(db,days):
    if days<1:raise ValueError('Positive retention required')
    return db.execute(delete(ChatMessage).where(ChatMessage.created_at<utcnow()-timedelta(days=days))).rowcount
