"""Record material processing operations in the manifest history."""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4


VALID_STATUSES = ("Completed", "Failed", "Skipped")


class MaterialProcessingHistoryError(Exception):
    """Raised when material processing history cannot be recorded."""


class MaterialProcessingHistoryRecorder:
    """Append validated material processing records to a manifest."""

    def __init__(self, processor_name="MaterialProcessor"):
        # Validate the processor identity used in history records.
        if (
            not isinstance(processor_name, str)
            or not processor_name.strip()
        ):
            raise ValueError(
                "processor_name must be a non-empty string."
            )

        self.processor_name = processor_name

    @staticmethod
    def _get_timestamp():
        """Return the current UTC timestamp."""

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _parse_timestamp(value):
        """Parse an ISO 8601 timestamp or return None."""

        if not isinstance(value, str) or not value.strip():
            return None

        try:
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            return None

    @staticmethod
    def _get_registered_file_ids(manifest):
        """Collect registered file IDs from the manifest."""

        files = manifest.get("files")

        if not isinstance(files, list):
            raise MaterialProcessingHistoryError(
                "Manifest files must be a list."
            )

        return {
            record["fileId"]
            for record in files
            if (
                isinstance(record, dict)
                and isinstance(record.get("fileId"), str)
                and record["fileId"].strip()
            )
        }

    @staticmethod
    def _validate_file_ids(field, file_ids, registered_file_ids):
        """Validate a history file-ID list and its registry references."""

        if not isinstance(file_ids, list):
            raise MaterialProcessingHistoryError(
                "{} must be a list.".format(field)
            )

        seen_ids = set()

        for index, file_id in enumerate(file_ids):
            # Require a usable file identifier.
            if not isinstance(file_id, str) or not file_id.strip():
                raise MaterialProcessingHistoryError(
                    "{}[{}] must be a non-empty string."
                    .format(field, index)
                )

            # Prevent ambiguous duplicate references.
            if file_id in seen_ids:
                raise MaterialProcessingHistoryError(
                    "{} contains duplicate file ID '{}'."
                    .format(field, file_id)
                )

            seen_ids.add(file_id)

            # Every history reference must resolve through the file registry.
            if file_id not in registered_file_ids:
                raise MaterialProcessingHistoryError(
                    "{} references unknown file ID '{}'."
                    .format(field, file_id)
                )

    @staticmethod
    def _validate_timestamps(started_at, completed_at):
        """Validate timestamps and their chronological relationship."""

        start_value = (
            MaterialProcessingHistoryRecorder._parse_timestamp(
                started_at
            )
        )

        if start_value is None:
            raise MaterialProcessingHistoryError(
                "started_at must be a valid ISO 8601 timestamp."
            )

        if completed_at is None:
            return

        end_value = (
            MaterialProcessingHistoryRecorder._parse_timestamp(
                completed_at
            )
        )

        if end_value is None:
            raise MaterialProcessingHistoryError(
                "completed_at must be a valid ISO 8601 timestamp."
            )

        # Avoid comparing naive and timezone-aware datetime values.
        start_is_aware = start_value.tzinfo is not None
        end_is_aware = end_value.tzinfo is not None

        if start_is_aware != end_is_aware:
            raise MaterialProcessingHistoryError(
                "started_at and completed_at must use compatible "
                "timezone information."
            )

        if end_value < start_value:
            raise MaterialProcessingHistoryError(
                "completed_at must not be earlier than started_at."
            )

    @staticmethod
    def _get_history(manifest):
        """Resolve the existing processing history without replacing it."""

        production = manifest.get("production")

        if not isinstance(production, dict):
            raise MaterialProcessingHistoryError(
                "Manifest production must be an object."
            )

        history = production.get("processingHistory")

        if not isinstance(history, list):
            raise MaterialProcessingHistoryError(
                "Manifest production.processingHistory must be a list."
            )

        return history

    @staticmethod
    def _generate_processing_id(history):
        """Generate a processing ID that is not already in use."""

        existing_ids = {
            record.get("processingId")
            for record in history
            if isinstance(record, dict)
        }

        # UUID-backed IDs avoid collisions with existing history records.
        while True:
            processing_id = "PROC_" + uuid4().hex.upper()

            if processing_id not in existing_ids:
                return processing_id

    def record(
        self,
        manifest,
        request,
        result=None,
        status=None,
        input_file_ids=None,
        started_at=None,
        completed_at=None,
        processing_id=None,
    ):
        """Validate and append one material processing history record."""

        # Validate the manifest and request containers.
        if not isinstance(manifest, dict):
            raise MaterialProcessingHistoryError(
                "Manifest must be an object."
            )

        if not isinstance(request.material_id, str) or not request.material_id.strip():
            raise MaterialProcessingHistoryError(
                "Request material_id must be a non-empty string."
            )

        if not isinstance(request.operation, str) or not request.operation.strip():
            raise MaterialProcessingHistoryError(
                "Request operation must be a non-empty string."
            )

        if not isinstance(request.parameters, dict):
            raise MaterialProcessingHistoryError(
                "Request parameters must be an object."
            )

        # Resolve the current history before generating an ID.
        history = self._get_history(manifest)

        # Use the operation result unless the caller explicitly supplies a status.
        if status is None:
            if result is None:
                raise MaterialProcessingHistoryError(
                    "A result or explicit status is required."
                )

            status = result.status

        if status not in VALID_STATUSES:
            raise MaterialProcessingHistoryError(
                "status must be one of: {}."
                .format(", ".join(VALID_STATUSES))
            )

        # Resolve output references from the operation result.
        if result is None:
            output_file_ids = []
        else:
            if result.material_id != request.material_id:
                raise MaterialProcessingHistoryError(
                    "Result material_id does not match the request."
                )

            if result.operation != request.operation:
                raise MaterialProcessingHistoryError(
                    "Result operation does not match the request."
                )

            output_file_ids = result.output_file_ids

        # Default to no external file inputs when none are supplied.
        if input_file_ids is None:
            input_file_ids = []

        # Capture timestamps when the caller does not provide them.
        if started_at is None:
            started_at = self._get_timestamp()

        if completed_at is None and status in VALID_STATUSES:
            completed_at = self._get_timestamp()

        self._validate_timestamps(started_at, completed_at)

        # Resolve all file references against the central file registry.
        registered_file_ids = self._get_registered_file_ids(manifest)

        self._validate_file_ids(
            "inputFileIds",
            input_file_ids,
            registered_file_ids,
        )

        self._validate_file_ids(
            "outputFileIds",
            output_file_ids,
            registered_file_ids,
        )

        # Validate the processing ID or generate a new unique one.
        if processing_id is None:
            processing_id = self._generate_processing_id(history)

        if (
            not isinstance(processing_id, str)
            or not processing_id.strip()
        ):
            raise MaterialProcessingHistoryError(
                "processing_id must be a non-empty string."
            )

        if any(
            isinstance(record, dict)
            and record.get("processingId") == processing_id
            for record in history
        ):
            raise MaterialProcessingHistoryError(
                "Duplicate processingId '{}'.".format(processing_id)
            )

        # Construct the record only after all validation succeeds.
        record = {
            "processingId": processing_id,
            "processor": self.processor_name,
            "operation": request.operation,
            "status": status,
            "startedAt": started_at,
            "completedAt": completed_at,
            "inputFileIds": list(input_file_ids),
            "outputFileIds": list(output_file_ids),
            "parameters": deepcopy(request.parameters),
        }

        # Append only after the complete record has been validated.
        history.append(record)

        return deepcopy(record)