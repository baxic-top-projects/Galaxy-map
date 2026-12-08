from __future__ import annotations

from fastapi import APIRouter

from app.service.s3_hymn_service import hymn_service

router = APIRouter()


@router.get("/health")
def health():
    return hymn_service.health()
