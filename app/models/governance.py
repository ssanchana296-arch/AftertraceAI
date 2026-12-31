from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, event
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Identity, Timestamped, SoftDelete

class Role(Base, Identity, Timestamped):
    __tablename__ = 'roles'
    name = mapped_column(String(40) ,unique=True,nullable=False)

class User(Base, Identity, Timestamped):
    __tablename__ = 'users'
    role_id = mapped_column(String(36) ,ForeignKey("roles.id", ondelete="RESTRICT"),nullable=False,index=True)
    username = mapped_column(String(100) ,unique=True,nullable=False)
    password_hash = mapped_column(Text ,nullable=False)
    active = mapped_column(Boolean ,default=True,nullable=False)

class CaseAccess(Base, Identity, Timestamped):
    __tablename__ = 'case_access'
    __table_args__ = (UniqueConstraint("user_id","investigation_id"),)
    user_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=False,index=True)
    investigation_id = mapped_column(String(36) ,ForeignKey("investigations.id", ondelete="RESTRICT"),nullable=False,index=True)

class AuditLog(Base, Identity, Timestamped):
    __tablename__ = 'audit_logs'
    user_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=True,index=True)
    role = mapped_column(String(40) ,nullable=False)
    action = mapped_column(String(60) ,nullable=False)
    entity_type = mapped_column(String(80) ,nullable=False)
    entity_id = mapped_column(String(200) ,nullable=False)
    old_value_json = mapped_column(JSON)
    new_value_json = mapped_column(JSON)

class ChatSession(Base, Identity, Timestamped):
    __tablename__ = 'chat_sessions'
    user_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=False,index=True)
    investigation_id = mapped_column(String(36) ,ForeignKey("investigations.id", ondelete="RESTRICT"),nullable=True,index=True)
    scope = mapped_column(String(20) ,nullable=False)
    context = mapped_column(JSON)

class ChatMessage(Base, Identity, Timestamped):
    __tablename__ = 'chat_messages'
    session_id = mapped_column(String(36) ,ForeignKey("chat_sessions.id", ondelete="RESTRICT"),nullable=False,index=True)
    role = mapped_column(String(20) ,nullable=False)
    content = mapped_column(Text ,nullable=False)
    proof = mapped_column(JSON)

class RateLimitBucket(Base, Identity, Timestamped):
    __tablename__ = 'rate_limit_buckets'
    user_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=False,index=True)
    window_start = mapped_column(DateTime(timezone=True) ,nullable=False)
    count = mapped_column(Integer ,nullable=False,default=0)

class RetentionMetadata(Base, Identity, Timestamped):
    __tablename__ = 'retention_metadata'
    entity_type = mapped_column(String(80) ,nullable=False)
    retention_days = mapped_column(Integer ,nullable=False)
