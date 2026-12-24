"""Responses of the /me endpoints."""

from typing import List, Optional, Union

from pydantic import BaseModel

from app.schemas.handoff import LockedHandoff
from app.schemas.item import ItemResponse


class MyTask(ItemResponse):
    patient_name: Optional[str] = None


class MyTasksResponse(BaseModel):
    owned: List[Union[MyTask, LockedHandoff]]
    proposed: List[Union[MyTask, LockedHandoff]]
