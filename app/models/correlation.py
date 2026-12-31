from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, JSON, ForeignKey, UniqueConstraint, CheckConstraint, event
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, Identity, Timestamped, SoftDelete

class CorrelationRun(Base, Identity, Timestamped):
    __tablename__ = 'correlation_runs'
    status = mapped_column(String(30) ,nullable=False)
    algorithm_version = mapped_column(String(40) ,nullable=False)
    configuration = mapped_column(JSON ,nullable=False)
    completed_at = mapped_column(DateTime(timezone=True))

class CandidatePair(Base, Identity, Timestamped):
    __tablename__ = 'candidate_pairs'
    __table_args__ = (UniqueConstraint("run_id","missing_person_id","unidentified_id"), CheckConstraint("state IN ('compatibility','exclusion','insufficient_information','investigator_confirmed_identification')"), CheckConstraint("evidence_weight_coverage BETWEEN 0 AND 1"), CheckConstraint("raw_weighted_contribution BETWEEN 0 AND 100"), CheckConstraint("adjusted_compatibility BETWEEN 0 AND 100"),)
    run_id = mapped_column(String(36) ,ForeignKey("correlation_runs.id", ondelete="RESTRICT"),nullable=False,index=True)
    missing_person_id = mapped_column(String(36) ,ForeignKey("missing_persons.id", ondelete="RESTRICT"),nullable=False,index=True)
    unidentified_id = mapped_column(String(36) ,ForeignKey("unidentified_remains.id", ondelete="RESTRICT"),nullable=False,index=True)
    raw_weighted_contribution = mapped_column(Float ,nullable=False)
    adjusted_compatibility = mapped_column(Float)
    evidence_weight_coverage = mapped_column(Float ,nullable=False)
    state = mapped_column(String(40) ,nullable=False)
    flags = mapped_column(JSON ,nullable=False)
    current = mapped_column(Boolean ,nullable=False,default=True)

class DNAMatch(Base, Identity, Timestamped):
    __tablename__ = 'dna_matches'
    candidate_id = mapped_column(String(36) ,ForeignKey("candidate_pairs.id", ondelete="RESTRICT"),nullable=False,index=True)
    missing_dna_id = mapped_column(String(36) ,ForeignKey("missing_person_dna.id", ondelete="RESTRICT"),nullable=False,index=True)
    unidentified_dna_id = mapped_column(String(36) ,ForeignKey("unidentified_person_dna.id", ondelete="RESTRICT"),nullable=False,index=True)
    match_type = mapped_column(String(30) ,nullable=False)
    score = mapped_column(Float)
    matched_loci = mapped_column(Integer ,nullable=False)
    compared_loci = mapped_column(Integer ,nullable=False)
    mismatch_count = mapped_column(Integer ,nullable=False)
    breakdown = mapped_column(JSON ,nullable=False)

class AttributeAgreement(Base, Identity, Timestamped):
    __tablename__ = 'attribute_agreements'
    __table_args__ = (CheckConstraint("status IN ('EXACT_MATCH','PARTIAL_MATCH','CONFLICT','HARD_EXCLUSION','MISSING_DATA')"), CheckConstraint("status != 'MISSING_DATA' OR score IS NULL"),)
    candidate_id = mapped_column(String(36) ,ForeignKey("candidate_pairs.id", ondelete="RESTRICT"),nullable=False,index=True)
    attribute = mapped_column(String(100) ,nullable=False)
    status = mapped_column(String(30) ,nullable=False)
    score = mapped_column(Float)
    weight = mapped_column(Float ,nullable=False)
    left_value = mapped_column(JSON)
    right_value = mapped_column(JSON)
    reason = mapped_column(Text ,nullable=False)

class ReviewerDecision(Base, Identity, Timestamped):
    __tablename__ = 'reviewer_decisions'
    candidate_id = mapped_column(String(36) ,ForeignKey("candidate_pairs.id", ondelete="RESTRICT"),nullable=False,index=True)
    reviewer_id = mapped_column(String(36) ,ForeignKey("users.id", ondelete="RESTRICT"),nullable=False,index=True)
    decision = mapped_column(String(40) ,nullable=False)
    reason = mapped_column(Text ,nullable=False)

class GroundTruthMapping(Base, Identity, Timestamped, SoftDelete):
    __tablename__ = 'ground_truth_mapping'
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_row = mapped_column(Integer)
    source_record_id = mapped_column(String(200) ,nullable=False,index=True)
    missing_person_id = mapped_column(String(36) ,ForeignKey("missing_persons.id", ondelete="RESTRICT"),nullable=True,index=True)
    unidentified_id = mapped_column(String(36) ,ForeignKey("unidentified_remains.id", ondelete="RESTRICT"),nullable=True,index=True)
    missing_dna_sample_id = mapped_column(String(36) ,ForeignKey("missing_person_dna.id", ondelete="RESTRICT"),nullable=True,index=True)
    unidentified_dna_sample_id = mapped_column(String(36) ,ForeignKey("unidentified_person_dna.id", ondelete="RESTRICT"),nullable=True,index=True)
    source_links = mapped_column(JSON ,nullable=False)
    relationship_label = mapped_column(String(30) ,nullable=False)
    verification_source = mapped_column(Text)
    notes = mapped_column(Text)

class EvaluationMetric(Base, Identity, Timestamped):
    __tablename__ = 'evaluation_metrics'
    run_id = mapped_column(String(36) ,ForeignKey("correlation_runs.id", ondelete="RESTRICT"),nullable=False,index=True)
    dataset_version_id = mapped_column(String(36) ,ForeignKey("dataset_versions.id", ondelete="RESTRICT"),nullable=False,index=True)
    metrics = mapped_column(JSON ,nullable=False)
    errors = mapped_column(JSON ,nullable=False)
