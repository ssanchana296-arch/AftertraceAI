from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
class Base(DeclarativeBase): pass
def utcnow(): return datetime.now(timezone.utc)
class Identity:
    id: Mapped[str] = mapped_column(String(36),primary_key=True,default=lambda:str(uuid4()))
class Timestamped:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=utcnow,nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=utcnow,onupdate=utcnow,nullable=False)
class SoftDelete:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True),index=True)
