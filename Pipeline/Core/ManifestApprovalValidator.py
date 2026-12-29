
from datetime import datetime


_ALLOWED_STAGES = {
    "Reference",
    "Generation",
    "Geometry",
    "Rigging",
    "Animation",
    "Materials",
    "Export",
    "Final",
}

_ALLOWED_DECISIONS = {
    "Approved",
    "Rejected",
    "NeedsRevision",
}

_REQUIRED_FIELDS = (
    "approvalId",
    "stage",
    "decision",
    "reviewer",
    "timestamp",
    "targetVersionId",
)


def _parse_timestamp(value):
    """Parse an ISO 8601 timestamp, returning None when invalid."""
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def validate_manifest_approval(manifest):
    """
    Validate production.approvalHistory records.

    Returns a list of validation error messages.
    """
    errors = []

    # Locate the approval history without duplicating structural errors
    # already handled by the generic production history validator.
    production = manifest.get("production")
    if not isinstance(production, dict):
        return errors

    history = production.get("approvalHistory")
    if not isinstance(history, list):
        return errors

    # Build the set of known asset version IDs for reference checking.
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

    # Track IDs to prevent duplicate approval records.
    seen_approval_ids = set()

    for index, record in enumerate(history):
        # The generic production validator handles non-object records.
        if not isinstance(record, dict):
            continue

        location = "approvalHistory[{}]".format(index)

        # Check that all required fields are present.
        for field in _REQUIRED_FIELDS:
            if field not in record:
                errors.append(
                    "{}.{} is required".format(location, field)
                )

        # Check required fields that must contain non-empty strings.
        for field in _REQUIRED_FIELDS:
            if field not in record:
                continue

            value = record.get(field)

            if not isinstance(value, str) or not value.strip():
                errors.append(
                    "{}.{} must be a non-empty string".format(
                        location, field
                    )
                )

        # Ensure each approval record has a unique ID.
        approval_id = record.get("approvalId")

        if isinstance(approval_id, str) and approval_id.strip():
            if approval_id in seen_approval_ids:
                errors.append(
                    "{}: Duplicate approvalId '{}'".format(
                        location, approval_id
                    )
                )
            else:
                seen_approval_ids.add(approval_id)

        # Ensure the approval stage is supported.
        stage = record.get("stage")

        if isinstance(stage, str) and stage.strip():
            if stage not in _ALLOWED_STAGES:
                errors.append(
                    "{}.stage must be one of: {}".format(
                        location,
                        ", ".join(sorted(_ALLOWED_STAGES)),
                    )
                )

        # Ensure the decision is supported.
        decision = record.get("decision")

        if isinstance(decision, str) and decision.strip():
            if decision not in _ALLOWED_DECISIONS:
                errors.append(
                    "{}.decision must be one of: {}".format(
                        location,
                        ", ".join(sorted(_ALLOWED_DECISIONS)),
                    )
                )

        # Validate the approval timestamp.
        if "timestamp" in record:
            timestamp = _parse_timestamp(record.get("timestamp"))

            if timestamp is None:
                errors.append(
                    "{}.timestamp must be a valid ISO 8601 timestamp"
                    .format(location)
                )

        # Ensure the approval refers to an existing asset version.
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

        # Comments are optional, but must remain textual when supplied.
        if "comments" in record:
            comments = record.get("comments")

            if not isinstance(comments, str):
                errors.append(
                    "{}.comments must be a string".format(location)
                )

    return errors
