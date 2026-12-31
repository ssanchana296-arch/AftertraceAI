from sqlalchemy import select, update, insert, func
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
    scoped=missing_ids is not None or unidentified_ids is not None
    condition=or_(CandidatePair.missing_person_id.in_(missing_ids or []),CandidatePair.unidentified_id.in_(unidentified_ids or []))
    # Preserve only the latest candidate's latest decision, exactly as the
    # former full-history dictionaries did, without loading every ORM object.
    prior={}
    if db.scalar(select(ReviewerDecision.id).limit(1)) is not None:
        candidates=select(CandidatePair.id,CandidatePair.missing_person_id,CandidatePair.unidentified_id,CandidatePair.flags,
            func.row_number().over(partition_by=(CandidatePair.missing_person_id,CandidatePair.unidentified_id),
                order_by=(CandidatePair.created_at.desc(),CandidatePair.id.desc())).label('rn'))
        if scoped:candidates=candidates.where(condition)
        latest=candidates.subquery()
        decisions=select(ReviewerDecision.candidate_id,ReviewerDecision.reviewer_id,ReviewerDecision.decision,ReviewerDecision.reason,
            func.row_number().over(partition_by=ReviewerDecision.candidate_id,
                order_by=(ReviewerDecision.created_at.desc(),ReviewerDecision.id.desc())).label('rn')).subquery()
        for p in db.execute(select(latest.c.missing_person_id,latest.c.unidentified_id,latest.c.flags,
            decisions.c.reviewer_id,decisions.c.decision,decisions.c.reason)
            .join(decisions,decisions.c.candidate_id==latest.c.id)
            .where(latest.c.rn==1,decisions.c.rn==1)):
            prior[(p.missing_person_id,p.unidentified_id)]=p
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
    from uuid import uuid4
    from functools import lru_cache
    @lru_cache(maxsize=4096)
    def encoded_snapshot(obj):
        return json.dumps(snapshot(obj),sort_keys=True)
    missing_scope=set(missing_ids or []); unidentified_scope=set(unidentified_ids or [])
    parents=[]; attribute_rows=[]; dna_rows=[]; review_rows=[]
    def flush_batch():
        # Parent-first executemany keeps FK enforcement and one atomic
        # transaction. Avoid ORM instance creation for millions of child rows.
        for model,rows in ((CandidatePair,parents),(AttributeAgreement,attribute_rows),(DNAMatch,dna_rows),(ReviewerDecision,review_rows)):
            if rows:
                db.execute(insert(model),rows,execution_options={'render_nulls':True})
                rows.clear()
    processed=0
    for a,b in candidate_pairs(missing,remains,mp,up):
            if scoped and a.id not in missing_scope and b.id not in unidentified_scope: continue
            processed+=1
            if progress and processed%250==0:progress(processed)
            rows,flags=agreements(a,b); matches=[(x,y,compare(x,y)) for x in mindex[a.id] for y in uindex[b.id]]
            valid=[m for m in matches if m[2]['score'] is not None]; hard=any(m[2]['breakdown']['hard_exclusion'] for m in valid)
            best=max(valid,key=lambda m:m[2]['score']) if valid else None
            if hard: flags.append('DNA_EXCLUSION_REVIEW')
            if best and best[2]['match_type']=='exact': flags.append('DNA_EXACT_SHARED_LOCI')
            rows.append(row('dna',best[0].dna_sample_id if best else None,best[1].dna_sample_id if best else None,.5,best[2]['score'] if best else None,'Shared-locus compatibility, not identity',hard))
            coverage=sum(x['weight'] for x in rows if x['score'] is not None); raw=sum(x['weight']*x['score'] for x in rows if x['score'] is not None)
            pid=str(uuid4())
            p=dict(id=pid,run_id=r.id,missing_person_id=a.id,unidentified_id=b.id,raw_weighted_contribution=min(100,raw),adjusted_compatibility=min(100,raw/coverage) if coverage else None,evidence_weight_coverage=min(1,coverage),state='exclusion' if hard else 'compatibility' if coverage else 'insufficient_information',flags=flags,current=True)
            # JSON array separators are identical to json.dumps default.
            # Cache encoded snapshots, not just dictionaries, preserving the
            # existing INPUT_HASH exactly for reviewer reconciliation.
            dna_json=', '.join('['+encoded_snapshot(x)+', '+encoded_snapshot(y)+']' for x,y,m in matches)
            fingerprint=hashlib.sha256(('['+encoded_snapshot(a)+', '+encoded_snapshot(b)+', ['+dna_json+']]').encode()).hexdigest()
            flags.append('INPUT_HASH:'+fingerprint)
            previous=prior.get((a.id,b.id))
            if previous and previous.decision!='reopen':
                review_rows.append(dict(candidate_id=pid,reviewer_id=previous.reviewer_id,decision=previous.decision,reason=previous.reason))
                flags.append('REVIEW_'+previous.decision.upper())
                changed='INPUT_HASH:'+fingerprint not in previous.flags or 'REVIEW_INPUT_CHANGED' in previous.flags
                if changed:flags.append('REVIEW_INPUT_CHANGED')
                elif previous.decision=='confirm' and p['state']=='compatibility':p['state']='investigator_confirmed_identification'
            parents.append(p)
            attribute_rows.extend(dict(candidate_id=pid,**x) for x in rows)
            dna_rows.extend(dict(candidate_id=pid,missing_dna_id=x.id,unidentified_dna_id=y.id,**m) for x,y,m in matches)
            if processed%250==0: flush_batch()
    if parents: flush_batch()
    if progress:progress(processed)
    r.status='completed'; r.completed_at=utcnow(); log(db,actor,'correlate',r); evaluate(db,r); return r

def ranked(db):
    return list(db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True),CandidatePair.state.in_(['compatibility','investigator_confirmed_identification'])).order_by(CandidatePair.adjusted_compatibility.desc(),CandidatePair.evidence_weight_coverage.desc(),CandidatePair.unidentified_id)))
def evaluate(db,r):
    db.flush()
    from app.models.ingestion import DatasetVersion
    versions=list(db.scalars(select(DatasetVersion).where(DatasetVersion.dataset_type=='ground_truth_mapping',DatasetVersion.deleted_at.is_(None))))
    if not versions:return
    pairs=ranked(db); by={}
    for p in pairs: by.setdefault(p.missing_person_id,[]).append(p.unidentified_id)
    current={(p.missing_person_id,p.unidentified_id):p for p in db.scalars(select(CandidatePair).where(CandidatePair.current.is_(True)))}
    def error(a,b,code):
        p=current.get((a,b)); return {'missing_person_id':a,'unidentified_id':b,'reason_codes':[code]+([p.state.upper(),*p.flags] if p else ['NO_CURRENT_PAIR'])}
    for v in versions:
        truth=list(db.scalars(select(GroundTruthMapping).where(GroundTruthMapping.dataset_version_id==v.id,GroundTruthMapping.deleted_at.is_(None),GroundTruthMapping.missing_person_id.is_not(None),GroundTruthMapping.unidentified_id.is_not(None))))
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
