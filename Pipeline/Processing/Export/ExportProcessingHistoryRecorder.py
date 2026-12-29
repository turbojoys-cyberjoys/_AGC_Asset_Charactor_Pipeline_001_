
"""Records export processing operations in the character manifest."""

import copy
import uuid

from datetime import datetime, timezone

from Pipeline.Core.ManifestFileManager import get_manifest_file
from Pipeline.Core.ManifestProcessingValidator import (
    validate_manifest_processing
)
from Pipeline.Processing.Export.ExportProcessingRequest import (
    ExportProcessingRequest
)
from Pipeline.Processing.Export.ExportProcessingResult import (
    ExportProcessingResult
)


VALID_EXPORT_STATUSES = ("Completed", "Failed", "Skipped")


class ExportProcessingHistoryRecorderError(Exception):
    """Raised when export processing history cannot be recorded."""


class ExportProcessingHistoryRecorder:
    """Creates validated processing-history records for export operations."""

    def record(
        self,
        manifest,
        request,
        result=None,
        status=None,
        input_file_ids=None,
        started_at=None,
        completed_at=None,
        processing_id=None
    ):
        # Validate the manifest and request before accessing their contents.
        if not isinstance(manifest, dict):
            raise ExportProcessingHistoryRecorderError(
                "Manifest must be a dictionary."
            )

        if not isinstance(request, ExportProcessingRequest):
            raise ExportProcessingHistoryRecorderError(
                "Request must be an ExportProcessingRequest."
            )

        if (
            not isinstance(request.engine, str)
            or not request.engine.strip()
        ):
            raise ExportProcessingHistoryRecorderError(
                "Request engine must be a non-empty string."
            )

        if (
            not isinstance(request.operation, str)
            or not request.operation.strip()
        ):
            raise ExportProcessingHistoryRecorderError(
                "Request operation must be a non-empty string."
            )

        if not isinstance(request.parameters, dict):
            raise ExportProcessingHistoryRecorderError(
                "Request parameters must be a dictionary."
            )

        # Validate an optional processing result before deriving its status.
        if result is not None:
            if not isinstance(result, ExportProcessingResult):
                raise ExportProcessingHistoryRecorderError(
                    "Result must be an ExportProcessingResult."
                )

            if status is not None and status != result.status:
                raise ExportProcessingHistoryRecorderError(
                    "Explicit status does not match result status."
                )

            status = result.status

        # Require an explicit status when no result was returned.
        if status not in VALID_EXPORT_STATUSES:
            raise ExportProcessingHistoryRecorderError(
                "Invalid export processing status."
            )

        # Resolve the production processing-history registry.
        production = manifest.get("production")

        if not isinstance(production, dict):
            raise ExportProcessingHistoryRecorderError(
                "Manifest production section must be a dictionary."
            )

        processing_history = production.get("processingHistory")

        if not isinstance(processing_history, list):
            raise ExportProcessingHistoryRecorderError(
                "Production processingHistory must be a list."
            )

        # Validate and resolve all explicitly supplied input file references.
        if input_file_ids is None:
            input_file_ids = []

        if not isinstance(input_file_ids, list):
            raise ExportProcessingHistoryRecorderError(
                "Input file IDs must be a list."
            )

        validated_input_file_ids = []
        seen_input_file_ids = set()

        for file_id in input_file_ids:
            if not isinstance(file_id, str) or not file_id.strip():
                raise ExportProcessingHistoryRecorderError(
                    "Input file IDs must be non-empty strings."
                )

            if file_id in seen_input_file_ids:
                raise ExportProcessingHistoryRecorderError(
                    "Duplicate input file ID: {}".format(file_id)
                )

            try:
                source_file = get_manifest_file(manifest, file_id)
            except Exception as exc:
                raise ExportProcessingHistoryRecorderError(
                    "Unable to resolve input file '{}': {}".format(
                        file_id, exc
                    )
                )

            if source_file is None:
                raise ExportProcessingHistoryRecorderError(
                    "Input file is not registered: {}".format(file_id)
                )

            seen_input_file_ids.add(file_id)
            validated_input_file_ids.append(file_id)

        # Collect output file IDs only for a completed operation.
        output_file_ids = []

        if status == "Completed" and result is not None:
            if not isinstance(result.output_files, list):
                raise ExportProcessingHistoryRecorderError(
                    "Result output_files must be a list."
                )

            seen_output_file_ids = set()

            for output_file in result.output_files:
                if not isinstance(output_file, dict):
                    raise ExportProcessingHistoryRecorderError(
                        "Each output file must be a dictionary."
                    )

                file_id = output_file.get("fileId")

                if not isinstance(file_id, str) or not file_id.strip():
                    raise ExportProcessingHistoryRecorderError(
                        "Output file IDs must be non-empty strings."
                    )

                if file_id in seen_output_file_ids:
                    raise ExportProcessingHistoryRecorderError(
                        "Duplicate output file ID: {}".format(file_id)
                    )

                try:
                    registered_file = get_manifest_file(
                        manifest,
                        file_id
                    )
                except Exception as exc:
                    raise ExportProcessingHistoryRecorderError(
                        "Unable to resolve output file '{}': {}".format(
                            file_id, exc
                        )
                    )

                if registered_file is None:
                    raise ExportProcessingHistoryRecorderError(
                        "Output file is not registered: {}".format(file_id)
                    )

                seen_output_file_ids.add(file_id)
                output_file_ids.append(file_id)

        # Generate a unique processing ID when the caller does not supply one.
        if processing_id is None:
            existing_ids = {
                record.get("processingId")
                for record in processing_history
                if isinstance(record, dict)
            }

            while True:
                candidate_id = "PROC_{}".format(uuid.uuid4().hex)

                if candidate_id not in existing_ids:
                    processing_id = candidate_id
                    break

        if (
            not isinstance(processing_id, str)
            or not processing_id.strip()
        ):
            raise ExportProcessingHistoryRecorderError(
                "Processing ID must be a non-empty string."
            )

        # Reject IDs already used by another processing-history record.
        for existing_record in processing_history:
            if not isinstance(existing_record, dict):
                continue

            if existing_record.get("processingId") == processing_id:
                raise ExportProcessingHistoryRecorderError(
                    "Processing ID already exists: {}".format(processing_id)
                )

        # Generate UTC timestamps when the caller does not supply them.
        if started_at is None:
            started_at = datetime.now(timezone.utc).isoformat()

        if completed_at is None:
            completed_at = datetime.now(timezone.utc).isoformat()

        # Build the record using the established processing-history schema.
        processing_record = {
            "processingId": processing_id,
            "processor": "ExportProcessor",
            "operation": request.operation,
            "status": status,
            "startedAt": started_at,
            "completedAt": completed_at,
            "inputFileIds": validated_input_file_ids,
            "outputFileIds": output_file_ids,
            "parameters": copy.deepcopy(request.parameters)
        }

        # Validate the candidate record against the shared processing schema.
        candidate_manifest = copy.deepcopy(manifest)
        candidate_manifest["production"]["processingHistory"].append(
            copy.deepcopy(processing_record)
        )

        validation_errors = validate_manifest_processing(
            candidate_manifest
        )

        if validation_errors:
            raise ExportProcessingHistoryRecorderError(
                "Invalid processing history record: {}".format(
                    "; ".join(validation_errors)
                )
            )

        # Append only after the candidate record has passed validation.
        processing_history.append(copy.deepcopy(processing_record))

        return copy.deepcopy(processing_record)
