from sqlalchemy import select, update
from app.db.base import utcnow
from app.models.forensic import MissingPerson, UnidentifiedRemains, MissingPersonDNA, UnidentifiedPersonDNA, EvidenceItem
from app.models.correlation import CorrelationRun,CandidatePair,DNAMatch,AttributeAgreement,ReviewerDecision,GroundTruthMapping,EvaluationMetric
from app.services.relationships.manager import active
from app.services.dna.evidence_service import compare
from app.services.audit.logger import log,authorize,snapshot
from .agreement import agreements,row

def run(db,actor,missing_ids=None,unidentified_ids=None,progress=None):
    from sqlalchemy import or_
    import hashlib,json
    db.flush()
    prior={(p.missing_person_id,p.unidentified_id):p for p in db.scalars(select(CandidatePair).order_by(CandidatePair.created_at))}
    scoped=missing_ids is not None or unidentified_ids is not None
    condition=or_(CandidatePair.missing_person_id.in_(missing_ids or []),CandidatePair.unidentified_id.in_(unidentified_ids or []))
    q=update(CandidatePair).where(CandidatePair.current.is_(True))
    db.execute((q.where(condition) if scoped else q).values(current=False))
    for metric in db.scalars(select(EvaluationMetric)):
        metric.metrics={**metric.metrics,'stale':True}
    r=CorrelationRun(status='running',algorithm_version='2.0',configuration={'dna':.5,'physical':.25,'geo':.15,'circumstantial':.1}); db.add(r); db.flush()
    evidence={x.id for x in active(db,EvidenceItem)}
    mp=[x for x in active(db,MissingPersonDNA) if x.verified_status!='rejected' and (not x.evidence_id or x.evidence_id in evidence)]
    up=[x for x in active(db,UnidentifiedPersonDNA) if x.verified_status!='rejected' and (not x.evidence_id or x.evidence_id in evidence)]
    from .shortlist import candidate_pairs
    from collections import defaultdict
    mindex=defaultdict(list);uindex=defaultdict(list)
    for x in mp:mindex[x.linked_missing_person_id].append(x)
    for y in up:uindex[y.linked_unidentified_id].append(y)
    missing=active(db,MissingPerson);remains=active(db,UnidentifiedRemains)
    r.configuration={**r.configuration,'search_mode':'shortlist' if len(missing)*len(remains)>10000 else 'exhaustive','dna_shortlist_limit':12,'location_shortlist_limit':4}
    processed=0
    for a,b in candidate_pairs(missing,remains,mp,up):
            if scoped and a.id not in (missing_ids or []) and b.id not in (unidentified_ids or []): continue
            processed+=1
            if progress and processed%250==0:progress(processed)
            rows,flags=agreements(a,b); matches=[(x,y,compare(x,y)) for x in mindex[a.id] for y in uindex[b.id]]
            valid=[m for m in matches if m[2]['score'] is not None]; hard=any(m[2]['breakdown']['hard_exclusion'] for m in valid)
            best=max(valid,key=lambda m:m[2]['score']) if valid else None
            if hard: flags.append('DNA_EXCLUSION_REVIEW')
            if best and best[2]['match_type']=='exact': flags.append('DNA_EXACT_SHARED_LOCI')
            rows.append(row('dna',best[0].dna_sample_id if best else None,best[1].dna_sample_id if best else None,.5,best[2]['score'] if best else None,'Shared-locus compatibility, not identity',hard))
            coverage=sum(x['weight'] for x in rows if x['score'] is not None); raw=sum(x['weight']*x['score'] for x in rows if x['score'] is not None)
            p=CandidatePair(run_id=r.id,missing_person_id=a.id,unidentified_id=b.id,raw_weighted_contribution=min(100,raw),adjusted_compatibility=min(100,raw/coverage) if coverage else None,evidence_weight_coverage=min(1,coverage),state='exclusion' if hard else 'compatibility' if coverage else 'insufficient_information',flags=flags,current=True); db.add(p); db.flush()
            fingerprint=hashlib.sha256(json.dumps([snapshot(a),snapshot(b),[(snapshot(x),snapshot(y)) for x,y,m in matches]],sort_keys=True).encode()).hexdigest()
            p.flags=[*p.flags,'INPUT_HASH:'+fingerprint]
            previous=prior.get((a.id,b.id))
            if previous:
                decision=db.scalar(select(ReviewerDecision).where(ReviewerDecision.candidate_id==previous.id).order_by(ReviewerDecision.created_at.desc(),ReviewerDecision.id.desc()).limit(1))
                if decision and decision.decision!='reopen':
                    db.add(ReviewerDecision(candidate_id=p.id,reviewer_id=decision.reviewer_id,decision=decision.decision,reason=decision.reason))
                    p.flags=[*p.flags,'REVIEW_'+decision.decision.upper()]
                    changed='INPUT_HASH:'+fingerprint not in previous.flags or 'REVIEW_INPUT_CHANGED' in previous.flags
                    if changed: p.flags=[*p.flags,'REVIEW_INPUT_CHANGED']
                    elif decision.decision=='confirm' and p.state=='compatibility': p.state='investigator_confirmed_identification'
            db.add_all([AttributeAgreement(candidate_id=p.id,**x) for x in rows]); db.add_all([DNAMatch(candidate_id=p.id,missing_dna_id=x.id,unidentified_dna_id=y.id,**m) for x,y,m in matches])
    if progress:progress(processed)
    r.status='completed'; r.completed_at=utcnow(); log(db,actor,'correlate',r); evaluate(db,r); return r

