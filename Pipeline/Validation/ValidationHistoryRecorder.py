
"""Records validation executions in the character manifest."""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from Pipeline.Core.ManifestValidationValidator import (
    validate_manifest_validation,
)
from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationRuleResult import ValidationRuleResult


class ValidationHistoryRecorderError(Exception):
    """Raised when validation history cannot be recorded."""


class ValidationHistoryRecorder:
    """Creates and appends validated production.validationHistory records."""

    def __init__(self, id_factory=None, clock=None):
        # Allow deterministic IDs and timestamps in unit tests.
        self._id_factory = id_factory or (
            lambda: "VAL_{}".format(uuid4().hex.upper())
        )
        self._clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

    def _format_timestamp(self, value, field_name):
        # Generate a timestamp when the caller does not supply one.
        if value is None:
            value = self._clock()

        # Normalize datetime objects into ISO 8601 strings.
        if isinstance(value, datetime):
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)

            value = value.isoformat().replace("+00:00", "Z")

        # Reject unsupported or malformed timestamp values.
        if not isinstance(value, str) or not value.strip():
            raise ValidationHistoryRecorderError(
                "{} must be a valid ISO 8601 timestamp".format(field_name)
            )

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise ValidationHistoryRecorderError(
                "{} must be a valid ISO 8601 timestamp".format(field_name)
            ) from exc

        return value, parsed

    def _generate_validation_id(self, history):
        # Collect existing IDs so generated IDs cannot overwrite history.
        existing_ids = {
            record.get("validationId")
            for record in history
            if isinstance(record, dict)
        }

        # Retry if an ID factory produces an existing identifier.
        for _ in range(100):
            validation_id = self._id_factory()

            if (
                isinstance(validation_id, str)
                and validation_id.strip()
                and validation_id not in existing_ids
            ):
                return validation_id

        raise ValidationHistoryRecorderError(
            "Unable to generate a unique validation ID"
        )

    def _validate_manifest_targets(self, manifest, request):
        # Resolve the requested version against the manifest version registry.
        asset_versioning = manifest.get("assetVersioning")

        if not isinstance(asset_versioning, dict):
            raise ValidationHistoryRecorderError(
                "Manifest assetVersioning must be an object"
            )

        versions = asset_versioning.get("versions")

        if not isinstance(versions, list):
            raise ValidationHistoryRecorderError(
                "Manifest assetVersioning.versions must be an array"
            )

        known_version_ids = {
            item.get("versionId")
            for item in versions
            if isinstance(item, dict)
        }

        if request.target_version_id not in known_version_ids:
            raise ValidationHistoryRecorderError(
                "Unknown target version ID '{}'".format(
                    request.target_version_id
                )
            )

        # Resolve every requested target file against the file registry.
        files = manifest.get("files")

        if not isinstance(files, list):
            raise ValidationHistoryRecorderError(
                "Manifest files must be an array"
            )

        known_file_ids = {
            item.get("fileId")
            for item in files
            if isinstance(item, dict)
        }

        for file_id in request.target_file_ids:
            if file_id not in known_file_ids:
                raise ValidationHistoryRecorderError(
                    "Unknown target file ID '{}'".format(file_id)
                )

    def _serialize_results(self, results):
        # Convert validated result objects into manifest-compatible records.
        serialized = []

        for index, result in enumerate(results):
            if not isinstance(result, ValidationRuleResult):
                raise ValidationHistoryRecorderError(
                    "Validation result at index {} has an invalid type"
                    .format(index)
                )

            serialized.append(deepcopy(result.to_dict()))

        return serialized

    def _derive_status(self, results):
        # Derive the overall run status from individual rule outcomes.
        statuses = {
            result["status"]
            for result in results
        }

        if "failed" in statuses:
            return "Failed"

        if "warning" in statuses:
            return "Warning"

        if statuses and statuses == {"skipped"}:
            return "Skipped"

        return "Passed"

    def _build_summary(self, results):
        # The existing manifest schema has no skipped counter.
        if any(
            result["status"] == "skipped"
            for result in results
        ):
            return None

        # Count results by their execution status, not their severity.
        return {
            "total": len(results),
            "passed": sum(
                result["status"] == "passed"
                for result in results
            ),
            "failed": sum(
                result["status"] == "failed"
                for result in results
            ),
            "warnings": sum(
                result["status"] == "warning"
                for result in results
            ),
        }

    def record_validation(
        self,
        manifest,
        request,
        results,
        validator="ValidationProcessor",
        started_at=None,
        completed_at=None,
        status=None,
    ):
        """Append one validated validation-history record.

        Returns a deep copy of the appended record.
        """

        # Validate the input objects before accessing their contents.
        if not isinstance(manifest, dict):
            raise ValidationHistoryRecorderError(
                "Manifest must be an object"
            )

        if not isinstance(request, ValidationRequest):
            raise ValidationHistoryRecorderError(
                "Request must be a ValidationRequest"
            )

        if not isinstance(results, (list, tuple)):
            raise ValidationHistoryRecorderError(
                "Results must be a list or tuple"
            )

        if not isinstance(validator, str) or not validator.strip():
            raise ValidationHistoryRecorderError(
                "Validator must be a non-empty string"
            )

        if status is not None and (
            not isinstance(status, str) or not status.strip()
        ):
            raise ValidationHistoryRecorderError(
                "Status must be a non-empty string"
            )

        # Stage all changes on a copy to keep recording atomic.
        staged_manifest = deepcopy(manifest)
        production = staged_manifest.get("production")

        if not isinstance(production, dict):
            raise ValidationHistoryRecorderError(
                "Manifest production section must be an object"
            )

        history = production.get("validationHistory")

        if not isinstance(history, list):
            raise ValidationHistoryRecorderError(
                "Manifest production.validationHistory must be an array"
            )

        # Validate the requested version and file references.
        self._validate_manifest_targets(staged_manifest, request)

        # Serialize rule results before constructing the history record.
        serialized_results = self._serialize_results(results)

        # Generate and validate the record timestamps.
        started_value, started_parsed = self._format_timestamp(
            started_at,
            "startedAt",
        )
        completed_value, completed_parsed = self._format_timestamp(
            completed_at,
            "completedAt",
        )

        # Require compatible timezone information and ordered timestamps.
        if (
            (started_parsed.tzinfo is None)
            != (completed_parsed.tzinfo is None)
        ):
            raise ValidationHistoryRecorderError(
                "startedAt and completedAt must use compatible timezones"
            )

        if completed_parsed < started_parsed:
            raise ValidationHistoryRecorderError(
                "completedAt must not be earlier than startedAt"
            )

        # Build the record using the established manifest field names.
        record = {
            "validationId": self._generate_validation_id(history),
            "validator": validator,
            "status": status or self._derive_status(serialized_results),
            "startedAt": started_value,
            "completedAt": completed_value,
            "targetVersionId": request.target_version_id,
            "results": serialized_results,
        }

        # Store target file references only when the request specifies them.
        if request.target_file_ids:
            record["targetFileIds"] = list(request.target_file_ids)

        # Add the existing summary format when all result statuses are countable.
        summary = self._build_summary(serialized_results)

        if summary is not None:
            record["summary"] = summary

        # Append to the staged history and validate the complete history.
        history.append(record)

        errors = validate_manifest_validation(staged_manifest)

        if errors:
            raise ValidationHistoryRecorderError(
                "Validation history record is invalid: {}".format(
                    "; ".join(errors)
                )
            )

        # Commit only the validated history list to the original manifest.
        manifest["production"]["validationHistory"] = deepcopy(history)

        return deepcopy(record)
