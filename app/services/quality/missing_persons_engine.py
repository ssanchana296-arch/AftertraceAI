from itertools import combinations
from difflib import SequenceMatcher
from .common import inspect_rows
from app.models.forensic import MissingPerson
from app.services.relationships.manager import active

def check(db):
    rows=active(db,MissingPerson); issues=inspect_rows(rows,['last_seen_date','latitude','longitude','dental_notes'],['last_seen_date'])
    for a,b in combinations(rows,2):
        names=[a.full_name]+(a.aliases or []); others=[b.full_name]+(b.aliases or []); similarity=max(SequenceMatcher(None,x.casefold(),y.casefold()).ratio() for x in names for y in others)
        if (a.fir_number and a.fir_number==b.fir_number and a.police_station==b.police_station) or (similarity>=.9 and a.district and a.district==b.district): issues.append({'record_id':a.id,'other_id':b.id,'code':'POSSIBLE_DUPLICATE'})
    return issues
