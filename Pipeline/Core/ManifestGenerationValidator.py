
"""Validation of generation history records."""

from datetime import datetime


REQUIRED_GENERATION_FIELDS = (
    "generationId",
    "provider",
    "model",
    "status",
    "startedAt",
    "referenceFileIds",
    "outputFileIds",
)


def _is_non_empty_string(value):
    return isinstance(value, str) and bool(value.strip())


def _parse_timestamp(value):
    """Parse an ISO 8601 timestamp, returning None when invalid."""

    if not _is_non_empty_string(value):
        return None

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError:
        return None


def _get_registered_file_ids(manifest):
    """Collect valid file IDs from the manifest file registry."""

    files = manifest.get("files")

    if not isinstance(files, list):
        return set()

    return {
        record["fileId"]
        for record in files
        if (
            isinstance(record, dict)
            and _is_non_empty_string(record.get("fileId"))
        )
    }


def validate_manifest_generation(manifest):
    """Validate generation history records.

    Checks required fields, timestamps, parameter structure,
    file ID lists, duplicate generation IDs, and file references.

    Generic record structure is handled by ManifestProductionValidator.
    """

    errors = []

    if not isinstance(manifest, dict):
        return errors

    production = manifest.get("production")

    if not isinstance(production, dict):
        return errors

    history = production.get("generationHistory")

    if not isinstance(history, list):
        return errors

    registered_file_ids = _get_registered_file_ids(manifest)
    seen_generation_ids = set()

    for index, record in enumerate(history):
        location = f"production.generationHistory[{index}]"

        # Generic production validation reports this.
        if not isinstance(record, dict):
            continue

        # Check required fields.
        for field in REQUIRED_GENERATION_FIELDS:
            if field not in record:
                errors.append(
                    f"{location}.{field} is required."
                )

        generation_id = record.get("generationId")

        if not _is_non_empty_string(generation_id):
            if "generationId" in record:
                errors.append(
                    f"{location}.generationId must be a non-empty string."
                )
        elif generation_id in seen_generation_ids:
            errors.append(
                f"Duplicate generationId '{generation_id}'."
            )
        else:
            seen_generation_ids.add(generation_id)

        for field in ("provider", "model", "status"):
            if (
                field in record
                and not _is_non_empty_string(record[field])
            ):
                errors.append(
                    f"{location}.{field} must be a non-empty string."
                )

        # Validate start timestamp.
        started_at = _parse_timestamp(record.get("startedAt"))

        if started_at is None:
            errors.append(
                f"{location}.startedAt must be a valid ISO 8601 timestamp."
            )

        # Completion timestamp is optional because an operation
        # may still be running or may not have completed normally.
        completed_at = None

        if "completedAt" in record:
            completed_at = _parse_timestamp(record["completedAt"])

            if completed_at is None:
                errors.append(
                    f"{location}.completedAt must be a valid ISO 8601 timestamp."
                )

        # Compare timestamps only when both are valid and use
        # compatible timezone information.
        if started_at is not None and completed_at is not None:
            start_is_aware = started_at.tzinfo is not None
            end_is_aware = completed_at.tzinfo is not None

            if start_is_aware != end_is_aware:
                errors.append(
                    f"{location}.startedAt and completedAt "
                    "must use compatible timezone information."
                )
            elif completed_at < started_at:
                errors.append(
                    f"{location}.completedAt must not be earlier "
                    "than startedAt."
                )

        # Prompt is optional, but must be a string when provided.
        if (
            "prompt" in record
            and not isinstance(record["prompt"], str)
        ):
            errors.append(
                f"{location}.prompt must be a string."
            )

        # Provider-specific parameters are optional.
        if (
            "parameters" in record
            and not isinstance(record["parameters"], dict)
        ):
            errors.append(
                f"{location}.parameters must be an object."
            )

        # Validate reference and output file ID arrays.
        for field in ("referenceFileIds", "outputFileIds"):
            if field not in record:
                continue

            file_ids = record[field]

            if not isinstance(file_ids, list):
                errors.append(
                    f"{location}.{field} must be an array."
                )
                continue

            seen_file_ids = set()

            for file_index, file_id in enumerate(file_ids):
                if not _is_non_empty_string(file_id):
                    errors.append(
                        f"{location}.{field}[{file_index}] "
                        "must be a non-empty string."
                    )
                    continue

                if file_id in seen_file_ids:
                    errors.append(
                        f"{location}.{field} contains duplicate ID "
                        f"'{file_id}'."
                    )
                    continue

                seen_file_ids.add(file_id)

                if file_id not in registered_file_ids:
                    errors.append(
                        f"{location}.{field}[{file_index}] references "
                        f"unknown file ID '{file_id}'."
                    )

    return errors