def ranked(db):
    return list(db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True),CandidatePair.state.in_(['compatibility','investigator_confirmed_identification'])).order_by(CandidatePair.adjusted_compatibility.desc(),CandidatePair.evidence_weight_coverage.desc(),CandidatePair.unidentified_id)))
def evaluate(db,r):
    db.flush(); pairs=ranked(db); by={}
    for p in pairs: by.setdefault(p.missing_person_id,[]).append(p.unidentified_id)
    from app.models.ingestion import DatasetVersion
    current={(p.missing_person_id,p.unidentified_id):p for p in db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True)))}
    def error(a,b,code):
        p=current.get((a,b)); return {'missing_person_id':a,'unidentified_id':b,'reason_codes':[code]+([p.state.upper(),*p.flags] if p else ['NO_CURRENT_PAIR'])}
    for v in active(db,DatasetVersion):
        if v.dataset_type!='ground_truth_mapping': continue
        truth=[g for g in active(db,GroundTruthMapping) if g.dataset_version_id==v.id and g.missing_person_id and g.unidentified_id]
        positives={(g.missing_person_id,g.unidentified_id) for g in truth if g.relationship_label in ('confirmed_match','familial_match')}; negatives={(g.missing_person_id,g.unidentified_id) for g in truth if g.relationship_label=='non_match'}; ranks=[by.get(a,[]).index(b)+1 if b in by.get(a,[]) else 0 for a,b in positives]; n=len(ranks)
        pred={(a,bs[0]) for a,bs in by.items() if bs}; tp=len(pred&positives); fp=pred&negatives; fn=positives-pred; precision=tp/(tp+len(fp)) if tp+len(fp) else None; recall=tp/n if n else None
        metrics={'stale':False,'top1_accuracy':sum(x==1 for x in ranks)/n if n else None,'top5_accuracy':sum(0<x<=5 for x in ranks)/n if n else None,'top10_recall':sum(0<x<=10 for x in ranks)/n if n else None,'mrr':sum(1/x for x in ranks if x)/n if n else None,'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None,'evaluated_positive_pairs':n,'prediction_policy':'top one per missing person; unlabeled predictions excluded from precision'}
        db.add(EvaluationMetric(run_id=r.id,dataset_version_id=v.id,metrics=metrics,errors={'false_positives':[error(a,b,'LABELED_NON_MATCH_RANKED_FIRST') for a,b in sorted(fp)],'false_negatives':[error(a,b,'POSITIVE_NOT_RANKED_FIRST') for a,b in sorted(fn)]}))
    db.flush()
def review(db,actor,candidate_id,decision,reason):
    authorize(db,actor,'review_candidate'); p=db.get(CandidatePair,candidate_id)
    if not p or not p.current or not reason.strip() or decision not in ('confirm','reject','flag','reopen'): raise ValueError('Invalid review')
    if decision=='confirm' and p.state!='compatibility': raise ValueError('Candidate not eligible for confirmation')
    old=snapshot(p); db.add(ReviewerDecision(candidate_id=p.id,reviewer_id=actor,decision=decision,reason=reason))
    if decision=='confirm': p.state='investigator_confirmed_identification'
    elif p.state=='investigator_confirmed_identification': p.state='compatibility'
    p.flags=[x for x in p.flags if not x.startswith('REVIEW_')]+['REVIEW_'+decision.upper()]; log(db,actor,'review',p,old); return p
