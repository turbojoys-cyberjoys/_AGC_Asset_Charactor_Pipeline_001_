
from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from Pipeline.Core.ManifestFileManager import get_manifest_file
from Pipeline.Core.ManifestSkeletonManager import get_manifest_skeleton
from Pipeline.Core.ManifestProcessingValidator import (
    validate_manifest_processing,
)


class RiggingProcessingHistoryError(Exception):
    """Raised when rigging processing history cannot be recorded."""


class RiggingProcessingHistoryRecorder:
    """Records validated rigging operations in the character manifest."""

    def __init__(self, processor_name="RiggingProcessor"):
        # Keep the processor name configurable while providing a stable default.
        self.processor_name = processor_name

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
        # Validate the manifest and request before resolving any references.
        if not isinstance(manifest, dict):
            raise RiggingProcessingHistoryError(
                "Manifest must be a dictionary."
            )

        if request is None:
            raise RiggingProcessingHistoryError(
                "A rigging processing request is required."
            )

        skeleton_id = getattr(request, "skeleton_id", None)
        mesh_id = getattr(request, "mesh_id", None)
        operation = getattr(request, "operation", None)
        parameters = getattr(request, "parameters", {})

        if not isinstance(skeleton_id, str) or not skeleton_id:
            raise RiggingProcessingHistoryError(
                "Request must contain a valid skeleton_id."
            )

        if not isinstance(operation, str) or not operation:
            raise RiggingProcessingHistoryError(
                "Request must contain a valid operation."
            )

        if parameters is None:
            parameters = {}

        if not isinstance(parameters, dict):
            raise RiggingProcessingHistoryError(
                "Request parameters must be a dictionary."
            )

        # Resolve the skeleton and its registered source file.
        try:
            skeleton = get_manifest_skeleton(manifest, skeleton_id)
        except Exception as exc:
            raise RiggingProcessingHistoryError(
                "Unable to resolve skeleton '{}'.".format(skeleton_id)
            ) from exc

        if not isinstance(skeleton, dict):
            raise RiggingProcessingHistoryError(
                "Skeleton '{}' was not found.".format(skeleton_id)
            )

        skeleton_source_file_id = skeleton.get("sourceFileId")

        if not isinstance(skeleton_source_file_id, str) or not skeleton_source_file_id:
            raise RiggingProcessingHistoryError(
                "Skeleton '{}' has no valid sourceFileId.".format(
                    skeleton_id
                )
            )

        # Include the optional mesh source file when the request identifies a mesh.
        input_file_ids = [skeleton_source_file_id]

        if mesh_id is not None:
            if not isinstance(mesh_id, str) or not mesh_id:
                raise RiggingProcessingHistoryError(
                    "Request mesh_id must be a non-empty string when provided."
                )

            geometry = manifest.get("geometry")
            meshes = geometry.get("meshes") if isinstance(geometry, dict) else None

            if not isinstance(meshes, list):
                raise RiggingProcessingHistoryError(
                    "Manifest geometry.meshes must be a list."
                )

            matching_meshes = [
                mesh for mesh in meshes
                if isinstance(mesh, dict) and mesh.get("meshId") == mesh_id
            ]

            if len(matching_meshes) != 1:
                raise RiggingProcessingHistoryError(
                    "Mesh '{}' must resolve to exactly one manifest record.".format(
                        mesh_id
                    )
                )

            mesh_source_file_id = matching_meshes[0].get("sourceFileId")

            if not isinstance(mesh_source_file_id, str) or not mesh_source_file_id:
                raise RiggingProcessingHistoryError(
                    "Mesh '{}' has no valid sourceFileId.".format(mesh_id)
                )

            input_file_ids.append(mesh_source_file_id)

        # Remove duplicate file references while preserving their original order.
        input_file_ids = list(dict.fromkeys(input_file_ids))

        # Confirm that every input file is registered.
        for file_id in input_file_ids:
            try:
                file_record = get_manifest_file(manifest, file_id)
            except Exception as exc:
                raise RiggingProcessingHistoryError(
                    "Unable to resolve input file '{}'.".format(file_id)
                ) from exc

            if not isinstance(file_record, dict):
                raise RiggingProcessingHistoryError(
                    "Input file '{}' is not registered.".format(file_id)
                )

        # Resolve the operation result and its final status.
        if result is not None:
            if getattr(result, "skeleton_id", None) != skeleton_id:
                raise RiggingProcessingHistoryError(
                    "Result skeleton_id does not match the request."
                )

            if getattr(result, "mesh_id", None) != mesh_id:
                raise RiggingProcessingHistoryError(
                    "Result mesh_id does not match the request."
                )

            if getattr(result, "operation", None) != operation:
                raise RiggingProcessingHistoryError(
                    "Result operation does not match the request."
                )

        final_status = status

        if final_status is None and result is not None:
            final_status = getattr(result, "status", None)

        if final_status not in ("Completed", "Failed", "Skipped"):
            raise RiggingProcessingHistoryError(
                "Processing status must be Completed, Failed, or Skipped."
            )

        # Extract output file references from the result.
        output_file_ids = []

        if result is not None:
            result_output_ids = getattr(result, "output_file_ids", [])

            if not isinstance(result_output_ids, list):
                raise RiggingProcessingHistoryError(
                    "Result output_file_ids must be a list."
                )

            if any(
                not isinstance(file_id, str) or not file_id
                for file_id in result_output_ids
            ):
                raise RiggingProcessingHistoryError(
                    "Result output_file_ids must contain non-empty strings."
                )

            if len(result_output_ids) != len(set(result_output_ids)):
                raise RiggingProcessingHistoryError(
                    "Result output_file_ids must not contain duplicates."
                )

            output_file_ids = list(result_output_ids)

        # Confirm that every output file is registered before recording it.
        for file_id in output_file_ids:
            try:
                file_record = get_manifest_file(manifest, file_id)
            except Exception as exc:
                raise RiggingProcessingHistoryError(
                    "Unable to resolve output file '{}'.".format(file_id)
                ) from exc

            if not isinstance(file_record, dict):
                raise RiggingProcessingHistoryError(
                    "Output file '{}' is not registered.".format(file_id)
                )

        # Generate stable record metadata and UTC timestamps.
        if processing_id is None:
            processing_id = "PROC_{}".format(uuid4().hex)

        if not isinstance(processing_id, str) or not processing_id:
            raise RiggingProcessingHistoryError(
                "processing_id must be a non-empty string."
            )

        if started_at is None:
            started_at = datetime.now(timezone.utc).isoformat()

        if completed_at is None:
            completed_at = datetime.now(timezone.utc).isoformat()

        # Build the record using the common production-history schema.
        record = {
            "processingId": processing_id,
            "processor": self.processor_name,
            "operation": operation,
            "status": final_status,
            "startedAt": started_at,
            "completedAt": completed_at,
            "inputFileIds": input_file_ids,
            "outputFileIds": output_file_ids,
            "parameters": deepcopy(parameters),
        }

        # Validate the production section before modifying the original manifest.
        production = manifest.get("production")

        if not isinstance(production, dict):
            raise RiggingProcessingHistoryError(
                "Manifest production section must be a dictionary."
            )

        processing_history = production.get("processingHistory")

        if not isinstance(processing_history, list):
            raise RiggingProcessingHistoryError(
                "Manifest production.processingHistory must be a list."
            )

        staged_manifest = deepcopy(manifest)
        staged_manifest["production"]["processingHistory"].append(
            deepcopy(record)
        )

        errors = validate_manifest_processing(staged_manifest)

        if errors:
            raise RiggingProcessingHistoryError(
                "Processing history validation failed: {}".format(
                    "; ".join(str(error) for error in errors)
                )
            )

        # Append only after the candidate record passes validation.
        manifest["production"]["processingHistory"].append(
            deepcopy(record)
        )

        return deepcopy(record)
