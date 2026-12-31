import re
def normalize(text):
    text=text.casefold().strip()
    for a,b in [('dead bodies','unidentified remains'),('corpse','unidentified remains'),('disappeared','missing persons'),('correlations','matches')]:text=text.replace(a,b)
    return re.sub(r'\s+',' ',text)
