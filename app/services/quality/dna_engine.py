from .common import inspect_rows
from app.models.forensic import MissingPersonDNA,UnidentifiedPersonDNA
from app.schemas.dna import DNAInput
from app.services.relationships.manager import active

def check(db):
    issues=[]
    for model,field in [(MissingPersonDNA,'linked_missing_person_id'),(UnidentifiedPersonDNA,'linked_unidentified_id')]:
        rows=active(db,model); issues+=inspect_rows(rows,[field,'str_profile_json'],['collection_date'])
        for r in rows:
            try: DNAInput.alleles(r.str_profile_json)
            except ValueError: issues.append({'record_id':r.id,'code':'MALFORMED_STR'})
    return issues
