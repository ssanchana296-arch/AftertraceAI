from app.models.forensic import MissingPerson, UnidentifiedRemains, MissingPersonDNA, UnidentifiedPersonDNA, EvidenceItem
from app.models.correlation import GroundTruthMapping
from .manager import active, resolve
from app.services.audit.logger import snapshot, log

def materialise(db, actor):
    db.flush()
    indexes={}
    for model,key in [(MissingPerson,'source_record_id'),(UnidentifiedRemains,'source_record_id'),(MissingPersonDNA,'dna_sample_id'),(UnidentifiedPersonDNA,'dna_sample_id')]:
        lookup={}
        for item in active(db,model):
            for value in {item.id,getattr(item,key)}:
                if value in lookup:lookup[value]=None
                else:lookup[value]=item
        indexes[model]=lookup
    for model,parent,field in [(MissingPersonDNA,MissingPerson,'linked_missing_person_id'),(UnidentifiedPersonDNA,UnidentifiedRemains,'linked_unidentified_id')]:
        for row in active(db,model):
            target=indexes[parent].get(row.source_link_id)
            new=target.id if target else None
            if getattr(row,field)!=new:
                old=snapshot(row); setattr(row,field,new); log(db,actor,'resolve_link',row,old)
    for row in active(db,GroundTruthMapping):
        old=snapshot(row)
        for field,model,key in [('missing_person_id',MissingPerson,'source_record_id'),('unidentified_id',UnidentifiedRemains,'source_record_id'),('missing_dna_sample_id',MissingPersonDNA,'dna_sample_id'),('unidentified_dna_sample_id',UnidentifiedPersonDNA,'dna_sample_id')]:
            target=indexes[model].get(row.source_links.get(field)); setattr(row,field,target.id if target else None)
        if snapshot(row)!=old: log(db,actor,'resolve_link',row,old)
    db.flush()
