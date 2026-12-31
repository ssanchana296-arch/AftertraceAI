from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, event
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Identity, Timestamped, SoftDelete

class Task(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'tasks'
    investigation_id = mapped_column(String(36) ,ForeignKey("investigations.id", ondelete="RESTRICT"),nullable=False,index=True)
    assigned_user_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=True,index=True)
    title = mapped_column(String(255) ,nullable=False)
    status = mapped_column(String(30) ,default="open")
    due_date = mapped_column(Date)
    notes = mapped_column(Text)
