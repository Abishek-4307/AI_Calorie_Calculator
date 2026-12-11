"""
Phase 8.3 Step 4: Upload Verified Float16 Optimized Package to Private Supabase Storage.

Requires environment variables (never hardcoded):
  - SUPABASE_URL
  - SUPABASE_SERVICE_ROLE_KEY
Optional:
  - SUPABASE_MODEL_BUCKET (default: "ml-models")
  - SUPABASE_MODEL_PREFIX (default: "v1.0.0")

Behavior:
  - Never uploads food_classifier.keras or datasets.
  - Verifies the local package manifest and SHA-256 sums before uploading.
  - Checks that the target bucket exists and is private (fails clearly with
    manual dashboard instructions if missing or misconfigured).
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys

import httpx


OPT_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = OPT_DIR / "package"

REQUIRED_FILES = [
    "food_classifier_float16.tflite",
    "class_labels.json",
    "class_names.json",
    "model_metadata.json",
    "model_config.json",
    "optimized_model_manifest.json",
    "SHA256SUMS.txt",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _verify_local_package() -> None:
    sums_path = PACKAGE_DIR / "SHA256SUMS.txt"
    manifest_path = PACKAGE_DIR / "optimized_model_manifest.json"
    if not sums_path.exists() or not manifest_path.exists():
        raise FileNotFoundError("Run prepare_package.py before uploading.")

    expected_sums = {}
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        parts = line.strip().split()
        if len(parts) == 2:
            expected_sums[parts[1]] = parts[0].upper()

    for fname in REQUIRED_FILES:
        fpath = PACKAGE_DIR / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Missing package file: {fpath}")
        if fname != "SHA256SUMS.txt":
            actual = _sha256(fpath)
            if expected_sums.get(fname) != actual:
                raise RuntimeError(f"Checksum mismatch in package for {fname}")


def main() -> int:
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    bucket = os.getenv("SUPABASE_MODEL_BUCKET", "ml-models").strip()
    prefix = os.getenv("SUPABASE_MODEL_PREFIX", "v1.0.0").strip().strip("/")

    if not supabase_url or not service_key:
        print(
            "ERROR: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in server/shell "
            "environment before uploading. Aborting without modifying Supabase.",
            file=sys.stderr,
        )
        return 1

    _verify_local_package()

    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
    }

    with httpx.Client(timeout=60.0) as client:
        bucket_res = client.get(f"{supabase_url}/storage/v1/bucket/{bucket}", headers=headers)
        if bucket_res.status_code == 404 or bucket_res.status_code == 400:
            print(
                f"Bucket '{bucket}' was not found. Create a PRIVATE bucket named '{bucket}' "
                "in Supabase Dashboard -> Storage -> New bucket (Public bucket = OFF), then re-run.",
                file=sys.stderr,
            )
            return 1
        bucket_res.raise_for_status()
        bucket_meta = bucket_res.json()
        if bucket_meta.get("public") is True:
            print(
                f"SECURITY ERROR: Bucket '{bucket}' is configured as public. "
                "Make it private in Supabase Dashboard -> Storage before uploading.",
                file=sys.stderr,
            )
            return 1

        for fname in REQUIRED_FILES:
            fpath = PACKAGE_DIR / fname
            object_key = f"{prefix}/{fname}" if prefix else fname
            ctype = (
                "application/octet-stream"
                if fname.endswith(".tflite")
                else ("text/plain" if fname.endswith(".txt") else "application/json")
            )
            upload_headers = {
                **headers,
                "Content-Type": ctype,
                "x-upsert": "true",
            }
            url = f"{supabase_url}/storage/v1/object/{bucket}/{object_key}"
            res = client.post(url, headers=upload_headers, content=fpath.read_bytes())
            res.raise_for_status()
            print(f"[UPLOADED] {bucket}/{object_key} ({fpath.stat().st_size:,} bytes)")

    print("Upload complete and checksum-verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
