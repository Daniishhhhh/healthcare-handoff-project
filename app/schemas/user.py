"""Schemas for the user endpoints."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.user import RoleEnum


class UserSummary(BaseModel):
    """What any signed-in user may see about another: enough to pick an assignee."""

    id: str
    email: str
    role: str


class UserList(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[UserSummary]


class UserPatch(BaseModel):
    """Body of PATCH /users/{id}. Leave a field out to keep it."""

    model_config = ConfigDict(extra="forbid")

    role: Optional[RoleEnum] = None
    is_active: Optional[bool] = None

    @field_validator("role", "is_active")
    @classmethod
    def not_null(cls, v):
        if v is None:
            raise ValueError("Leave the field out instead of sending null")
        return v
