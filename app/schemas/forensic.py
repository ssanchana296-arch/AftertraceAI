from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal
class Contract(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,from_attributes=True)
class Physical(Contract):
    source_record_id: str=Field(min_length=1,max_length=200)
    sex: str|None=None
    blood_group: Literal['A+','A-','B+','B-','AB+','AB-','O+','O-']|None=None
    eye_color: str|None=None
    hair_color: str|None=None
    complexion: str|None=None
    distinctive_marks: str|None=None
    dental_notes: str|None=None
    personal_effects: str|None=None
    district: str|None=None
    state: str|None=None
    latitude: float|None=Field(None,ge=-90,le=90)
    longitude: float|None=Field(None,ge=-180,le=180)
    police_station: str|None=None
    case_status: str='open'
    notes: str|None=None
class MissingPersonInput(Physical):
    full_name: str=Field(min_length=1,max_length=255)
    aliases: list[str]|None=None
    age_min: int|None=Field(None,ge=0,le=130)
    age_max: int|None=Field(None,ge=0,le=130)
    height_cm: float|None=Field(None,gt=0,le=300)
    weight_kg: float|None=Field(None,gt=0)
    clothing_description: str|None=None
    last_seen_date: date|None=None
    last_seen_location: str|None=None
    fir_number: str|None=None
    reporting_contact: str|None=None
    @model_validator(mode='after')
    def age_order(self):
        if self.age_min is not None and self.age_max is not None and self.age_min>self.age_max: raise ValueError('Invalid age range')
        return self
class UnidentifiedRemainsInput(Physical):
    body_part_or_type: str=Field(min_length=1,max_length=100)
    estimated_age_min: int|None=Field(None,ge=0,le=130)
    estimated_age_max: int|None=Field(None,ge=0,le=130)
    estimated_height_cm: float|None=Field(None,gt=0,le=300)
    estimated_weight_kg: float|None=Field(None,gt=0)
    clothing_found: str|None=None
    discovery_date: date|None=None
    post_mortem_interval_days: float|None=Field(None,ge=0)
    discovery_location: str|None=None
    recovery_circumstances: str|None=None
    @model_validator(mode='after')
    def age_order(self):
        if self.estimated_age_min is not None and self.estimated_age_max is not None and self.estimated_age_min>self.estimated_age_max: raise ValueError('Invalid age range')
        return self
