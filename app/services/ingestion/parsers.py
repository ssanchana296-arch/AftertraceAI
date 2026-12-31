import csv, io, json
from pathlib import Path
from datetime import datetime
from openpyxl import load_workbook
from app.core.config import get_settings

def parse(filename, data):
    if len(data)>get_settings().upload_max_bytes: raise ValueError('Upload too large')
    ext=Path(filename).suffix.lower()
    if ext=='.csv':
        reader=csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
        if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames): raise ValueError('Invalid headers')
        rows=list(reader)
    elif ext=='.json': rows=json.loads(data)
    elif ext=='.xlsx':
        book=load_workbook(io.BytesIO(data),read_only=True,data_only=True)
        try:
            it=book.active.values; headers=next(it,())
            if not headers or any(not isinstance(h,str) for h in headers) or len(set(headers))!=len(headers): raise ValueError('Invalid headers')
            rows=[dict(zip(headers,r)) for r in it if any(v is not None for v in r)]
        finally: book.close()
    else: raise ValueError('Unsupported file format')
    if not isinstance(rows,list) or any(not isinstance(r,dict) or None in r for r in rows): raise ValueError('Expected rectangular records')
    return rows
