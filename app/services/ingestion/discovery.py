import re
from .canonical_fields import fields, LOCI

def normalize(s): return re.sub(r'[^a-z0-9]','',s.lower())
ALIASES={
'missing_persons':{'source_record_id':['clean_missing_id','missing_id'],'age_min':['clean_age','age'],'sex':['clean_sex'],'height_cm':['clean_height_cm'],'weight_kg':['clean_weight_kg'],'state':['clean_state_last_seen','state_last_seen'],'district':['clean_district_last_seen','district_last_seen'],'last_seen_location':['clean_locality_last_seen','locality_last_seen'],'last_seen_date':['clean_date_last_seen','date_last_seen'],'hair_color':['clean_hair_description','hair_description'],'eye_color':['clean_eye_description','eye_description'],'distinctive_marks':['clean_distinctive_characteristics','distinctive_characteristics'],'dental_notes':['clean_dental_observations','dental_observations'],'clothing_description':['clean_clothing_description']},
'unidentified_remains':{'source_record_id':['clean_unidentified_id','unidentified_id'],'estimated_age_min':['clean_estimated_age_min'],'estimated_age_max':['clean_estimated_age_max'],'sex':['clean_estimated_sex','estimated_sex'],'estimated_height_cm':['clean_estimated_stature_cm','estimated_stature_cm'],'state':['clean_recovery_state','recovery_state'],'district':['clean_recovery_district','recovery_district'],'discovery_date':['clean_date_found','date_found'],'hair_color':['clean_hair_observations','hair_observations'],'eye_color':['clean_eye_observations','eye_observations'],'distinctive_marks':['clean_distinctive_characteristics','distinctive_characteristics'],'dental_notes':['clean_dental_development_observations','dental_development_observations'],'clothing_found':['recovered_clothing_description'],'personal_effects':['recovered_personal_belongings'],'discovery_location':['recovery_exact_location_or_coordinates'],'police_station':['reporting_police_station']},
'missing_person_dna':{'dna_sample_id':['synthetic_profile_id'],'linked_missing_person_id':['missing_person_id']},'unidentified_person_dna':{'dna_sample_id':['synthetic_body_profile_id'],'linked_unidentified_id':['unidentified_id']},'ground_truth_mapping':{'missing_person_id':['missing_id'],'relationship_label':['relationship_category']}}
def discover(kind, columns):
    lookup={normalize(c):c for c in columns}; result={}
    for target in fields(kind):
        for alias in [*ALIASES.get(kind,{}).get(target,[]),target]:
            if normalize(alias) in lookup:
                result[lookup[normalize(alias)]]=target;break
    if 'dna' in kind:
        for c in columns:
            m=re.fullmatch(r'(.+)_allele_([12])',c,re.I)
            if m and m[1].upper() in LOCI:result[c]=m[1].upper()+'_allele_'+m[2]
            elif c.upper() in LOCI:result[c]=c.upper()
    return result
