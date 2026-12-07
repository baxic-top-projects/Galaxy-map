from __future__ import annotations

from app.config.settings import Settings
from app.service.s3_flag_service import S3FlagService, stem_from_slug, stem_slug


def test_stem_helpers():
    assert stem_slug("Miradin_Empire") == "miradin_empire"
    assert stem_from_slug("miradin_empire") == "Miradin_Empire"
    assert stem_from_slug("efol_raih") == "Efol_Raih"


def test_parse_coat_and_flag_keys():
    settings = Settings(
        s3_bucket="test-bucket",
        s3_public_base_url="https://cdn.example/test-bucket",
        s3_prefix="state_symbols/",
        s3_access_key_id="x",
        s3_secret_access_key="y",
        presign_enabled=False,
    )
    service = S3FlagService(settings)

    coat = service._parse_item("state_symbols/miradin_empire_coat_of_arms.png")
    assert coat is not None
    assert coat.stem == "Miradin_Empire"
    assert coat.kind == "coat_of_arms"
    assert coat.url.endswith("state_symbols/miradin_empire_coat_of_arms.png")

    flag = service._parse_item("state_symbols/efol_raih_flag.png")
    assert flag is not None
    assert flag.stem == "Efol_Raih"
    assert flag.kind == "flag"


def test_manifest_prefers_coat_over_flag(monkeypatch):
    settings = Settings(
        s3_bucket="test-bucket",
        s3_public_base_url="https://cdn.example/test-bucket",
        s3_prefix="state_symbols/",
        s3_access_key_id="x",
        s3_secret_access_key="y",
        presign_enabled=False,
        manifest_cache_seconds=0,
    )
    service = S3FlagService(settings)
    monkeypatch.setattr(
        service,
        "list_objects",
        lambda: [
            "state_symbols/alkali_accord_flag.png",
            "state_symbols/alkali_accord_coat_of_arms.png",
            "state_symbols/readme.txt",
        ],
    )
    manifest = service.manifest(force=True)
    assert len(manifest.flags) == 1
    assert manifest.flags[0].stem == "Alkali_Accord"
    assert manifest.flags[0].kind == "coat_of_arms"

    resolved = service.resolve("alkali_accord")
    assert resolved.found is True
    assert resolved.stem == "Alkali_Accord"
