from enum import StrEnum
from fastapi import HTTPException
class Role(StrEnum):
    ADMIN='admin'
    LEAD='lead_investigator'
    ANALYST='forensic_analyst'
    VIEWER='viewer'
PERMISSIONS = {
    Role.ADMIN: {'read','manage_users','manage_datasets','audit'},
    Role.LEAD: {'read','edit_case','delete_case','review_candidate','edit_evidence','review_tip','manage_tasks'},
    Role.ANALYST: {'read','edit_evidence','verify_dna'},
    Role.VIEWER: {'read'},
}
def require_permission(role: str, permission: str) -> None:
    if role != Role.ADMIN:
        raise HTTPException(403, 'Permission denied')
