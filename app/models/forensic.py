from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, event
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Identity, Timestamped, SoftDelete

class MissingPerson(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'missing_persons'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_row = mapped_column(Integer)
    source_record_id = mapped_column(String(200) ,nullable=False,index=True)
    sex = mapped_column(String(30))
    blood_group = mapped_column(String(5))
    eye_color = mapped_column(String(80))
    hair_color = mapped_column(String(80))
    complexion = mapped_column(String(80))
    distinctive_marks = mapped_column(Text)
    dental_notes = mapped_column(Text)
    personal_effects = mapped_column(Text)
    district = mapped_column(String(120))
    state = mapped_column(String(120))
    latitude = mapped_column(Float)
    longitude = mapped_column(Float)
    police_station = mapped_column(String(200))
    case_status = mapped_column(String(30) ,nullable=False,default='open')
    notes = mapped_column(Text)
    full_name = mapped_column(String(255) ,nullable=False)
    aliases = mapped_column(JSON)
    age_min = mapped_column(Integer)
    age_max = mapped_column(Integer)
    height_cm = mapped_column(Float)
    weight_kg = mapped_column(Float)
    clothing_description = mapped_column(Text)
    last_seen_date = mapped_column(Date)
    last_seen_location = mapped_column(Text)
    fir_number = mapped_column(String(120))
    reporting_contact = mapped_column(Text)

class UnidentifiedRemains(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'unidentified_remains'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_row = mapped_column(Integer)
    source_record_id = mapped_column(String(200) ,nullable=False,index=True)
    sex = mapped_column(String(30))
    blood_group = mapped_column(String(5))
    eye_color = mapped_column(String(80))
    hair_color = mapped_column(String(80))
    complexion = mapped_column(String(80))
    distinctive_marks = mapped_column(Text)
    dental_notes = mapped_column(Text)
    personal_effects = mapped_column(Text)
    district = mapped_column(String(120))
    state = mapped_column(String(120))
    latitude = mapped_column(Float)
    longitude = mapped_column(Float)
    police_station = mapped_column(String(200))
    case_status = mapped_column(String(30) ,nullable=False,default='open')
    notes = mapped_column(Text)
    body_part_or_type = mapped_column(String(100) ,nullable=False)
    estimated_age_min = mapped_column(Integer)
    estimated_age_max = mapped_column(Integer)
    estimated_height_cm = mapped_column(Float)
    estimated_weight_kg = mapped_column(Float)
    clothing_found = mapped_column(Text)
    discovery_date = mapped_column(Date)
    post_mortem_interval_days = mapped_column(Float)
    discovery_location = mapped_column(Text)
    recovery_circumstances = mapped_column(Text)

class Investigation(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'investigations'
    title = mapped_column(String(255) ,nullable=False)
    status = mapped_column(String(30) ,nullable=False,default="open")
    priority = mapped_column(String(20) ,default="normal")
    assigned_user_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=True,index=True)

class CaseRelationship(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'case_relationships'
    __table_args__ = (CheckConstraint("(missing_person_id IS NOT NULL AND unidentified_id IS NULL) OR (missing_person_id IS NULL AND unidentified_id IS NOT NULL)"),)
    investigation_id = mapped_column(String(36) ,ForeignKey("investigations.id", ondelete="RESTRICT"),nullable=False,index=True)
    missing_person_id = mapped_column(String(36) ,ForeignKey("missing_persons.id", ondelete="RESTRICT"),nullable=True,index=True)
    unidentified_id = mapped_column(String(36) ,ForeignKey("unidentified_remains.id", ondelete="RESTRICT"),nullable=True,index=True)

class EvidenceItem(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'evidence_items'
    __table_args__ = (CheckConstraint("(CASE WHEN missing_person_id IS NULL THEN 0 ELSE 1 END + CASE WHEN unidentified_id IS NULL THEN 0 ELSE 1 END + CASE WHEN investigation_id IS NULL THEN 0 ELSE 1 END) = 1"),)
    missing_person_id = mapped_column(String(36) ,ForeignKey("missing_persons.id", ondelete="RESTRICT"),nullable=True,index=True)
    unidentified_id = mapped_column(String(36) ,ForeignKey("unidentified_remains.id", ondelete="RESTRICT"),nullable=True,index=True)
    investigation_id = mapped_column(String(36) ,ForeignKey("investigations.id", ondelete="RESTRICT"),nullable=True,index=True)
    evidence_type = mapped_column(String(50) ,nullable=False)
    filename = mapped_column(String(255))
    storage_key = mapped_column(String(255))
    sha256 = mapped_column(String(64))
    notes = mapped_column(Text)

class MissingPersonDNA(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'missing_person_dna'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_row = mapped_column(Integer)
    source_record_id = mapped_column(String(200) ,nullable=False,index=True)
    dna_sample_id = mapped_column(String(200) ,nullable=False,index=True)
    sample_type = mapped_column(String(100))
    str_profile_json = mapped_column(JSON)
    mt_dna_haplogroup = mapped_column(String(100))
    y_str_markers = mapped_column(JSON)
    lab_name = mapped_column(String(200))
    collection_date = mapped_column(Date)
    verified_status = mapped_column(String(30) ,nullable=False,default='unverified')
    notes = mapped_column(Text)
    linked_missing_person_id = mapped_column(String(36) ,ForeignKey("missing_persons.id", ondelete="RESTRICT"),nullable=True,index=True)
    evidence_id = mapped_column(String(36) ,ForeignKey("evidence_items.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_link_id = mapped_column(String(200))
    donor_relation = mapped_column(String(30) ,nullable=False,default="self")

class UnidentifiedPersonDNA(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'unidentified_person_dna'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_row = mapped_column(Integer)
    source_record_id = mapped_column(String(200) ,nullable=False,index=True)
    dna_sample_id = mapped_column(String(200) ,nullable=False,index=True)
    sample_type = mapped_column(String(100))
    str_profile_json = mapped_column(JSON)
    mt_dna_haplogroup = mapped_column(String(100))
    y_str_markers = mapped_column(JSON)
    lab_name = mapped_column(String(200))
    collection_date = mapped_column(Date)
    verified_status = mapped_column(String(30) ,nullable=False,default='unverified')
    notes = mapped_column(Text)
    linked_unidentified_id = mapped_column(String(36) ,ForeignKey("unidentified_remains.id", ondelete="RESTRICT"),nullable=True,index=True)
    evidence_id = mapped_column(String(36) ,ForeignKey("evidence_items.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_link_id = mapped_column(String(200))
    body_part_source = mapped_column(String(100))
    degradation_level = mapped_column(String(30))

class ChainOfCustodyEvent(Base, Identity, Timestamped):
    __tablename__ = 'chain_of_custody_events'
    evidence_id = mapped_column(String(36) ,ForeignKey("evidence_items.id", ondelete="RESTRICT"),nullable=False,index=True)
    actor_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=False,index=True)
    event_type = mapped_column(String(40) ,nullable=False)
    event_time = mapped_column(DateTime(timezone=True) ,nullable=False)
    storage_location = mapped_column(Text ,nullable=False)
    notes = mapped_column(Text)

class Sighting(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'sightings'
    missing_person_id = mapped_column(String(36) ,ForeignKey("missing_persons.id", ondelete="RESTRICT"),nullable=False,index=True)
    observed_at = mapped_column(DateTime(timezone=True) ,nullable=False)
    location = mapped_column(Text ,nullable=False)
    latitude = mapped_column(Float)
    longitude = mapped_column(Float)
    verification_status = mapped_column(String(30) ,default="unverified")
    notes = mapped_column(Text)

class CaseNote(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'case_notes'
    investigation_id = mapped_column(String(36) ,ForeignKey("investigations.id", ondelete="RESTRICT"),nullable=False,index=True)
    author_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=False,index=True)
    body = mapped_column(Text ,nullable=False)
