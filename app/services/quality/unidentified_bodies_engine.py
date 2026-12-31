from .common import inspect_rows
from app.models.forensic import UnidentifiedRemains
from app.services.relationships.manager import active

def check(db): return inspect_rows(active(db,UnidentifiedRemains),['discovery_date','latitude','longitude','dental_notes'],['discovery_date'])
