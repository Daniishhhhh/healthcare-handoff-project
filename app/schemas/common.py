"""Types and limits shared by request schemas."""

from typing import Annotated, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, StringConstraints

# the largest integer a database offset can hold
MAX_OFFSET = 2**63 - 1

# ids are UUIDs
Id = Annotated[str, StringConstraints(max_length=36)]


class StrictModel(BaseModel):
    """A misspelled field is an error, not silently dropped clinical data."""

    model_config = ConfigDict(extra="forbid")


def required_text(max_length: int, min_length: int = 1):
    return Annotated[str, StringConstraints(
        strip_whitespace=True, min_length=min_length, max_length=max_length)]


def optional_text(max_length: int):
    """Blank means not given."""
    return Annotated[
        Optional[Annotated[str, StringConstraints(strip_whitespace=True, max_length=max_length)]],
        BeforeValidator(lambda v: None if isinstance(v, str) and not v.strip() else v),
    ]
