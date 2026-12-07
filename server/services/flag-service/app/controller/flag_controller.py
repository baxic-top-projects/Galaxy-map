from __future__ import annotations

from fastapi import APIRouter, Query

from app.dto.flag import FlagManifestDto, FlagResolveDto
from app.service.s3_flag_service import flag_service

router = APIRouter()


@router.get("/internal/v1/flags/manifest", response_model=FlagManifestDto)
def get_manifest(force: bool = Query(False, description="Bypass in-memory cache")) -> FlagManifestDto:
    return flag_service.manifest(force=force)


@router.get("/internal/v1/flags/{stem}", response_model=FlagResolveDto)
def resolve_flag(stem: str) -> FlagResolveDto:
    return flag_service.resolve(stem)
