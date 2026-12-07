from __future__ import annotations

from fastapi import APIRouter

from app.service.s3_flag_service import flag_service

router = APIRouter()


@router.get("/health")
def health():
    return flag_service.health()
