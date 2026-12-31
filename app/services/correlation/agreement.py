from math import radians,sin,cos,asin,sqrt
from datetime import date
import re
from fastapi.encoders import jsonable_encoder

def row(name,a,b,w,score,reason='Observed attribute comparison',hard=False):
    return dict(attribute=name,left_value=jsonable_encoder(a),right_value=jsonable_encoder(b),weight=w,score=score,status='MISSING_DATA' if score is None else 'HARD_EXCLUSION' if hard else 'EXACT_MATCH' if score==100 else 'CONFLICT' if score==0 else 'PARTIAL_MATCH',reason=reason)
def present(x): return x is not None and x!=[] and str(x).strip().casefold() not in ('','unknown','not specified','not available','name not supplied','n/a')
def text_score(a,b):
    if not present(a) or not present(b): return None
    x=set(re.findall(r'\w+',str(a).casefold())); y=set(re.findall(r'\w+',str(b).casefold())); return 100*len(x&y)/len(x|y) if x|y else None
def exact(a,b): return 100*int(str(a).casefold()==str(b).casefold()) if present(a) and present(b) else None
def distance(a,b):
    if any(v is None for v in (a.latitude,a.longitude,b.latitude,b.longitude)): return None
    p,q=radians(a.latitude),radians(b.latitude); d=radians(b.longitude-a.longitude); h=sin((q-p)/2)**2+cos(p)*cos(q)*sin(d/2)**2
    return 12742*asin(sqrt(min(1,max(0,h))))
def agreements(a,b):
    out=[]; flags=[]
    for k in ('sex','blood_group','eye_color','hair_color','complexion','distinctive_marks','dental_notes'):
        x,y=getattr(a,k),getattr(b,k); s=(text_score if k in ('distinctive_marks','dental_notes') else exact)(x,y); out.append(row(k,x,y,.025,s))
        if k=='blood_group' and s==0: flags.append('ABO_CONFLICT')
    x=(a.age_min,a.age_max); y=(b.estimated_age_min,b.estimated_age_max); s=None if None in x+y else 100*int(max(x[0],y[0])<=min(x[1],y[1])); out.append(row('age',x,y,.025,s))
    for k,t in [('height_cm',15),('weight_kg',25)]:
        x,y=getattr(a,k),getattr(b,'estimated_'+k); out.append(row(k,x,y,.025,None if x is None or y is None else max(0,100*(1-abs(x-y)/t))))
    delta=(b.discovery_date-a.last_seen_date).days if a.last_seen_date and b.discovery_date else None
    if delta is not None and delta<0: flags.append('TIMELINE_CONTRADICTION')
    if delta is not None and b.post_mortem_interval_days is not None and b.post_mortem_interval_days>delta: flags.append('PMI_CONTRADICTION')
    out.append(row('timeline',a.last_seen_date,b.discovery_date,.075,None if delta is None else 0 if delta<0 else 100/(1+delta/365)))
    km=distance(a,b); out.append(row('distance',[a.latitude,a.longitude],[b.latitude,b.longitude],.075,None if km is None else 100/(1+km/100),f'Distance km: {km}'))
    for k,x,y in [('clothing',a.clothing_description,b.clothing_found),('effects',a.personal_effects,b.personal_effects)]: out.append(row(k,x,y,.05,text_score(x,y)))
    return out,flags
