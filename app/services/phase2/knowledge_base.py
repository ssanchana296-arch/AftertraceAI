RULES=[('missing DNA requires collection review',[('missing_dna','?case')],('review_dna','?case')),('timeline conflict requires review',[('timeline_conflict','?pair')],('review_timeline','?pair'))]
def facts_for(rows):
    return [('missing_dna',r['id']) for r in rows if r.get('dna_count')==0]+[('timeline_conflict',r['id']) for r in rows if 'TIMELINE_CONTRADICTION' in (r.get('flags') or [])]
