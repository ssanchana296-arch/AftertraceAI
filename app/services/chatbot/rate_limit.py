from sqlalchemy import select
from app.models.governance import RateLimitBucket
from app.db.base import utcnow
from datetime import timedelta
from fastapi import HTTPException
def check(db,actor):
    now=utcnow();b=db.scalar(select(RateLimitBucket).where(RateLimitBucket.user_id==actor,RateLimitBucket.window_start>=now-timedelta(minutes=1)).with_for_update())
    if not b:b=RateLimitBucket(user_id=actor,window_start=now,count=0);db.add(b)
    if b.count>=60:raise HTTPException(429,'Rate limit exceeded')
    b.count+=1;db.flush()
