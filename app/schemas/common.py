"""Limits shared by several request schemas."""

from typing import Annotated

from pydantic import StringConstraints

# the largest integer a database offset can hold
MAX_OFFSET = 2**63 - 1

# ids are UUIDs
Id = Annotated[str, StringConstraints(max_length=36)]
