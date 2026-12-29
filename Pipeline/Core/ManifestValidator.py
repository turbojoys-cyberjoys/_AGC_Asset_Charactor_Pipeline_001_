
"""Structural validation for AI Character Pipeline manifests.

Checks the agreed manifest layout, basic field types, required fields,
and uniqueness of registered file IDs.

This is the initial structural validation layer. Cross-section references
and detailed domain-specific rules will be added in later implementations.
"""

from typing import Any


REQUIRED_TOP_LEVEL_SECTIONS = {
    "metadata": dict,
    "identity": dict,
    "profile": dict,
    "assetVersioning": dict,
    "files": list,
    "geometry": dict,
    "rig": dict,
    "animations": list,
    "materials": list,
    "textures": list,
    "targets": dict,
    "exports": list,
    "production": dict,
}

REQUIRED_IDENTITY_FIELDS = (
    "assetId",
    "displayName",
    "assetType",
    "characterType",
    "artStyle",
)

REQUIRED_METADATA_FIELDS = (
    "manifestSchemaVersion",
)

PRODUCTION_HISTORY_FIELDS = (
    "generationHistory",
    "processingHistory",
    "validationHistory",
    "approvalHistory",
)


def validate_manifest(manifest: Any) -> list[str]:
    """Return structural errors. An empty list means valid."""

    errors = []
	
	# Ensure the manifest root is an object before validating its sections.
    if not isinstance(manifest, dict):
        return ["Manifest root must be a JSON object."]

    if not isinstance(manifest, dict):
        return ["Manifest root must be a JSON object."]

    # Check required top-level sections and their types.
    for section, expected_type in REQUIRED_TOP_LEVEL_SECTIONS.items():
        if section not in manifest:
            errors.append(
                f"Missing required top-level section: '{section}'."
            )
        elif not isinstance(manifest[section], expected_type):
            errors.append(
                f"Section '{section}' must be a {expected_type.__name__}."
            )

    # Check metadata.
    metadata = manifest.get("metadata")

    if isinstance(metadata, dict):
        _check_required_non_empty_strings(
            metadata,
            REQUIRED_METADATA_FIELDS,
            "metadata",
            errors,
        )

    # Check identity.
    identity = manifest.get("identity")

    if isinstance(identity, dict):
        _check_required_non_empty_strings(
            identity,
            REQUIRED_IDENTITY_FIELDS,
            "identity",
            errors,
        )

    # Check file records and file ID uniqueness.
    files = manifest.get("files")

    if isinstance(files, list):
        seen_file_ids = set()

        for index, file_record in enumerate(files):
            location = f"files[{index}]"

            if not isinstance(file_record, dict):
                errors.append(f"{location} must be an object.")
                continue

            for field in ("fileId", "role", "path", "format"):
                value = file_record.get(field)

                if not isinstance(value, str) or not value.strip():
                    errors.append(
                        f"{location}.{field} must be a non-empty string."
                    )

            file_id = file_record.get("fileId")

            if isinstance(file_id, str) and file_id.strip():
                if file_id in seen_file_ids:
                    errors.append(
                        f"Duplicate fileId '{file_id}' in files."
                    )

                seen_file_ids.add(file_id)

    # Check production lifecycle and history.
    production = manifest.get("production")

    if isinstance(production, dict):
        for field in ("status", "currentStage"):
            value = production.get(field)

            if not isinstance(value, str) or not value.strip():
                errors.append(
                    f"production.{field} must be a non-empty string."
                )

        for field in PRODUCTION_HISTORY_FIELDS:
            if field in production:
                if not isinstance(production[field], list):
                    errors.append(
                        f"production.{field} must be an array."
                    )

    return errors


def _check_required_non_empty_strings(
    section_data: dict,
    fields: tuple,
    section_name: str,
    errors: list,
) -> None:
    """Check that required fields contain non-empty strings."""

    for field in fields:
        value = section_data.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(
                f"{section_name}.{field} must be a non-empty string."
            )
