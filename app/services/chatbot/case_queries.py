"""Deterministic case-only questions over the authorized live SQL scope."""
import re
from sqlalchemy import select, func, or_
from app.models.forensic import MissingPerson, UnidentifiedRemains
from app.models.correlation import CandidatePair
from .record_queries import statement, query
from .structured import explain_candidate

NO_DATA = 'No matching record found in uploaded datasets'

def select_intent(q, links, case_id, previous):
    """Specific private intents precede generic fuzzy intent matching."""
    if q in ('why', 'why?'):
        action=previous.get('case_action')
        return previous.get('kind'), 'summary' if action=='attributes' else action
    if re.search(r'\b(?:missing data|missing information|missing evidence|evidence (?:is )?missing|information (?:is )?missing|gaps?|check next|next steps?)\b', q) and not re.search(r'\bmissing persons\b', q):
        return None, 'gaps'
    if re.search(r'\b(summar\w*|dossier|overview|case details|case information|tell me about (?:this|the|my) case)\b', q):
        return None, 'summary'
    if re.search(r'\b(match(?:es|ed)?|candidate(?:s)?|correlation(?:s)?)\b', q):
        if re.search(r'\b(why|explain|reason|breakdown|compare)\b', q):
            return 'matches', 'explain_match'
        if re.search(r'\b(best|strongest|highest|top\s*1|ranked\s*#?1)\b', q):
            return 'matches', 'best_match'
        return 'matches', None
    if re.search(r'\b(dna|str|genetic|forensic sample)\b', q):
        if re.search(r'\b(reference|missing person(?:s)?)\b', q):
            return 'reference dna', None
        if re.search(r'\b(forensic dna|unidentified|remains|body)\b', q):
            return 'forensic dna', None
        if re.search(r'\b(status|missing|verified|available|have|any)\b', q):
            return None, 'dna_status'
        a=any(x.missing_person_id for x in links)
        b=any(x.unidentified_id for x in links)
        return ('reference dna',None) if a and not b else ('forensic dna',None) if b and not a else (None,'dna_status')
    if re.search(r'\b(?:this case|this investigation|case status|their status|its status|age|location|last seen|discovery|height|blood group|distinctive marks|clothing|dental|name)\b', q) and not re.search(r'\b(missing persons|unidentified remains|evidence|sightings|tasks|investigations)\b',q):
        a=any(x.missing_person_id for x in links)
        b=any(x.unidentified_id for x in links)
        if re.search(r'\b(age|location|last seen|discovery|height|blood group|distinctive marks|clothing|dental|name)\b',q):
            return None,'attributes'
        return None,'summary'
    return None,None

def clean_question(q):
    # "in this case" describes scope, not a location.
    return re.sub(r'\b(?:in|for|of|about) (?:this|the|my|selected|current) (?:case|investigation|record)\b',' ',q).strip()

def _count(db, kind, links, case_id):
    return db.scalar(select(func.count()).select_from(statement(kind,links,case_id).subquery()))

def _candidate(db, q, links, case_id, filters, prior_candidate=None):
    stmt=statement('matches',links,case_id,filters.get('term'))
    if 'score' in filters:
        stmt=stmt.where(CandidatePair.adjusted_compatibility>filters['score'])
    # Explicit identifiers are matched only against the scoped candidates and
    # their two endpoints. Never explain another candidate on a failed lookup.
    ids=re.findall(r'\b(?:[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}|[a-z][a-z0-9_]*(?:[-_][a-z0-9_]+)*[-_]\d[a-z0-9_-]*)\b', q, re.I)
    # source identifiers may include underscores or other separators: match
    # known IDs appearing in the question, with whole-token boundaries.
    candidates=stmt.join(MissingPerson,MissingPerson.id==CandidatePair.missing_person_id).join(UnidentifiedRemains,UnidentifiedRemains.id==CandidatePair.unidentified_id)
    if ids:
        for identifier in ids:
            key=identifier.casefold()
            candidates=candidates.where(or_(func.lower(CandidatePair.id)==key,func.lower(MissingPerson.id)==key,func.lower(UnidentifiedRemains.id)==key,func.lower(MissingPerson.source_record_id)==key,func.lower(UnidentifiedRemains.source_record_id)==key))
    elif prior_candidate and q in ('why','why?'):
        candidates=candidates.where(CandidatePair.id==prior_candidate)
    candidates=candidates.order_by(CandidatePair.adjusted_compatibility.desc().nulls_last(),CandidatePair.evidence_weight_coverage.desc(),CandidatePair.unidentified_id,CandidatePair.missing_person_id,CandidatePair.id)
    rank=re.search(r'\b(?:rank(?:ed)?\s*#?\s*|candidate\s*#\s*)(\d+)\b',q)
    if rank and not ids:
        n=int(rank[1])
        if n<1 or n>10000:return None
        candidates=candidates.offset(n-1)
    from app.services.audit.logger import snapshot
    p=db.scalar(candidates.limit(1))
    return snapshot(p) if p else None

