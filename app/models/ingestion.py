from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, event
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Identity, Timestamped, SoftDelete

class DatasetVersion(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'dataset_versions'
    dataset_type = mapped_column(String(40) ,nullable=False,index=True)
    filename = mapped_column(String(255) ,nullable=False)
    sha256 = mapped_column(String(64) ,nullable=False)
    mode = mapped_column(String(20) ,nullable=False)
    status = mapped_column(String(20) ,nullable=False)
    mapping = mapped_column(JSON ,nullable=False)
    row_count = mapped_column(Integer ,nullable=False,default=0)

class UploadBatch(Base, Identity, Timestamped):
    __tablename__ = 'upload_batches'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=False,index=True)
    status = mapped_column(String(30) ,nullable=False)
    errors = mapped_column(JSON)

class ColumnMapping(Base, Identity, Timestamped):
    __tablename__ = 'column_mappings'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=False,index=True)
    source_column = mapped_column(String(255) ,nullable=False)
    canonical_column = mapped_column(String(255) ,nullable=False)

class SchemaDiscovery(Base, Identity, Timestamped):
    __tablename__ = 'schema_discovery'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=False,index=True)
    columns = mapped_column(JSON ,nullable=False)

class StagingRow(Base, Identity, Timestamped):
    __tablename__ = 'staging_rows'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=False,index=True)
    row_number = mapped_column(Integer ,nullable=False)
    raw_data = mapped_column(JSON ,nullable=False)
    normalized_data = mapped_column(JSON)
    validation_errors = mapped_column(JSON)
