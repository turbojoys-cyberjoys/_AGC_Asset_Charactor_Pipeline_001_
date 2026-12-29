"""JSON reader/writer for character pipeline manifests.

Schema validation, asset references, and version management are intentionally
handled by separate Core modules.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


class ManifestIOError(Exception):
    """Base exception for manifest I/O failures."""


class ManifestLoadError(ManifestIOError):
    """Raised when a manifest cannot be loaded."""


class ManifestSaveError(ManifestIOError):
    """Raised when a manifest cannot be saved."""


def load_manifest(manifest_path: str | os.PathLike[str]) -> dict[str, Any]:
    """Load a UTF-8 JSON manifest whose root value must be an object."""
    path = Path(manifest_path)

    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except FileNotFoundError as exc:
        raise ManifestLoadError(f"Manifest file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ManifestLoadError(
            f"Invalid JSON in {path} (line {exc.lineno}, column {exc.colno}: {exc.msg})"
        ) from exc
    except (OSError, UnicodeError) as exc:
        raise ManifestLoadError(f"Could not read manifest {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ManifestLoadError(
            f"Manifest root must be a JSON object, got {type(data).__name__}: {path}"
        )

    return data


def save_manifest(
    manifest_path: str | os.PathLike[str],
    manifest_data: dict[str, Any],
) -> None:
    """Atomically save a manifest dictionary as formatted UTF-8 JSON."""
    if not isinstance(manifest_data, dict):
        raise ManifestSaveError("Manifest data must be a dictionary (JSON object).")

    path = Path(manifest_path)
    temp_path: Path | None = None

    try:
        # Serialize first so unsupported values cannot damage the existing file.
        json_text = json.dumps(
            manifest_data,
            ensure_ascii=False,
            indent=4,
            allow_nan=False,
        ) + "\n"

        if not path.parent.is_dir():
            raise FileNotFoundError(f"Manifest directory does not exist: {path.parent}")

        # The temporary file is beside the destination so os.replace stays
        # on the same filesystem and can replace the destination atomically.
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temp_path = Path(stream.name)
            stream.write(json_text)
            stream.flush()
            os.fsync(stream.fileno())

        os.replace(temp_path, path)
        temp_path = None

    except (OSError, TypeError, ValueError) as exc:
        raise ManifestSaveError(f"Could not save manifest {path}: {exc}") from exc
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
