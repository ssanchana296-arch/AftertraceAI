from collections import Counter
from app.models.forensic import EvidenceItem, ChainOfCustodyEvent, MissingPersonDNA, UnidentifiedPersonDNA, MissingPerson, UnidentifiedRemains
from app.schemas.dna import MissingDNAInput, UnidentifiedDNAInput, CustodyInput
from app.services.audit.logger import authorize, log
from app.services.relationships.manager import active

def compare(reference, forensic):
    a=reference.str_profile_json or {}; b=forensic.str_profile_json or {}; shared=sorted(a.keys() & b.keys()); kin=reference.donor_relation!='self'; details={}; matched=0; conflicts=0
    for locus in shared:
        x,y=Counter(a[locus]),Counter(b[locus]); overlap=sum((x&y).values()); complete=sum(x.values())==sum(y.values())==2
        compatible=bool(overlap) if kin else x==y or (not complete and bool(overlap))
        matched+=compatible; conflicts+=not compatible
        details[locus]={'reference':list(x.elements()),'forensic':list(y.elements()),'compatible':compatible,'complete':complete}
    verified=reference.verified_status==forensic.verified_status=='verified'
    hard=verified and not kin and conflicts>=2 and all(v['complete'] for v in details.values()) and not forensic.degradation_level
    exact=bool(shared) and not kin and not conflicts and all(Counter(a[k])==Counter(b[k]) for k in shared)
    kind='insufficient_data' if not shared else 'exclusion' if hard else 'familial_candidate' if kin else 'exact' if exact else 'partial'
    return dict(match_type=kind,score=100*matched/len(shared) if shared else None,matched_loci=matched,compared_loci=len(shared),mismatch_count=conflicts,breakdown={'loci':details,'verified':verified,'hard_exclusion':hard,'note':'Allele compatibility only; no statistical identity or kinship inference'})

def add_inline(db,actor,kind,case_id,profile,custody,notes=None):
    authorize(db,actor,'edit_evidence')
    if kind not in ('missing_persons','unidentified_remains'): raise ValueError('Explicit case pool required')
    missing=kind=='missing_persons'; parent=db.get(MissingPerson if missing else UnidentifiedRemains,case_id)
    if not parent or parent.deleted_at: raise ValueError('Active case required')
    schema=MissingDNAInput if missing else UnidentifiedDNAInput; model=MissingPersonDNA if missing else UnidentifiedPersonDNA
    values=schema.model_validate(profile).model_dump(); field='linked_missing_person_id' if missing else 'linked_unidentified_id'; values.pop(field,None)
    if values['verified_status']!='unverified': authorize(db,actor,'verify_dna')
    if any(r.dna_sample_id==values['dna_sample_id'] for r in active(db,model)): raise ValueError('Duplicate sample ID')
    event=CustodyInput.model_validate(custody)
    if event.event_type!='collected': raise ValueError('Initial custody must be collected')
    evidence=EvidenceItem(**{('missing_person_id' if missing else 'unidentified_id'):case_id},evidence_type='DNA',notes=notes); db.add(evidence); log(db,actor,'create',evidence)
    dna=model(**values,**{field:case_id},source_link_id=case_id,source_record_id=values['dna_sample_id'],evidence_id=evidence.id); db.add(dna); log(db,actor,'create',dna)
    entry=ChainOfCustodyEvent(evidence_id=evidence.id,actor_id=actor,**event.model_dump()); db.add(entry); log(db,actor,'custody',entry)
    from app.services.mutation import refresh
    refresh(db,actor); return dna
