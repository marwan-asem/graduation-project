from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.core.permissions import require_admin
from app.database.models import FaceTemplate, User
from app.database.repositories import Repository


class FaceApprovalService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = Repository(session)

    def list_pending(self, actor: User) -> list[FaceTemplate]:
        require_admin(actor)
        return self.repo.list_pending_face_templates()

    def approve(self, actor: User, template_id: int) -> FaceTemplate:
        require_admin(actor)
        template = self.session.get(FaceTemplate, template_id)
        if not template:
            raise ValidationError("Face template was not found.")
        template.status = "approved"
        template.approved_by_user_id = actor.id
        template.approved_at = datetime.now()
        self.session.flush()
        return template

    def reject(self, actor: User, template_id: int) -> FaceTemplate:
        require_admin(actor)
        template = self.session.get(FaceTemplate, template_id)
        if not template:
            raise ValidationError("Face template was not found.")
        template.status = "rejected"
        template.approved_by_user_id = actor.id
        template.approved_at = datetime.now()
        self.session.flush()
        return template
