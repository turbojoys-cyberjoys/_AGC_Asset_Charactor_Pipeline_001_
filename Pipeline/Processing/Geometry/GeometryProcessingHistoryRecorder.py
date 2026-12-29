from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)


VALID_PROCESSING_STATUSES = {
    "Completed",
    "Failed",
    "Skipped",
}


class GeometryProcessingHistoryError(Exception):
    """Raised when a geometry processing history record is invalid."""


class GeometryProcessingHistoryRecorder:
    """Create and append geometry processing history records."""

    def __init__(self, processor_name="GeometryProcessor"):
        # Validate the processor identity used in generated history records.
        if (
            not isinstance(processor_name, str)
            or not processor_name.strip()
        ):
            raise ValueError(
                "Processor name must be a non-empty string."
            )

        self.processor_name = processor_name

    @staticmethod
    def _get_timestamp(value, field_name):
        """Return a validated ISO 8601 timestamp."""

        # Generate a UTC timestamp when the caller does not supply one.
        if value is None:
            value = datetime.now(timezone.utc).isoformat()

        # Accept datetime objects and convert them to ISO 8601 strings.
        if isinstance(value, datetime):
            value = value.isoformat()

        # Validate the timestamp representation.
        if not isinstance(value, str) or not value.strip():
            raise GeometryProcessingHistoryError(
                field_name + " must be a valid ISO 8601 timestamp."
            )

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError:
            raise GeometryProcessingHistoryError(
                field_name + " must be a valid ISO 8601 timestamp."
            )

        return value, parsed

    @staticmethod
    def _get_mesh_source_file_id(manifest, mesh_id):
        """Resolve the source file registered for the requested mesh."""

        # Locate the geometry mesh collection.
        geometry = manifest.get("geometry")

        if not isinstance(geometry, dict):
            raise GeometryProcessingHistoryError(
                "Manifest geometry must be an object."
            )

        meshes = geometry.get("meshes")

        if not isinstance(meshes, list):
            raise GeometryProcessingHistoryError(
                "Manifest geometry meshes must be a list."
            )

        # Resolve exactly one mesh with the requested identifier.
        matching_meshes = [
            mesh
            for mesh in meshes
            if (
                isinstance(mesh, dict)
                and mesh.get("meshId") == mesh_id
            )
        ]

        if len(matching_meshes) != 1:
            raise GeometryProcessingHistoryError(
                "Expected exactly one matching geometry mesh."
            )

        source_file_id = matching_meshes[0].get("sourceFileId")

        if (
            not isinstance(source_file_id, str)
            or not source_file_id.strip()
        ):
            raise GeometryProcessingHistoryError(
                "Geometry mesh sourceFileId must be a non-empty string."
            )

        return source_file_id

    @staticmethod
    def _get_registered_file_ids(manifest):
        """Collect registered file identifiers."""

        files = manifest.get("files")

        if not isinstance(files, list):
            raise GeometryProcessingHistoryError(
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
    def _validate_file_ids(file_ids, field_name, registered_file_ids):
        """Validate output file references and their registration."""

        if not isinstance(file_ids, list):
            raise GeometryProcessingHistoryError(
                field_name + " must be a list."
            )

        seen_file_ids = set()

        for index, file_id in enumerate(file_ids):
            # Ensure each file reference is a non-empty string.
            if not isinstance(file_id, str) or not file_id.strip():
                raise GeometryProcessingHistoryError(
                    field_name
                    + "["
                    + str(index)
                    + "] must be a non-empty string."
                )

            # Reject duplicate file references.
            if file_id in seen_file_ids:
                raise GeometryProcessingHistoryError(
                    field_name
                    + " contains duplicate ID '"
                    + file_id
                    + "'."
                )

            seen_file_ids.add(file_id)

            # Ensure every reference resolves through the file registry.
            if file_id not in registered_file_ids:
                raise GeometryProcessingHistoryError(
                    field_name
                    + " references unknown file ID '"
                    + file_id
                    + "'."
                )

    def record(
        self,
        manifest,
        request,
        result=None,
        status=None,
        started_at=None,
        completed_at=None,
        processing_id=None,
    ):
        """Append a geometry processing record to the manifest.

        A result is supplied for completed, failed, or skipped executions.
        When execution raises an exception, callers can record the failure
        by supplying result=None and status="Failed".
        """

        # Validate the manifest and its production history destination.
        if not isinstance(manifest, dict):
            raise GeometryProcessingHistoryError(
                "Manifest must be an object."
            )

        production = manifest.get("production")

        if not isinstance(production, dict):
            raise GeometryProcessingHistoryError(
                "Manifest production must be an object."
            )

        history = production.get("processingHistory")

        if not isinstance(history, list):
            raise GeometryProcessingHistoryError(
                "Manifest processingHistory must be a list."
            )

        # Validate the request identity.
        mesh_id = getattr(request, "mesh_id", None)
        operation = getattr(request, "operation", None)
        parameters = getattr(request, "parameters", None)

        if not isinstance(mesh_id, str) or not mesh_id.strip():
            raise GeometryProcessingHistoryError(
                "Request mesh_id must be a non-empty string."
            )

        if not isinstance(operation, str) or not operation.strip():
            raise GeometryProcessingHistoryError(
                "Request operation must be a non-empty string."
            )

        if not isinstance(parameters, dict):
            raise GeometryProcessingHistoryError(
                "Request parameters must be an object."
            )

        # Resolve the input file associated with the requested mesh.
        input_file_ids = [
            self._get_mesh_source_file_id(manifest, mesh_id)
        ]

        # Resolve the result status and output references.
        if result is not None:
            if not isinstance(result, GeometryProcessingResult):
                raise GeometryProcessingHistoryError(
                    "Result must be a GeometryProcessingResult."
                )

            if (
                result.mesh_id != mesh_id
                or result.operation != operation
            ):
                raise GeometryProcessingHistoryError(
                    "Processing result identity does not match the request."
                )

            if status is not None and status != result.status:
                raise GeometryProcessingHistoryError(
                    "Explicit status does not match result status."
                )

            status = result.status
            output_file_ids = deepcopy(result.output_file_ids)

        else:
            # An exception-based failure has no result output references.
            if status is None:
                raise GeometryProcessingHistoryError(
                    "Status is required when no processing result is supplied."
                )

            output_file_ids = []

        # Validate the common processing status.
        if (
            not isinstance(status, str)
            or status not in VALID_PROCESSING_STATUSES
        ):
            raise GeometryProcessingHistoryError(
                "Unsupported geometry processing status: "
                + str(status)
            )

        # Validate the processing identifier.
        if processing_id is None:
            processing_id = "PROC_" + uuid4().hex.upper()

        if (
            not isinstance(processing_id, str)
            or not processing_id.strip()
        ):
            raise GeometryProcessingHistoryError(
                "Processing ID must be a non-empty string."
            )

        # Reject duplicate processing identifiers.
        for existing_record in history:
            if (
                isinstance(existing_record, dict)
                and existing_record.get("processingId") == processing_id
            ):
                raise GeometryProcessingHistoryError(
                    "Duplicate processingId: " + processing_id
                )

        # Validate timestamps and their chronological relationship.
        started_at, parsed_start = self._get_timestamp(
            started_at,
            "startedAt",
        )

        completed_at, parsed_end = self._get_timestamp(
            completed_at,
            "completedAt",
        )

        start_is_aware = parsed_start.tzinfo is not None
        end_is_aware = parsed_end.tzinfo is not None

        if start_is_aware != end_is_aware:
            raise GeometryProcessingHistoryError(
                "startedAt and completedAt must use compatible "
                "timezone information."
            )

        if parsed_end < parsed_start:
            raise GeometryProcessingHistoryError(
                "completedAt must not be earlier than startedAt."
            )

        # Verify every input and output file reference before mutation.
        registered_file_ids = self._get_registered_file_ids(manifest)

        self._validate_file_ids(
            input_file_ids,
            "inputFileIds",
            registered_file_ids,
        )

        self._validate_file_ids(
            output_file_ids,
            "outputFileIds",
            registered_file_ids,
        )

        # Build the record using the existing manifest processing schema.
        record = {
            "processingId": processing_id,
            "processor": self.processor_name,
            "operation": operation,
            "status": status,
            "startedAt": started_at,
            "completedAt": completed_at,
            "inputFileIds": input_file_ids,
            "outputFileIds": output_file_ids,
            "parameters": deepcopy(parameters),
        }

        # Append only after every field and reference has passed validation.
        history.append(record)

        return deepcopy(record)