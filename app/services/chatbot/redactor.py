def redact(row):
    return {k:v for k,v in row.items() if k not in {'str_profile_json','y_str_markers','mt_dna_haplogroup','reporting_contact','storage_key','password_hash'}}
