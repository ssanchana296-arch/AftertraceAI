"""Resolve the private assistant's scope before any record query.

Uploaded person/remains records need not belong to a workflow investigation.
A standalone record is a valid case for the local administrator, but it never
widens the query to the rest of the registry.
"""
from dataclasses import dataclass
from fastapi import HTTPException
from sqlalchemy import select, or_
from app.models.forensic import Investigation, CaseRelationship, MissingPerson, UnidentifiedRemains
from app.services.audit.logger import authorize


@dataclass(frozen=True)
class StandaloneLink:
    missing_person_id: str | None = None
    unidentified_id: str | None = None
    investigation_id: str | None = None


def resolve_scope(db, actor, case_id):
    authorize(db, actor, 'read')
    if case_id is None:
        return None, None
    allowed = select(Investigation.id).where(Investigation.deleted_at.is_(None))
    q = select(CaseRelationship).where(
        CaseRelationship.deleted_at.is_(None),
        CaseRelationship.investigation_id.in_(allowed),
    )
    if db.scalar(allowed.where(Investigation.id == case_id)):
        # Do not include a soft-deleted linked parent in an otherwise active case.
        q = q.where(
            or_(
                CaseRelationship.missing_person_id.in_(select(MissingPerson.id).where(MissingPerson.deleted_at.is_(None))),
                CaseRelationship.unidentified_id.in_(select(UnidentifiedRemains.id).where(UnidentifiedRemains.deleted_at.is_(None))),
            )
        )
        return case_id, list(db.scalars(q.where(CaseRelationship.investigation_id == case_id)))
    for model, field in ((MissingPerson, 'missing_person_id'), (UnidentifiedRemains, 'unidentified_id')):
        parent = db.get(model, case_id)
        if parent is not None and parent.deleted_at is None:
            # Keep the existing FK association for linked cases/history. Scope
            # individual record queries to the selected parent, not its siblings.
            linked = list(db.scalars(q.where(getattr(CaseRelationship, field) == case_id).order_by(CaseRelationship.id)))
            return (linked[0].investigation_id if linked else None), [StandaloneLink(**{field: case_id})]
    raise HTTPException(403, 'Case access denied')


def scope(db, actor, case_id):
    return resolve_scope(db, actor, case_id)[1]


def scope_signature(links):
    if links is None:
        return None
    return sorted({('missing', x.missing_person_id) if x.missing_person_id else ('remains', x.unidentified_id) for x in links})
