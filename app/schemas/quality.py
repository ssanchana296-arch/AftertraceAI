from .forensic import Contract
from typing import Literal
class QualityIssue(Contract):
    record_id: str
    field: str
    severity: Literal['warning','error']
    code: str
    message: str
