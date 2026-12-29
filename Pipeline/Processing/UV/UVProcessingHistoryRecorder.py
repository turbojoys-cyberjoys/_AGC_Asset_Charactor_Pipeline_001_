
"""Record UV processing operations in the character manifest."""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from Pipeline.Core.ManifestFileManager import (
    get_manifest_file,
)


VALID_STATUSES = ("Completed", "Failed", "Skipped")


class UVProcessingHistoryRecorder:
    """Create and append validated UV processing history records."""

    def __init__(self, processor_name="UVProcessor"):
        # Keep the processor identity explicit in every history record.
        if not isinstance(processor_name, str) or not processor_name.strip():
            raise ValueError(
                "processor_name must be a non-empty string."
            )

        self.processor_name = processor_name

    @staticmethod
    def _utc_now():
        """Return the current UTC time as an ISO timestamp."""

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _parse_timestamp(value, field_name):
        """Validate and parse an ISO timestamp."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "{} must be a non-empty ISO timestamp.".format(field_name)
            )

        try:
            timestamp = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError as error:
            raise ValueError(
                "{} must be a valid ISO timestamp.".format(field_name)
            ) from error

        # Require timezone-aware timestamps so comparisons are unambiguous.
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError(
                "{} must include a timezone.".format(field_name)
            )

        return timestamp

    @staticmethod
    def _resolve_input_file_id(manifest, mesh_id):
        """Resolve the source file registered for the requested mesh."""

        geometry = manifest.get("geometry")

        if not isinstance(geometry, dict):
            raise ValueError("Manifest geometry must be an object.")

        meshes = geometry.get("meshes")

        if not isinstance(meshes, list):
            raise ValueError("Manifest geometry.meshes must be a list.")

        matching_mesh = None
        seen_mesh_ids = set()

        # Validate mesh identifiers while locating the requested mesh.
        for index, mesh in enumerate(meshes):
            if not isinstance(mesh, dict):
                raise ValueError(
                    "Manifest geometry.meshes[{}] must be an object."
                    .format(index)
                )

            registered_id = mesh.get("meshId")
            source_file_id = mesh.get("sourceFileId")

            if (
                not isinstance(registered_id, str)
                or not registered_id.strip()
            ):
                raise ValueError(
                    "Manifest geometry.meshes[{}].meshId "
                    "must be a non-empty string.".format(index)
                )

            if (
                not isinstance(source_file_id, str)
                or not source_file_id.strip()
            ):
                raise ValueError(
                    "Manifest geometry.meshes[{}].sourceFileId "
                    "must be a non-empty string.".format(index)
                )

            if registered_id in seen_mesh_ids:
                raise ValueError(
                    "Duplicate meshId '{}' in manifest.".format(
                        registered_id
                    )
                )

            seen_mesh_ids.add(registered_id)

            if registered_id == mesh_id:
                matching_mesh = mesh

        if matching_mesh is None:
            raise ValueError(
                "Mesh '{}' is not registered in the manifest."
                .format(mesh_id)
            )

        source_file_id = matching_mesh["sourceFileId"]

        # Confirm that the mesh's source file exists in the central registry.
        if get_manifest_file(manifest, source_file_id) is None:
            raise ValueError(
                "Mesh '{}' references unknown source file ID '{}'."
                .format(mesh_id, source_file_id)
            )

        return source_file_id

    @staticmethod
    def _validate_file_references(manifest, file_ids, field_name):
        """Validate that file IDs are unique and registered."""

        if not isinstance(file_ids, list):
            raise ValueError(
                "{} must be a list.".format(field_name)
            )

        seen_file_ids = set()

        for index, file_id in enumerate(file_ids):
            if not isinstance(file_id, str) or not file_id.strip():
                raise ValueError(
                    "{}[{}] must be a non-empty string."
                    .format(field_name, index)
                )

            if file_id in seen_file_ids:
                raise ValueError(
                    "{} contains duplicate file ID '{}'."
                    .format(field_name, file_id)
                )

            seen_file_ids.add(file_id)

            # Resolve every reference through the central file registry.
            if get_manifest_file(manifest, file_id) is None:
                raise ValueError(
                    "{} references unknown file ID '{}'."
                    .format(field_name, file_id)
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
        """Validate and append one UV processing history record."""

        # Validate the manifest and request before reading their fields.
        if not isinstance(manifest, dict):
            raise ValueError("manifest must be an object.")

        if not isinstance(request.mesh_id, str) or not request.mesh_id.strip():
            raise ValueError(
                "request.mesh_id must be a non-empty string."
            )

        if not isinstance(request.operation, str) or not request.operation.strip():
            raise ValueError(
                "request.operation must be a non-empty string."
            )

        if not isinstance(request.parameters, dict):
            raise ValueError(
                "request.parameters must be an object."
            )

        # Resolve the final status from the result unless explicitly supplied.
        if status is None:
            if result is None:
                raise ValueError(
                    "status is required when result is None."
                )
            status = result.status

        if status not in VALID_STATUSES:
            raise ValueError(
                "status must be one of: {}.".format(
                    ", ".join(VALID_STATUSES)
                )
            )

        # Ensure a supplied result belongs to this request.
        if result is not None:
            if result.mesh_id != request.mesh_id:
                raise ValueError(
                    "Result mesh_id does not match the request."
                )

            if result.operation != request.operation:
                raise ValueError(
                    "Result operation does not match the request."
                )

            if result.status != status:
                raise ValueError(
                    "Result status does not match the recorded status."
                )

            output_file_ids = deepcopy(result.output_file_ids)
        else:
            output_file_ids = []

        # Generate stable record metadata when callers do not provide it.
        if processing_id is None:
            processing_id = "PROC_" + uuid4().hex.upper()

        if not isinstance(processing_id, str) or not processing_id.strip():
            raise ValueError(
                "processing_id must be a non-empty string."
            )

        if started_at is None:
            started_at = self._utc_now()

        if completed_at is None:
            completed_at = self._utc_now()

        start_time = self._parse_timestamp(started_at, "started_at")
        completion_time = self._parse_timestamp(
            completed_at,
            "completed_at",
        )

        # Ensure both timestamps can be compared and are chronologically valid.
        try:
            if completion_time < start_time:
                raise ValueError(
                    "completed_at must not be earlier than started_at."
                )
        except TypeError as error:
            raise ValueError(
                "started_at and completed_at must use compatible timezones."
            ) from error

        # Resolve the mesh's source file as the operation's input.
        input_file_id = self._resolve_input_file_id(
            manifest,
            request.mesh_id,
        )

        input_file_ids = [input_file_id]

        # Validate all input and output references before modifying history.
        self._validate_file_references(
            manifest,
            input_file_ids,
            "inputFileIds",
        )
        self._validate_file_references(
            manifest,
            output_file_ids,
            "outputFileIds",
        )

        # Validate the production history container.
        production = manifest.get("production")

        if not isinstance(production, dict):
            raise ValueError(
                "Manifest production must be an object."
            )

        processing_history = production.get("processingHistory")

        if not isinstance(processing_history, list):
            raise ValueError(
                "Manifest production.processingHistory must be a list."
            )

        # Prevent processing identifiers from being reused.
        for index, existing_record in enumerate(processing_history):
            if not isinstance(existing_record, dict):
                raise ValueError(
                    "Manifest production.processingHistory[{}] "
                    "must be an object.".format(index)
                )

            if existing_record.get("processingId") == processing_id:
                raise ValueError(
                    "Duplicate processingId '{}'.".format(processing_id)
                )

        # Construct the complete record before appending it.
        history_record = {
            "processingId": processing_id,
            "processor": self.processor_name,
            "operation": request.operation,
            "status": status,
            "startedAt": started_at,
            "completedAt": completed_at,
            "inputFileIds": input_file_ids,
            "outputFileIds": output_file_ids,
            "parameters": deepcopy(request.parameters),
        }

        # Append only after every validation has succeeded.
        processing_history.append(history_record)

        return deepcopy(history_record)
