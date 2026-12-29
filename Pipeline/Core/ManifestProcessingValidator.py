
"""Validation of processing history records."""

from datetime import datetime


REQUIRED_PROCESSING_FIELDS = (
    "processingId",
    "processor",
    "operation",
    "status",
    "startedAt",
    "inputFileIds",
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


def validate_manifest_processing(manifest):
    """Validate processing history records.

    Checks required fields, timestamps, parameters, file ID lists,
    duplicate processing IDs, and file references.

    Generic record structure is handled by ManifestProductionValidator.
    """

    errors = []

    if not isinstance(manifest, dict):
        return errors

    production = manifest.get("production")

    if not isinstance(production, dict):
        return errors

    history = production.get("processingHistory")

    if not isinstance(history, list):
        return errors

    registered_file_ids = _get_registered_file_ids(manifest)
    seen_processing_ids = set()

    for index, record in enumerate(history):
        location = f"production.processingHistory[{index}]"

        # Generic production validation reports this.
        if not isinstance(record, dict):
            continue

        # Check required fields.
        for field in REQUIRED_PROCESSING_FIELDS:
            if field not in record:
                errors.append(
                    f"{location}.{field} is required."
                )

        processing_id = record.get("processingId")

        if not _is_non_empty_string(processing_id):
            if "processingId" in record:
                errors.append(
                    f"{location}.processingId must be a non-empty string."
                )
        elif processing_id in seen_processing_ids:
            errors.append(
                f"Duplicate processingId '{processing_id}'."
            )
        else:
            seen_processing_ids.add(processing_id)

        for field in ("processor", "operation", "status"):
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

        # Completion timestamp is optional.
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

        # Optional processing parameters.
        if (
            "parameters" in record
            and not isinstance(record["parameters"], dict)
        ):
            errors.append(
                f"{location}.parameters must be an object."
            )

        # Validate input and output file ID arrays.
        for field in ("inputFileIds", "outputFileIds"):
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
