from .forensic import Contract
from pydantic import Field
from typing import Literal
class ChatRequest(Contract):
    question: str=Field(min_length=1,max_length=4000)
    session_id: str|None=None
class ChatResponse(Contract):
    session_id: str
    answer: str
    intent: str
    status: Literal['answered','no_data','clarification','unsupported']
    proof: list[dict]=Field(default_factory=list)
