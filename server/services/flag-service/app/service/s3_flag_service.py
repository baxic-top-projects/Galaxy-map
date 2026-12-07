from __future__ import annotations

import re
import time
from typing import Any

import boto3
from botocore.client import Config
from fastapi import HTTPException

from app.config.settings import Settings, settings
from app.dto.flag import FlagItemDto, FlagManifestDto, FlagResolveDto

# EfolsMiradinsPact/assets/state_symbols/{stem_lower}_coat_of_arms.png
# Optional alternate: {stem_lower}_flag.png
COAT_PATTERN = re.compile(r"^(.+)_coat_of_arms\.(png|webp|jpg|jpeg|svg)$", re.IGNORECASE)
FLAG_PATTERN = re.compile(r"^(.+)_flag\.(png|webp|jpg|jpeg|svg)$", re.IGNORECASE)
IMAGE_SUFFIXES = (".png", ".webp", ".jpg", ".jpeg", ".svg")


def stem_from_slug(slug: str) -> str:
    """miradin_empire → Miradin_Empire (map polity.stem style)."""
    parts = [part for part in str(slug or "").split("_") if part]
    if not parts:
        return ""
    return "_".join(part[:1].upper() + part[1:].lower() if part else "" for part in parts)


def stem_slug(stem: str) -> str:
    return re.sub(r"[^a-z0-9_]+", "_", str(stem or "").strip().lower()).strip("_")


class S3FlagService:
    """Lists polity flag / coat-of-arms images in S3 and builds browser URLs."""

    def __init__(self, app_settings: Settings | None = None):
        self.settings = app_settings or settings
        self._client = None
        self._cache: FlagManifestDto | None = None
        self._cache_at = 0.0

    def _ensure_client(self):
        if self._client is not None:
            return self._client
        if not self.settings.s3_access_key_id or not self.settings.s3_secret_access_key:
            raise HTTPException(
                status_code=503,
                detail="S3 credentials are not configured (FLAG_S3_ACCESS_KEY_ID / FLAG_S3_SECRET_ACCESS_KEY)",
            )
        kwargs: dict[str, Any] = {
            "service_name": "s3",
            "region_name": self.settings.s3_region,
            "aws_access_key_id": self.settings.s3_access_key_id,
            "aws_secret_access_key": self.settings.s3_secret_access_key,
            "config": Config(
                signature_version="s3v4",
                s3={"addressing_style": "path" if self.settings.s3_force_path_style else "auto"},
            ),
        }
        if self.settings.s3_endpoint_url:
            kwargs["endpoint_url"] = self.settings.s3_endpoint_url
        self._client = boto3.client(**kwargs)
        return self._client

    def health(self) -> dict[str, Any]:
        payload = {
            "status": "ok",
            "service": "flag-service",
            "bucket": self.settings.s3_bucket,
            "prefix": self.settings.s3_prefix,
            "presignEnabled": self.settings.presign_enabled,
            "configured": bool(self.settings.s3_access_key_id and self.settings.s3_secret_access_key),
        }
        if not payload["configured"]:
            payload["status"] = "degraded"
            return payload
        try:
            client = self._ensure_client()
            client.head_bucket(Bucket=self.settings.s3_bucket)
            payload["bucketReachable"] = True
        except Exception as exc:  # noqa: BLE001
            payload["status"] = "degraded"
            payload["bucketReachable"] = False
            payload["error"] = str(exc)
        return payload

    def _public_url(self, object_key: str) -> str:
        base = (self.settings.s3_public_base_url or "").rstrip("/")
        if not base:
            endpoint = (self.settings.s3_endpoint_url or "").rstrip("/")
            if endpoint:
                return f"{endpoint}/{self.settings.s3_bucket}/{object_key.lstrip('/')}"
            raise HTTPException(
                status_code=503,
                detail="FLAG_S3_PUBLIC_BASE_URL is required when presigning is disabled",
            )
        return f"{base}/{object_key.lstrip('/')}"

    def _object_url(self, object_key: str) -> str:
        if self.settings.presign_enabled:
            client = self._ensure_client()
            return client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self.settings.s3_bucket, "Key": object_key},
                ExpiresIn=self.settings.presign_ttl_seconds,
            )
        return self._public_url(object_key)

    def _parse_item(self, object_key: str) -> FlagItemDto | None:
        prefix = self.settings.s3_prefix.lstrip("/")
        relative = object_key
        if prefix and object_key.startswith(prefix):
            relative = object_key[len(prefix) :]
        filename = relative.lstrip("/").rsplit("/", 1)[-1]
        match = COAT_PATTERN.match(filename)
        kind = "coat_of_arms"
        if not match:
            match = FLAG_PATTERN.match(filename)
            kind = "flag"
        if not match:
            return None
        stem = stem_from_slug(match.group(1))
        if not stem:
            return None
        return FlagItemDto(
            stem=stem,
            objectKey=object_key,
            url=self._object_url(object_key),
            kind=kind,
        )

    def _list_prefix(self) -> list[str]:
        client = self._ensure_client()
        keys: list[str] = []
        token = None
        while True:
            kwargs: dict[str, Any] = {
                "Bucket": self.settings.s3_bucket,
                "Prefix": self.settings.s3_prefix,
            }
            if token:
                kwargs["ContinuationToken"] = token
            response = client.list_objects_v2(**kwargs)
            for item in response.get("Contents") or []:
                key = item.get("Key")
                if not key or key.endswith("/"):
                    continue
                lower = key.lower()
                if any(lower.endswith(suffix) for suffix in IMAGE_SUFFIXES):
                    keys.append(key)
            if not response.get("IsTruncated"):
                break
            token = response.get("NextContinuationToken")
        return keys

    def list_objects(self) -> list[str]:
        return self._list_prefix()

    def manifest(self, *, force: bool = False) -> FlagManifestDto:
        now = time.monotonic()
        if (
            not force
            and self._cache is not None
            and now - self._cache_at < self.settings.manifest_cache_seconds
        ):
            return self._cache

        by_stem: dict[str, FlagItemDto] = {}
        for object_key in self.list_objects():
            item = self._parse_item(object_key)
            if item is None:
                continue
            slug = stem_slug(item.stem)
            previous = by_stem.get(slug)
            # Prefer coat_of_arms when both flag and coat exist for the same stem.
            if previous is None or (previous.kind == "flag" and item.kind == "coat_of_arms"):
                by_stem[slug] = item

        flags = sorted(by_stem.values(), key=lambda row: row.stem.lower())
        payload = FlagManifestDto(
            bucket=self.settings.s3_bucket,
            prefix=self.settings.s3_prefix,
            publicBaseUrl=(self.settings.s3_public_base_url or "").rstrip("/"),
            presigned=self.settings.presign_enabled,
            flags=flags,
        )
        self._cache = payload
        self._cache_at = now
        return payload

    def resolve(self, stem: str) -> FlagResolveDto:
        slug = stem_slug(stem)
        if not slug:
            raise HTTPException(status_code=400, detail="stem is required")
        manifest = self.manifest()
        for item in manifest.flags:
            if stem_slug(item.stem) == slug:
                return FlagResolveDto(
                    stem=item.stem,
                    objectKey=item.objectKey,
                    url=item.url,
                    kind=item.kind,
                    found=True,
                )
        object_key = (
            f"{self.settings.s3_prefix.rstrip('/')}/{slug}_coat_of_arms.png".replace("//", "/")
        )
        return FlagResolveDto(
            stem=stem_from_slug(slug) or stem,
            objectKey=object_key,
            url=self._object_url(object_key),
            kind="coat_of_arms",
            found=False,
        )


flag_service = S3FlagService()
