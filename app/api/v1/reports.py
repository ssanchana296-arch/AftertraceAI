from fastapi import APIRouter,Depends
from sqlalchemy import select
from app.api.deps import actor,get_db
from app.models.correlation import EvaluationMetric
from app.services.audit.logger import authorize,snapshot
router=APIRouter()
@router.get('/')
def records(db=Depends(get_db),uid=Depends(actor),page:int=1,page_size:int|None=None):
    authorize(db,uid,'read');q=select(EvaluationMetric)
    if hasattr(EvaluationMetric,'deleted_at'):q=q.where(EvaluationMetric.deleted_at.is_(None))
    if page<1 or (page_size is not None and not 1<=page_size<=1000):raise ValueError('Invalid pagination')
    q=q.order_by(next(iter(q.column_descriptions))['entity'].id)
    if page_size is not None:q=q.offset((page-1)*page_size).limit(page_size)
    return [snapshot(x) for x in db.scalars(q)]

from fastapi.responses import Response
from app.services.chatbot.authorization import resolve_scope
from app.services.chatbot.record_queries import query,MODELS
from app.services.audit.logger import log
from app.models.forensic import Investigation,MissingPerson,UnidentifiedRemains
import json,io
@router.get('/dossier/{case_id}/{format}')
def dossier(case_id:str,format:str,db=Depends(get_db),uid=Depends(actor)):
    inv,links=resolve_scope(db,uid,case_id)
    data={k:query(db,k,links,case_id) for k in MODELS}
    if format=='json':content=json.dumps(data,ensure_ascii=False,indent=2).encode();media='application/json'
    elif format=='pdf':
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from xml.sax.saxutils import escape
        stream=io.BytesIO();styles=getSampleStyleSheet();story=[Paragraph('AFTERTRACE — Authorized case dossier',styles['Title'])]
        for k,rows in data.items():
            story.append(Paragraph(escape(k),styles['Heading2']))
            for row in rows:
                for field,value in row.items():story.append(Paragraph(escape(f'{field}: {value}'),styles['BodyText']))
                story.append(Spacer(1,8))
        SimpleDocTemplate(stream).build(story);content=stream.getvalue();media='application/pdf'
    else:raise ValueError('Expected pdf or json')
    parent=db.get(Investigation,case_id) or db.get(MissingPerson,case_id) or db.get(UnidentifiedRemains,case_id)
    log(db,uid,'export_dossier',parent);db.commit()
    return Response(content,media_type=media,headers={'Content-Disposition':f'attachment; filename="dossier.{format}"','Cache-Control':'no-store'})
