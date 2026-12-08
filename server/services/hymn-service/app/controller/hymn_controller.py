from __future__ import annotations

from fastapi import APIRouter, Query

from app.dto.hymn import HymnManifestDto, HymnResolveDto
from app.service.s3_hymn_service import hymn_service

router = APIRouter()


@router.get("/internal/v1/hymns/manifest", response_model=HymnManifestDto)
def get_manifest(force: bool = Query(False, description="Bypass in-memory cache")) -> HymnManifestDto:
    return hymn_service.manifest(force=force)


@router.get("/internal/v1/hymns/{stem}", response_model=HymnResolveDto)
def resolve_hymn(stem: str) -> HymnResolveDto:
    return hymn_service.resolve(stem)
