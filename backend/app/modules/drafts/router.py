import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.responses import ApiResponse
from ...core.dependencies import get_current_active_user
from .models import FormDraft
from .schemas import DraftUpsertRequest, DraftOut

router = APIRouter(prefix="/drafts", tags=["drafts"])


@router.post("")
def upsert_draft(
    body: DraftUpsertRequest,
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(FormDraft)
        .filter(
            FormDraft.user_id == current_user.id,
            FormDraft.form_type == body.form_type,
            FormDraft.entity_id == body.entity_id,
        )
        .first()
    )
    if existing:
        existing.draft_data = json.dumps(body.draft_data)
        existing.last_saved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(existing)
        draft = existing
    else:
        draft = FormDraft(
            user_id=current_user.id,
            form_type=body.form_type,
            entity_id=body.entity_id,
            draft_data=json.dumps(body.draft_data),
        )
        db.add(draft)
        db.commit()
        db.refresh(draft)

    return ApiResponse.ok(
        DraftOut(
            id=draft.id,
            form_type=draft.form_type,
            entity_id=draft.entity_id,
            draft_data=json.loads(draft.draft_data),
            last_saved_at=draft.last_saved_at,
        ),
        "Draft saved",
    )


@router.get("/{form_type}")
def get_draft(
    form_type: str,
    entity_id: str = "",
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    draft = (
        db.query(FormDraft)
        .filter(
            FormDraft.user_id == current_user.id,
            FormDraft.form_type == form_type,
            FormDraft.entity_id == entity_id,
        )
        .first()
    )
    if not draft:
        return ApiResponse.ok(None, "No draft found")

    return ApiResponse.ok(
        DraftOut(
            id=draft.id,
            form_type=draft.form_type,
            entity_id=draft.entity_id,
            draft_data=json.loads(draft.draft_data),
            last_saved_at=draft.last_saved_at,
        ),
        "Draft fetched",
    )


@router.delete("/{form_type}")
def discard_draft(
    form_type: str,
    entity_id: str = "",
    current_user=Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    db.query(FormDraft).filter(
        FormDraft.user_id == current_user.id,
        FormDraft.form_type == form_type,
        FormDraft.entity_id == entity_id,
    ).delete()
    db.commit()
    return ApiResponse.ok(None, "Draft discarded")