def respond(db, action, q, links, case_id, filters, context):
    """Returns text, status, source/proof objects, optional table, context extra."""
    if action in ('explain_match','best_match'):
        pair=_candidate(db,q,links,case_id,filters,context.get('candidate_id'))
        if not pair:return NO_DATA,'no_data',[],None,{}
        detail=explain_candidate(db,pair)
        score=pair['adjusted_compatibility']; coverage=pair['evidence_weight_coverage']
        text=f"Candidate {pair['id']} — missing person {pair['missing_person_id']} / unidentified record {pair['unidentified_id']}. Compatibility: {score:.2f}%." if score is not None else f"Candidate {pair['id']} — insufficient information to compute compatibility."
        text+=f" Evidence coverage: {coverage*100:.1f}%. State: {pair['state']}. Compatibility is not identification."
        if action=='explain_match':
            counts={}
            for a in detail['attributes']:counts[a['status']]=counts.get(a['status'],0)+1
            text+=' Attribute comparison: '+', '.join(f'{k.replace("_"," ").lower()}: {v}' for k,v in counts.items())+'.'
            flags=[x for x in pair['flags'] if not x.startswith('INPUT_HASH:')]
            if flags:text+=' Flags: '+', '.join(flags)+'.'
        return text,'answered',[detail],None,{'candidate_id':pair['id']}
    if action=='attributes':
        fields={'age':('age_min','age_max','estimated_age_min','estimated_age_max'),'location':('last_seen_location','discovery_location','district','state','latitude','longitude'),'last seen':('last_seen_date','last_seen_location'),'discovery':('discovery_date','discovery_location'),'height':('height_cm','estimated_height_cm'),'blood group':('blood_group',),'distinctive marks':('distinctive_marks',),'clothing':('clothing_description','clothing_found'),'dental':('dental_notes',),'name':('full_name','body_part_or_type')}
        wanted={f for phrase,names in fields.items() if phrase in q for f in names}
        lines=[];proof=[]
        for kind in ('missing persons','unidentified remains'):
            for row in query(db,kind,links,case_id):
                values={f:row[f] for f in sorted(wanted) if f in row}
                if values:
                    lines.append(row['source_record_id']+': '+', '.join(f.replace('_',' ')+': '+(str(v) if v is not None else 'missing data') for f,v in values.items()))
                    proof.append({'table':kind,'record_id':row['id'],'fields':values})
        return ('\n'.join(lines),'answered',proof[:100],None,{}) if lines else (NO_DATA,'no_data',[],None,{})
    counts={k:_count(db,k,links,case_id) for k in ('missing persons','unidentified remains','reference dna','forensic dna','matches','evidence','sightings','tasks')}
    if action=='dna_status':
        lines=[];proof=[]
        for kind in ('reference dna','forensic dna'):
            rows=query(db,kind,links,case_id)
            verified=sum(r.get('verified_status')=='verified' for r in rows)
            lines.append(f'{kind.title()}: {len(rows)} linked profiles; {verified} verified.')
            proof.extend({'table':kind,'record_id':r['id'],'sample_id':r['dna_sample_id'],'verification':r['verified_status']} for r in rows[:50])
        if not proof:lines.append('No linked DNA profiles are recorded in this scope.')
        return '\n'.join(lines),'answered',proof,None,{}
    missing_fields={
        'missing persons':('age_min','age_max','sex','height_cm','blood_group','distinctive_marks','dental_notes','last_seen_date','last_seen_location','latitude','longitude'),
        'unidentified remains':('estimated_age_min','estimated_age_max','sex','estimated_height_cm','blood_group','distinctive_marks','dental_notes','discovery_date','discovery_location','latitude','longitude'),
    }
    proof=[];lines=[]
    if action=='summary':
        for row in query(db,'investigations',links,case_id):
            lines.append(f"Investigation: {row['title']} ({row['status']}; priority {row['priority']}).")
            proof.append({'table':'investigations','record_id':row['id']})
    for kind,fields in missing_fields.items():
        for row in query(db,kind,links,case_id):
            identifier=row['source_record_id']
            if action=='summary':
                label=row.get('full_name') or row.get('body_part_or_type') or identifier
                age=(row.get('age_min',row.get('estimated_age_min')),row.get('age_max',row.get('estimated_age_max')))
                place=row.get('last_seen_location') or row.get('discovery_location')
                when=row.get('last_seen_date') or row.get('discovery_date')
                lines.append(f'{identifier} — {label}; age {age[0]}–{age[1]}' if None not in age else f'{identifier} — {label}; age not fully recorded')
                lines[-1]+=f"; location {place or 'not recorded'}; date {when or 'not recorded'}; status {row['case_status']}."
                proof.append({'table':kind,'record_id':row['id'],'source_record_id':identifier})
            else:
                absent=[f for f in fields if row.get(f) is None or row.get(f)=='' or str(row.get(f)).casefold() in ('unknown','not specified','n/a','not available')]
                if absent:
                    lines.append(f"{identifier}: missing "+', '.join(f.replace('_',' ') for f in absent)+'.')
                    proof.append({'table':kind,'record_id':row['id'],'rule':'Review recorded missing fields','missing_fields':absent})
    if action=='summary':
        if not lines:lines.append('No linked person/remains dossier found in this investigation.')
        lines.append('Linked records: '+', '.join(f'{k}: {v}' for k,v in counts.items())+'.')
    else:
        if counts['missing persons'] and not counts['reference dna']:lines.append('No linked reference DNA profiles. Review collection needs.');proof.append({'rule':'Missing DNA requires collection review','table':'reference dna','count':0})
        if counts['unidentified remains'] and not counts['forensic dna']:lines.append('No linked forensic DNA profiles. Review laboratory availability.');proof.append({'rule':'Missing DNA requires collection review','table':'forensic dna','count':0})
        if not counts['evidence']:lines.append('No linked evidence items are recorded.')
        if not counts['missing persons'] and not counts['unidentified remains']:lines.append('No person/remains record is linked to this investigation.')
        if not lines:lines.append('No gap identified in the checked fields; this is not proof of completeness.')
        lines.append('These observations are limited to recorded data in this case.')
    return '\n'.join(lines),'answered',proof[:100],None,{}
