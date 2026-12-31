from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, event
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Identity, Timestamped, SoftDelete

class PublicReport(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'public_reports'
    description = mapped_column(Text ,nullable=False)
    contact = mapped_column(Text)
    location = mapped_column(Text)
    observed_at = mapped_column(DateTime(timezone=True))
    status = mapped_column(String(30) ,default="pending_review")
    sighting_id = mapped_column(String(36) ,ForeignKey("sightings.id", ondelete="RESTRICT"),nullable=True,index=True)
    reviewer_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=True,index=True)
