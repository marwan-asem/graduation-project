from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationError
from app.core.permissions import require_admin
from app.database.models import FaceTemplate, Student, User


class FaceTemplateService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def store_pending_template(
        self,
        actor: User,
        student_id: int,
        embedding: list[float],
        model_name: str,
        embedding_dimension: int,
    ) -> FaceTemplate:
        require_admin(actor)
        student = self.session.get(Student, student_id)
        if not student:
            raise ValidationError("Student was not found.")
        if len(embedding) != embedding_dimension:
            raise ValidationError("Embedding dimension does not match the model metadata.")

        template = FaceTemplate(
            student_id=student_id,
            embedding=embedding,
            model_name=model_name,
            embedding_dimension=embedding_dimension,
            status="pending",
            captured_by_user_id=actor.id,
        )
        self.session.add(template)
        self.session.flush()
        return template
