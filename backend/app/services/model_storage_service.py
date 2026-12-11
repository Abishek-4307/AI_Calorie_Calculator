"""
Model Artifact Storage & Verified Bootstrap Service (Phase 8.3).

Ensures the optimized Float16 TFLite inference package exists locally and passes
byte-size and SHA-256 verification before LiteRT loads it on FastAPI startup:
  1. Inspects configured local model directory.
  2. Skips any remote HTTP calls when local artifacts pass integrity verification.
  3. Downloads missing/invalid artifacts from private Supabase Storage using streaming
     64 KB chunks written into `.part` temporary files.
  4. Verifies exact byte sizes and SHA-256 digests against `optimized_model_manifest.json`
     and `SHA256SUMS.txt` before atomically renaming (`os.replace`) into place.
  5. Cleans up any `.part` temporary files after errors or interrupted streams.
  6. Never logs or exposes service-role keys, never runs on per-prediction requests, and
     never triggers training.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any
import uuid

import httpx

from app.config import (
    ML_MODELS_DIR,
    MODEL_DOWNLOAD_TIMEOUT_SECONDS,
    SUPABASE_MODEL_BUCKET,
    SUPABASE_MODEL_PREFIX,
    SUPABASE_SERVICE_ROLE_KEY,
    SUPABASE_URL,
)


logger = logging.getLogger("nutripulse.storage")

MANIFEST_FILENAME = "optimized_model_manifest.json"
CHECKSUMS_FILENAME = "SHA256SUMS.txt"
REQUIRED_ARTIFACT_FILES = (
    "food_classifier_float16.tflite",
    "class_labels.json",
    "class_names.json",
    "model_metadata.json",
    "model_config.json",
)
EXPECTED_MODEL_VERSION = "1.0.0"


def _compute_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _parse_checksums(sums_text: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for line in sums_text.splitlines():
        parts = line.strip().split()
        if len(parts) == 2:
            parsed[parts[1].strip()] = parts[0].strip().upper()
    return parsed


def verify_local_package(models_dir: Path) -> tuple[bool, str | None]:
    """
    Verify that `models_dir` contains a complete, uncorrupted optimized inference package.
    Returns `(True, None)` on pass or `(False, safe_reason)` on missing/corrupt files.
    """
    manifest_path = models_dir / MANIFEST_FILENAME
    sums_path = models_dir / CHECKSUMS_FILENAME

    if not manifest_path.exists():
        return False, "Optimized model manifest (optimized_model_manifest.json) is missing."
    if not sums_path.exists():
        return False, "SHA256SUMS.txt checksum file is missing."

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        sha_map = _parse_checksums(sums_path.read_text(encoding="utf-8"))
    except Exception:
        return False, "Model manifest or SHA256SUMS.txt could not be parsed."

    if str(manifest.get("model_version", "")).strip() != EXPECTED_MODEL_VERSION:
        return False, "Optimized model manifest version mismatch."

    manifest_sha = _compute_sha256(manifest_path)
    if MANIFEST_FILENAME in sha_map and sha_map[MANIFEST_FILENAME] != manifest_sha:
        return False, "SHA-256 mismatch for optimized_model_manifest.json."

    artifacts = manifest.get("production_artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != len(REQUIRED_ARTIFACT_FILES):
        return False, "Optimized model manifest artifact list is incomplete."

    for entry in artifacts:
        fname = str(entry.get("filename", "")).strip()
        expected_size = int(entry.get("size_bytes", -1))
        expected_sha = str(entry.get("sha256", "")).strip().upper()
        fpath = models_dir / fname

        if not fname or not fpath.exists():
            return False, f"Required model artifact '{fname}' is missing."
        if fpath.stat().st_size != expected_size:
            return False, f"File size mismatch for '{fname}'."
        actual_sha = _compute_sha256(fpath)
        if actual_sha != expected_sha:
            return False, f"SHA-256 checksum verification failed for '{fname}'."
        if fname not in sha_map or sha_map[fname] != actual_sha:
            return False, f"SHA256SUMS.txt verification failed for '{fname}'."

    return True, None


class ModelStorageService:
    """Downloads and verifies optimized ML artifacts into local cache once at startup."""

    def __init__(
        self,
        supabase_url: str | None = None,
        service_role_key: str | None = None,
        bucket: str | None = None,
        prefix: str | None = None,
        timeout_seconds: float | None = None,
    ):
        self._supabase_url = supabase_url
        self._service_role_key = service_role_key
        self._bucket = bucket
        self._prefix = prefix
        self._timeout_seconds = timeout_seconds

    def _resolve_settings(self) -> tuple[str, str, str, str, float]:
        url = (self._supabase_url if self._supabase_url is not None else SUPABASE_URL).strip().rstrip("/")
        key = (
            self._service_role_key
            if self._service_role_key is not None
            else SUPABASE_SERVICE_ROLE_KEY
        ).strip()
        bucket = (self._bucket if self._bucket is not None else SUPABASE_MODEL_BUCKET).strip()
        prefix = (self._prefix if self._prefix is not None else SUPABASE_MODEL_PREFIX).strip().strip("/")
        timeout = float(
            self._timeout_seconds
            if self._timeout_seconds is not None
            else MODEL_DOWNLOAD_TIMEOUT_SECONDS
        )
        return url, key, bucket, prefix, timeout

    @staticmethod
    def _cleanup_part_files(target_dir: Path) -> None:
        if not target_dir.exists():
            return
        for part in target_dir.glob("*.part"):
            try:
                part.unlink(missing_ok=True)
            except OSError:
                pass

    @staticmethod
    def _build_object_url(supabase_url: str, bucket: str, prefix: str, filename: str) -> str:
        object_path = f"{prefix}/{filename}" if prefix else filename
        return f"{supabase_url}/storage/v1/object/authenticated/{bucket}/{object_path}"

    def _stream_download_verified(
        self,
        client: httpx.Client,
        url: str,
        headers: dict[str, str],
        dest_path: Path,
        expected_size: int | None = None,
        expected_sha256: str | None = None,
    ) -> None:
        part_path = dest_path.parent / f".{dest_path.name}.{uuid.uuid4().hex[:8]}.part"
        hasher = hashlib.sha256()
        total_bytes = 0
        try:
            with client.stream("GET", url, headers=headers) as response:
                response.raise_for_status()
                with part_path.open("wb") as out_file:
                    for chunk in response.iter_bytes(chunk_size=65536):
                        if not chunk:
                            continue
                        out_file.write(chunk)
                        hasher.update(chunk)
                        total_bytes += len(chunk)

            if total_bytes == 0:
                raise ValueError(f"Downloaded file '{dest_path.name}' was empty.")
            if expected_size is not None and total_bytes != expected_size:
                raise ValueError(
                    f"Size verification failed for '{dest_path.name}' "
                    f"(expected {expected_size} bytes, got {total_bytes})."
                )
            if expected_sha256 is not None:
                actual_sha = hasher.hexdigest().upper()
                if actual_sha != expected_sha256.upper():
                    raise ValueError(
                        f"SHA-256 checksum mismatch for downloaded '{dest_path.name}'."
                    )

            os.replace(part_path, dest_path)
        except Exception:
            part_path.unlink(missing_ok=True)
            raise

    def ensure_model_artifacts(
        self,
        target_dir: Path | None = None,
        http_client: httpx.Client | None = None,
    ) -> dict[str, Any]:
        """
        Verify local cache and download missing/invalid files from private Supabase Storage
        only when needed. Never logs credentials or leaks paths.
        """
        models_dir = Path(target_dir).resolve() if target_dir else ML_MODELS_DIR

        # Clean stale leftover .part files from any earlier interrupted crash
        self._cleanup_part_files(models_dir)

        cache_ok, cache_reason = verify_local_package(models_dir)
        if cache_ok:
            return {
                "ready": True,
                "cache_hit": True,
                "downloaded": False,
                "files_downloaded": [],
                "source": "local_cache",
                "error": None,
                "status_message": "Verified local optimized model cache is ready.",
            }

        supabase_url, service_key, bucket, prefix, timeout_sec = self._resolve_settings()
        if not supabase_url or not service_key:
            msg = (
                "Local optimized model cache is unavailable and Supabase Storage credentials "
                "(SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY) are not configured."
            )
            logger.warning("Model bootstrap skipped: %s (cache check: %s)", msg, cache_reason)
            return {
                "ready": False,
                "cache_hit": False,
                "downloaded": False,
                "files_downloaded": [],
                "source": "credentials_missing",
                "error": msg,
                "status_message": msg,
            }

        models_dir.mkdir(parents=True, exist_ok=True)
        headers = {
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
        }
        downloaded_files: list[str] = []

        own_client = http_client is None
        client = http_client or httpx.Client(timeout=timeout_sec, follow_redirects=True)
        try:
            # Step 1: Fetch SHA256SUMS.txt and optimized_model_manifest.json first
            sums_url = self._build_object_url(supabase_url, bucket, prefix, CHECKSUMS_FILENAME)
            self._stream_download_verified(
                client=client,
                url=sums_url,
                headers=headers,
                dest_path=models_dir / CHECKSUMS_FILENAME,
            )
            downloaded_files.append(CHECKSUMS_FILENAME)
            sha_map = _parse_checksums((models_dir / CHECKSUMS_FILENAME).read_text(encoding="utf-8"))

            manifest_url = self._build_object_url(supabase_url, bucket, prefix, MANIFEST_FILENAME)
            self._stream_download_verified(
                client=client,
                url=manifest_url,
                headers=headers,
                dest_path=models_dir / MANIFEST_FILENAME,
                expected_sha256=sha_map.get(MANIFEST_FILENAME),
            )
            downloaded_files.append(MANIFEST_FILENAME)

            manifest = json.loads((models_dir / MANIFEST_FILENAME).read_text(encoding="utf-8"))
            if str(manifest.get("model_version", "")).strip() != EXPECTED_MODEL_VERSION:
                raise ValueError("Remote optimized_model_manifest.json has unexpected model_version.")

            artifacts = manifest.get("production_artifacts")
            if not isinstance(artifacts, list) or len(artifacts) != len(REQUIRED_ARTIFACT_FILES):
                raise ValueError("Remote optimized_model_manifest.json artifact list is invalid.")

            # Step 2: Stream each required artifact not already matching local SHA-256
            for entry in artifacts:
                fname = str(entry.get("filename", "")).strip()
                expected_size = int(entry.get("size_bytes", -1))
                expected_sha = str(entry.get("sha256", "")).strip().upper()
                if fname not in sha_map or sha_map[fname] != expected_sha:
                    raise ValueError(f"Remote checksum index mismatch for '{fname}'.")

                dest_path = models_dir / fname
                if (
                    dest_path.exists()
                    and dest_path.stat().st_size == expected_size
                    and _compute_sha256(dest_path) == expected_sha
                ):
                    continue

                obj_url = self._build_object_url(supabase_url, bucket, prefix, fname)
                self._stream_download_verified(
                    client=client,
                    url=obj_url,
                    headers=headers,
                    dest_path=dest_path,
                    expected_size=expected_size,
                    expected_sha256=expected_sha,
                )
                downloaded_files.append(fname)

            final_ok, final_reason = verify_local_package(models_dir)
            if not final_ok:
                raise ValueError(final_reason or "Downloaded model artifacts failed final verification.")

            logger.info(
                "Downloaded and SHA-256 verified %d model artifact(s) from private storage (%s).",
                len(downloaded_files),
                bucket,
            )
            return {
                "ready": True,
                "cache_hit": False,
                "downloaded": True,
                "files_downloaded": downloaded_files,
                "source": "supabase_storage",
                "error": None,
                "status_message": "Downloaded and verified optimized Float16 model package from private storage.",
            }
        except httpx.HTTPStatusError as exc:
            self._cleanup_part_files(models_dir)
            code = exc.response.status_code
            safe_err = f"Failed to download model artifact from Supabase Storage (HTTP {code})."
            logger.error("Model storage HTTP error %s for bucket '%s'.", code, bucket)
            return {
                "ready": False,
                "cache_hit": False,
                "downloaded": False,
                "files_downloaded": downloaded_files,
                "source": "supabase_storage_error",
                "error": safe_err,
                "status_message": safe_err,
            }
        except Exception as exc:
            self._cleanup_part_files(models_dir)
            safe_err = f"Model artifact download or integrity check failed: {exc}"
            logger.error("Model storage bootstrap failure: %s", safe_err)
            return {
                "ready": False,
                "cache_hit": False,
                "downloaded": False,
                "files_downloaded": downloaded_files,
                "source": "supabase_storage_error",
                "error": safe_err,
                "status_message": safe_err,
            }
        finally:
            if own_client:
                client.close()


model_storage_service = ModelStorageService()
