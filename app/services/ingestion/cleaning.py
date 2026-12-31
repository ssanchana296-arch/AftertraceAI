"""Deterministic source-preserving preprocessing; no inferred personal facts."""
from datetime import date, datetime
import re

MISSING={'','nan','null','none','n/a','unknown','not available','not specified','not recorded','-'}
def clean_value(target,value):
    if value is None:return None
    if isinstance(value,str):
        value=value.strip()
        if value.casefold() in MISSING:return None
    if target=='sex' and isinstance(value,str):
        return {'m':'male','f':'female','male':'male','female':'female'}.get(value.casefold(),value)
    if target=='blood_group' and isinstance(value,str):return value.upper().replace(' ','')
    if target.endswith('_date'):
        if isinstance(value,datetime):return value.date()
        if isinstance(value,str):
            try:return date.fromisoformat(value)
            except ValueError:pass
            # Only parse unambiguous year-first or day/month values.
            for fmt in ('%Y/%m/%d','%d-%b-%Y','%d %b %Y'):
                try:return datetime.strptime(value,fmt).date()
                except ValueError:pass
    if target.endswith('_cm') and isinstance(value,str):
        m=re.fullmatch(r'(\d+(?:\.\d+)?)\s*(cm|m)',value,re.I)
        if m:return float(m[1])*(100 if m[2].lower()=='m' else 1)
    if target.endswith('_kg') and isinstance(value,str):
        m=re.fullmatch(r'(\d+(?:\.\d+)?)\s*kg',value,re.I)
        if m:return float(m[1])
    return value
