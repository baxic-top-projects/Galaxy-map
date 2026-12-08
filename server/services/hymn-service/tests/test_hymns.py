from __future__ import annotations

from app.config.settings import Settings
from app.service.s3_hymn_service import S3HymnService, stem_from_slug, stem_slug


def test_stem_helpers():
    assert stem_slug("Miradin_Empire") == "miradin_empire"
    assert stem_from_slug("miradin_empire") == "Miradin_Empire"
    assert stem_from_slug("efol_raih") == "Efol_Raih"


def test_parse_hymn_keys():
    settings = Settings(
        s3_bucket="test-bucket",
        s3_public_base_url="https://cdn.example/test-bucket",
        s3_prefix="music/",
        s3_access_key_id="x",
        s3_secret_access_key="y",
        presign_enabled=False,
    )
    service = S3HymnService(settings)

    hymn = service._parse_item("music/miradin_empire_hymn.wav")
    assert hymn is not None
    assert hymn.stem == "Miradin_Empire"
    assert hymn.kind == "hymn"
    assert hymn.url.endswith("music/miradin_empire_hymn.wav")

    assert service._parse_item("music/readme.txt") is None


def test_manifest_and_resolve(monkeypatch):
    settings = Settings(
        s3_bucket="test-bucket",
        s3_public_base_url="https://cdn.example/test-bucket",
        s3_prefix="music/",
        s3_access_key_id="x",
        s3_secret_access_key="y",
        presign_enabled=False,
        manifest_cache_seconds=0,
    )
    service = S3HymnService(settings)
    monkeypatch.setattr(
        service,
        "list_objects",
        lambda: [
            "music/alkali_accord_hymn.wav",
            "music/miradin_empire_hymn.mp3",
            "music/readme.txt",
        ],
    )
    manifest = service.manifest(force=True)
    assert len(manifest.hymns) == 2
    assert {row.stem for row in manifest.hymns} == {"Alkali_Accord", "Miradin_Empire"}

    resolved = service.resolve("miradin_empire")
    assert resolved.found is True
    assert resolved.stem == "Miradin_Empire"

    missing = service.resolve("Missing_Polity")
    assert missing.found is False
    assert missing.url.endswith("music/missing_polity_hymn.wav")
