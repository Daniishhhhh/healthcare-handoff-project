"""Endpoints about the caller."""

from fastapi import APIRouter

router = APIRouter(prefix="/me", tags=["me"])
