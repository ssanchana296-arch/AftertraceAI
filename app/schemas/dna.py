from datetime import date, datetime
from typing import Literal
import re
from pydantic import Field, field_validator
from .forensic import Contract
class DNAInput(Contract):
    dna_sample_id: str=Field(min_length=1,max_length=200)
    sample_type: str|None=None
    str_profile_json: dict[str,list[str]]|None=None
    mt_dna_haplogroup: str|None=None
    y_str_markers: dict[str,list[str]]|None=None
    lab_name: str|None=None
    collection_date: date|None=None
    verified_status: Literal['unverified','verified','rejected']='unverified'
    notes: str|None=None
    @field_validator('str_profile_json','y_str_markers')
    @classmethod
    def alleles(cls,v):
        if v is None:return v
        result={}
        for locus, alleles in v.items():
            key=locus.strip().upper()
            if not key or key in result or not alleles or any(not re.fullmatch(r'\d{1,3}(?:\.\d{1,2})?',a) for a in alleles): raise ValueError('Malformed locus or allele')
            result[key]=sorted(alleles)
        return result
class MissingDNAInput(DNAInput):
    linked_missing_person_id: str|None=None
    donor_relation: Literal['self','mother','father','sibling','child','other_kin']='self'
class UnidentifiedDNAInput(DNAInput):
    linked_unidentified_id: str|None=None
    body_part_source: str|None=None
    degradation_level: str|None=None
class CustodyInput(Contract):
    event_type: Literal['collected','sealed','in_transit','lab_received','analyzed','verified','archived']
    event_time: datetime
    storage_location: str=Field(min_length=1)
    notes: str|None=None
