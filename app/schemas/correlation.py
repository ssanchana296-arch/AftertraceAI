from typing import Literal
from pydantic import Field, model_validator
from .forensic import Contract
class GroundTruthInput(Contract):
    missing_person_id: str|None=None
    unidentified_id: str|None=None
    missing_dna_sample_id: str|None=None
    unidentified_dna_sample_id: str|None=None
    relationship_label: Literal['confirmed_match','familial_match','non_match','high_overlap','partial_overlap','low_overlap','unrelated_distractor']
    verification_source: str|None=None
    notes: str|None=None
    @model_validator(mode='after')
    def endpoints(self):
        if not (self.missing_person_id or self.missing_dna_sample_id) or not (self.unidentified_id or self.unidentified_dna_sample_id): raise ValueError('Both endpoints required')
        return self
class CandidateScore(Contract):
    raw_weighted_contribution: float=Field(ge=0,le=100)
    adjusted_compatibility: float|None=Field(ge=0,le=100)
    evidence_weight_coverage: float=Field(ge=0,le=1)
    state: Literal['compatibility','exclusion','insufficient_information','investigator_confirmed_identification']
    flags: list[str]
class ReviewInput(Contract):
    decision: Literal['confirm','reject','flag','reopen']
    reason: str=Field(min_length=1)
