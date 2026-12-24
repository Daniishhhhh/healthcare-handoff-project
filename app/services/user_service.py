"""Creating and changing accounts. Callers own the transaction."""

import uuid
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.unit_of_work import on_duplicate
from app.exceptions import EmailAlreadyExists, Forbidden, LastAdmin, ResourceNotFound
from app.models.receiver_check import CheckStatusEnum, ReceiverCheck
from app.models.user import RoleEnum, User
from app.repositories.user_repo import UserRepository
from app.services.audit_service import AuditService
from app.services.custody_service import CustodyService
from app.utils import hash_password


class UserService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)
        self.audit_service = AuditService(db)

    def create_user(
        self, email: str, password: str, role: RoleEnum, reason: str, actor_id: Optional[str] = None
    ) -> User:
        """Store a new account. Without an actor the account is its own author."""
        if self.repo.find_by_email(email):
            raise EmailAlreadyExists(email)
        with on_duplicate("email", EmailAlreadyExists(email)):
            user = self.repo.create(
                User(
                    id=str(uuid.uuid4()),
                    email=email,
                    hashed_password=hash_password(password),
                    role=role,
                    is_active=True,
                )
            )
        self.audit_service.log_action(
            user_id=actor_id or user.id,
            entity_type="USER",
            entity_id=user.id,
            action="CREATE",
            new_values=user.to_dict(),
            reason=reason,
        )
        return user

    def update_user(
        self,
        user_id: str,
        actor_id: str,
        role: Optional[RoleEnum] = None,
        is_active: Optional[bool] = None,
    ) -> User:
        """Change a role or the active flag, never leaving the system without an admin."""
        # Locks the admins on a server database, so two of them cannot remove
        # each other at the same time. SQLite ignores it; see the count below.
        admins = self._active_admins().with_for_update().all()
        # the role check ran before the lock: the actor may have been removed since
        if actor_id not in {admin.id for admin in admins}:
            raise Forbidden()

        user = self.repo.get(user_id)
        if not user:
            raise ResourceNotFound("User", user_id)

        before = {"role": user.role.value, "is_active": user.is_active}
        if role is not None:
            user.role = role
        if is_active is not None:
            user.is_active = is_active
        after = {"role": user.role.value, "is_active": user.is_active}
        if after == before:
            return user

        # Count after writing: the write holds SQLite's lock, so the count cannot go stale.
        self.db.flush()
        if self._active_admins().with_entities(func.count(User.id)).scalar() == 0:
            raise LastAdmin()
        # SQLite has no row locks, so look again now that the write holds its lock
        if actor_id != user.id and self._active_admins().filter(User.id == actor_id).first() is None:
            raise Forbidden()

        if before["is_active"] and not after["is_active"]:
            hidden = [row.handoff_id for row in self.db.query(ReceiverCheck.handoff_id).filter(
                ReceiverCheck.receiver_id == actor_id,
                ReceiverCheck.status == CheckStatusEnum.OPEN)]
            CustodyService(self.db).require_no_open_work(user.id, actor_id, hidden)

        self.audit_service.log_action(
            user_id=actor_id,
            entity_type="USER",
            entity_id=user.id,
            action="UPDATE",
            old_values=before,
            new_values=after,
            reason="Account changed by an admin",
        )
        return user

    def _active_admins(self):
        return self.db.query(User).filter(User.role == RoleEnum.ADMIN, User.is_active.is_(True))
