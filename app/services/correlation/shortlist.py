from collections import defaultdict,Counter
from heapq import nsmallest

def candidate_pairs(missing,remains,mp,up,limit=12):
    if len(missing)*len(remains)<=10000:
        for a in missing:
            for b in remains:yield a,b
        return
    # Independent evidence blocking; never use evaluation labels or associated IDs.
    index=defaultdict(set); by_id={b.id:b for b in remains}; refs=defaultdict(list)
    for x in mp:refs[x.linked_missing_person_id].append(x)
    for y in up:
        if y.linked_unidentified_id not in by_id:continue
        for locus,alleles in (y.str_profile_json or {}).items():index[(locus,tuple(sorted(alleles)))].add(y.linked_unidentified_id)
    geo=defaultdict(list)
    for b in remains:geo[(str(b.state or '').casefold(),str(b.district or '').casefold())].append(b.id)
    local_cache={}
    for a in missing:
        votes=Counter()
        for x in refs[a.id]:
            for locus,alleles in (x.str_profile_json or {}).items():votes.update(index.get((locus,tuple(sorted(alleles))),()))
        ids=nsmallest(limit,votes,key=lambda k:(-votes[k],k))
        location=(str(a.state or '').casefold(),str(a.district or '').casefold())
        cache_key=(*location,a.age_min or 0)
        if a.state or a.district:
            if cache_key not in local_cache:
                local_cache[cache_key]=nsmallest(4,geo.get(location,[]),key=lambda k:(abs((by_id[k].estimated_age_min or 0)-(a.age_min or 0)),k))
            local=local_cache[cache_key]
        else:local=[]
        ids=list(dict.fromkeys(ids+local))
        for k in ids:yield a,by_id[k]
