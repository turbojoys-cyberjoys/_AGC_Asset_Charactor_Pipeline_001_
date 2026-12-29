
from datetime import datetime


_ALLOWED_SEVERITIES = {"error", "warning", "info"}
_ALLOWED_RESULT_STATUSES = {"passed", "failed", "warning", "skipped"}

_REQUIRED_FIELDS = (
    "validationId",
    "validator",
    "status",
    "startedAt",
    "targetVersionId",
    "results",
)


def _parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _timestamps_are_ordered(started_at, completed_at):
    # Compare timestamps only when both are valid.
    # Support either two timezone-aware or two timezone-naive timestamps.
    if started_at.tzinfo is None and completed_at.tzinfo is not None:
        return False

    if started_at.tzinfo is not None and completed_at.tzinfo is None:
        return False

    return completed_at >= started_at


def validate_manifest_validation(manifest):
    """
    Validate production.validationHistory records.

    Returns a list of validation error messages.
    """
    errors = []

    production = manifest.get("production")
    if not isinstance(production, dict):
        return errors

    history = production.get("validationHistory")
    if not isinstance(history, list):
        # The generic production validator handles this structure error.
        return errors

    files = manifest.get("files")
    if not isinstance(files, list):
        files = []

    known_file_ids = {
        item.get("fileId")
        for item in files
        if isinstance(item, dict)
        and isinstance(item.get("fileId"), str)
    }

    asset_versioning = manifest.get("assetVersioning")
    if not isinstance(asset_versioning, dict):
        asset_versioning = {}

    versions = asset_versioning.get("versions")
    if not isinstance(versions, list):
        versions = []

    known_version_ids = {
        item.get("versionId")
        for item in versions
        if isinstance(item, dict)
        and isinstance(item.get("versionId"), str)
    }

    seen_validation_ids = set()

    for index, record in enumerate(history):
        # The generic production validator reports non-object records.
        if not isinstance(record, dict):
            continue

        location = "validationHistory[{}]".format(index)

        # Required fields.
        for field in _REQUIRED_FIELDS:
            if field not in record:
                errors.append(
                    "{}.{} is required".format(location, field)
                )

        # String fields.
        for field in (
            "validationId",
            "validator",
            "status",
            "targetVersionId",
        ):
            value = record.get(field)

            if field not in record:
                continue

            if not isinstance(value, str) or not value.strip():
                errors.append(
                    "{}.{} must be a non-empty string".format(
                        location, field
                    )
                )

        # Unique validation IDs.
        validation_id = record.get("validationId")

        if isinstance(validation_id, str) and validation_id.strip():
            if validation_id in seen_validation_ids:
                errors.append(
                    "{}: Duplicate validationId '{}'".format(
                        location, validation_id
                    )
                )
            else:
                seen_validation_ids.add(validation_id)

        # Version reference.
        target_version_id = record.get("targetVersionId")

        if (
            isinstance(target_version_id, str)
            and target_version_id.strip()
            and target_version_id not in known_version_ids
        ):
            errors.append(
                "{} references unknown version ID '{}'".format(
                    location, target_version_id
                )
            )

        # Start timestamp.
        started_at = None

        if "startedAt" in record:
            started_at = _parse_timestamp(record.get("startedAt"))

            if started_at is None:
                errors.append(
                    "{}.startedAt must be a valid ISO 8601 timestamp".format(
                        location
                    )
                )

        # Optional completion timestamp.
        if "completedAt" in record:
            completed_at = _parse_timestamp(record.get("completedAt"))

            if completed_at is None:
                errors.append(
                    "{}.completedAt must be a valid ISO 8601 timestamp".format(
                        location
                    )
                )
            elif started_at is not None:
                try:
                    ordered = _timestamps_are_ordered(
                        started_at, completed_at
                    )
                except TypeError:
                    ordered = False

                if not ordered:
                    errors.append(
                        "{}.completedAt must not be earlier than startedAt "
                        "and must use a compatible timezone".format(
                            location
                        )
                    )

        # Optional target file references.
        if "targetFileIds" in record:
            target_file_ids = record.get("targetFileIds")

            if not isinstance(target_file_ids, list):
                errors.append(
                    "{}.targetFileIds must be an array".format(location)
                )
            else:
                seen_file_ids = set()

                for file_index, file_id in enumerate(target_file_ids):
                    if not isinstance(file_id, str) or not file_id.strip():
                        errors.append(
                            "{}.targetFileIds[{}] must be a non-empty "
                            "string".format(location, file_index)
                        )
                        continue

                    if file_id in seen_file_ids:
                        errors.append(
                            "{} contains duplicate target file ID '{}'".format(
                                location, file_id
                            )
                        )
                    else:
                        seen_file_ids.add(file_id)

                    if file_id not in known_file_ids:
                        errors.append(
                            "{} references unknown file ID '{}'".format(
                                location, file_id
                            )
                        )

        # Rule results.
        results = record.get("results")

        if "results" in record:
            if not isinstance(results, list):
                errors.append(
                    "{}.results must be an array".format(location)
                )
            else:
                for result_index, result in enumerate(results):
                    if not isinstance(result, dict):
                        # The generic production validator reports this.
                        continue

                    result_location = "{}.results[{}]".format(
                        location, result_index
                    )

                    for field in ("ruleId", "severity", "status"):
                        if field not in result:
                            errors.append(
                                "{}.{} is required".format(
                                    result_location, field
                                )
                            )
                            continue

                        value = result.get(field)

                        if not isinstance(value, str) or not value.strip():
                            errors.append(
                                "{}.{} must be a non-empty string".format(
                                    result_location, field
                                )
                            )

                    severity = result.get("severity")
                    if (
                        isinstance(severity, str)
                        and severity not in _ALLOWED_SEVERITIES
                    ):
                        errors.append(
                            "{}.severity must be one of: {}".format(
                                result_location,
                                ", ".join(sorted(_ALLOWED_SEVERITIES)),
                            )
                        )

                    result_status = result.get("status")
                    if (
                        isinstance(result_status, str)
                        and result_status not in _ALLOWED_RESULT_STATUSES
                    ):
                        errors.append(
                            "{}.status must be one of: {}".format(
                                result_location,
                                ", ".join(
                                    sorted(_ALLOWED_RESULT_STATUSES)
                                ),
                            )
                        )

                    if "message" in result:
                        message = result.get("message")

                        if not isinstance(message, str):
                            errors.append(
                                "{}.message must be a string".format(
                                    result_location
                                )
                            )

        # Optional summary.
        if "summary" in record:
            summary = record.get("summary")

            if not isinstance(summary, dict):
                errors.append(
                    "{}.summary must be an object".format(location)
                )
            else:
                summary_fields = (
                    "total",
                    "passed",
                    "failed",
                    "warnings",
                )

                summary_values = {}

                for field in summary_fields:
                    value = summary.get(field)

                    if (
                        not isinstance(value, int)
                        or isinstance(value, bool)
                        or value < 0
                    ):
                        errors.append(
                            "{}.summary.{} must be a non-negative integer"
                            .format(location, field)
                        )
                    else:
                        summary_values[field] = value

                if len(summary_values) == len(summary_fields):
                    counted_results = (
                        summary_values["passed"]
                        + summary_values["failed"]
                        + summary_values["warnings"]
                    )

                    if counted_results != summary_values["total"]:
                        errors.append(
                            "{}.summary counts must add up to total".format(
                                location
                            )
                        )

                    if (
                        isinstance(results, list)
                        and summary_values["total"] != len(results)
                    ):
                        errors.append(
                            "{}.summary.total must match the number of "
                            "results".format(location)
                        )

    return errors
