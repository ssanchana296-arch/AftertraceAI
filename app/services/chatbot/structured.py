"""Read-only structured query extensions; no correlation execution."""
import re
from sqlalchemy import select,func,or_
from .record_queries import MODELS,query
from app.models.correlation import CandidatePair,AttributeAgreement
from app.services.audit.logger import snapshot
from .redactor import redact

NUMBERS={'zero':0,'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'eleven':11,'twelve':12,'eighteen':18}
def parse_age(q):
    q=re.sub(r'\b('+'|'.join(NUMBERS)+r')\b',lambda m:str(NUMBERS[m[0]]),q)
    m=re.search(r'\b(below|under|younger than|less than|at most|above|over|older than|at least|exactly)\s+(\d+)\b',q)
    return (m[1],int(m[2])) if m else None

def age_matches(row,condition):
    op,n=condition;lo=row.get('age_min',row.get('estimated_age_min'));hi=row.get('age_max',row.get('estimated_age_max'))
    if lo is None or hi is None:return False
    if op in ('below','under','younger than','less than'):return hi<n
    if op=='at most':return hi<=n
    if op in ('above','over','older than'):return lo>n
    if op=='at least':return lo>=n
    return lo==hi==n

def explain_candidate(db,row):
    agreements=list(db.scalars(select(AttributeAgreement).where(AttributeAgreement.candidate_id==row['id']).order_by(AttributeAgreement.attribute)))
    return {'candidate_id':row['id'],'adjusted_compatibility':row['adjusted_compatibility'],'coverage':row['evidence_weight_coverage'],'state':row['state'],'attributes':[redact(snapshot(a)) for a in agreements],'limitation':'Compatibility is not identity confirmation or a probability.'}
