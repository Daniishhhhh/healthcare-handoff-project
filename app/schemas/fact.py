"""Structured facts: the payload is validated according to the kind."""

import enum
from typing import Annotated, List, Literal, Optional, Union

from pydantic import BaseModel, Field

from app.schemas.common import StrictModel, optional_text, required_text

MAX_FACTS = 50


class MedicationActionEnum(str, enum.Enum):
    START = "START"
    STOP = "STOP"
    INCREASE = "INCREASE"
    DECREASE = "DECREASE"
    HOLD = "HOLD"


class AllergySeverityEnum(str, enum.Enum):
    MILD = "MILD"
    MODERATE = "MODERATE"
    SEVERE = "SEVERE"


class MedicationPayload(StrictModel):
    drug: required_text(200)
    action: MedicationActionEnum
    # a START without a dose is reported by the readiness gate, not refused here
    dose: optional_text(100) = None
    route: optional_text(50) = None
    frequency: optional_text(100) = None
    reason: optional_text(500) = None


class AllergyPayload(StrictModel):
    substance: required_text(200)
    reaction: optional_text(500) = None
    severity: Optional[AllergySeverityEnum] = None


class ContingencyPayload(StrictModel):
    condition: required_text(500)
    action: required_text(1000)


class MedicationFact(StrictModel):
    kind: Literal["MEDICATION"]
    payload: MedicationPayload


class AllergyFact(StrictModel):
    kind: Literal["ALLERGY"]
    payload: AllergyPayload


class ContingencyFact(StrictModel):
    kind: Literal["CONTINGENCY"]
    payload: ContingencyPayload


FactIn = Annotated[Union[MedicationFact, AllergyFact, ContingencyFact], Field(discriminator="kind")]
FactList = Annotated[List[FactIn], Field(max_length=MAX_FACTS)]


def stored_payload(fact) -> dict:
    """The JSON to keep for one validated fact."""
    return fact.payload.model_dump(mode="json", exclude_none=True)


class FactResponse(BaseModel):
    id: str
    kind: str
    payload: dict
