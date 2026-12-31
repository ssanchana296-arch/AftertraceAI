from .forensic import Contract
from pydantic import Field
class InvestigationInput(Contract):
    title: str=Field(min_length=1,max_length=255)
    status: str='open'
    priority: str='normal'
    assigned_user_id: str|None=None
