from datetime import date
from difflib import SequenceMatcher

def inspect_rows(rows,required,date_fields):
    issues=[]
    for r in rows:
        for k in required:
            if getattr(r,k,None) in (None,'',[]): issues.append({'record_id':r.id,'field':k,'code':'MISSING_DATA'})
        for k in date_fields:
            v=getattr(r,k,None)
            if v and v>date.today(): issues.append({'record_id':r.id,'field':k,'code':'FUTURE_DATE'})
        for k,limit in [('latitude',90),('longitude',180)]:
            v=getattr(r,k,None)
            if v is not None and not -limit<=v<=limit: issues.append({'record_id':r.id,'field':k,'code':'INVALID_COORDINATE'})
    return issues
