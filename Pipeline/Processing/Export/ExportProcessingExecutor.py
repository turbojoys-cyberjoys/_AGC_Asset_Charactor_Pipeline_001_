
"""Coordinates export processing, output registration, and history recording."""

import copy

from datetime import datetime, timezone

from Pipeline.Core.ManifestFileManager import (
    register_manifest_file
)
from Pipeline.Processing.Export.ExportProcessingHistoryRecorder import (
    ExportProcessingHistoryRecorder,
    ExportProcessingHistoryRecorderError
)
from Pipeline.Processing.Export.ExportProcessingResult import (
    ExportProcessingResult
)


class ExportProcessingExecutorError(Exception):
    """Raised when export processing integration fails."""


class ExportProcessingExecutor:
    """Executes export operations and commits their manifest changes."""

    def __init__(self, processor, history_recorder=None):
        # Validate the processor dependency before storing it.
        if processor is None or not callable(
            getattr(processor, "process", None)
        ):
            raise ValueError(
                "Processor must provide a callable process method."
            )

        # Use the standard recorder unless a caller supplies one.
        if history_recorder is None:
            history_recorder = ExportProcessingHistoryRecorder()

        if not callable(getattr(history_recorder, "record", None)):
            raise ValueError(
                "History recorder must provide a callable record method."
            )

        self.processor = processor
        self.history_recorder = history_recorder

    def process(
        self,
        manifest,
        request,
        output_file_records=None,
        input_file_ids=None,
        processing_id=None
    ):
        # Validate the manifest before beginning an operation.
        if not isinstance(manifest, dict):
            raise ExportProcessingExecutorError(
                "Manifest must be a dictionary."
            )

        # Normalize optional file collections without modifying caller data.
        if output_file_records is None:
            output_file_records = []

        if not isinstance(output_file_records, list):
            raise ExportProcessingExecutorError(
                "Output file records must be a list."
            )

        if input_file_ids is None:
            input_file_ids = []

        if not isinstance(input_file_ids, list):
            raise ExportProcessingExecutorError(
                "Input file IDs must be a list."
            )

        # Capture the operation start time before invoking the processor.
        started_at = datetime.now(timezone.utc).isoformat()

        try:
            # Execute the operation without allowing the processor to commit
            # manifest changes.
            result = self.processor.process(manifest, request)

            if not isinstance(result, ExportProcessingResult):
                raise ExportProcessingExecutorError(
                    "Processor must return ExportProcessingResult."
                )

            # Record unsuccessful and skipped operations without registering
            # output files.
            if result.status in ("Failed", "Skipped"):
                self.history_recorder.record(
                    manifest=manifest,
                    request=request,
                    result=None,
                    status=result.status,
                    input_file_ids=input_file_ids,
                    started_at=started_at,
                    completed_at=datetime.now(
                        timezone.utc
                    ).isoformat(),
                    processing_id=processing_id
                )

                return result

            if result.status != "Completed":
                raise ExportProcessingExecutorError(
                    "Unsupported export processing status: {}".format(
                        result.status
                    )
                )

            # Verify the processor's output collection before registration.
            if not isinstance(result.output_files, list):
                raise ExportProcessingExecutorError(
                    "Result output_files must be a list."
                )

            # Require one registry record for every reported output file.
            self._validate_output_file_records(
                result.output_files,
                output_file_records
            )

            # Stage all changes so incomplete integration cannot modify
            # the original manifest's file or processing-history registries.
            staged_manifest = copy.deepcopy(manifest)

            # Register each output file in the staged manifest.
            for file_record in output_file_records:
                try:
                    register_manifest_file(
                        staged_manifest,
                        file_record
                    )
                except Exception as exc:
                    raise ExportProcessingExecutorError(
                        "Unable to register output file: {}".format(exc)
                    )

            # Record the completed operation after all outputs are registered.
            self.history_recorder.record(
                manifest=staged_manifest,
                request=request,
                result=result,
                status="Completed",
                input_file_ids=input_file_ids,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc).isoformat(),
                processing_id=processing_id
            )

            # Commit the file registry and processing history together.
            manifest["files"] = staged_manifest["files"]
            manifest["production"]["processingHistory"] = (
                staged_manifest["production"]["processingHistory"]
            )

            return result

        except Exception:
            # Preserve the failed attempt in the original manifest where
            # the existing manifest and request permit a valid history entry.
            self._record_failure(
                manifest=manifest,
                request=request,
                input_file_ids=input_file_ids,
                started_at=started_at,
                processing_id=processing_id
            )

            raise

    @staticmethod
    def _validate_output_file_records(
        result_output_files,
        output_file_records
    ):
        # Validate the collection types before comparing output identities.
        if not isinstance(result_output_files, list):
            raise ExportProcessingExecutorError(
                "Result output_files must be a list."
            )

        if not isinstance(output_file_records, list):
            raise ExportProcessingExecutorError(
                "Output file records must be a list."
            )

        # Build a lookup of the files reported by the export handler.
        reported_files = {}

        for output_file in result_output_files:
            if not isinstance(output_file, dict):
                raise ExportProcessingExecutorError(
                    "Each reported output file must be a dictionary."
                )

            file_id = output_file.get("fileId")
            path = output_file.get("path")

            if not isinstance(file_id, str) or not file_id.strip():
                raise ExportProcessingExecutorError(
                    "Reported output file IDs must be non-empty strings."
                )

            if file_id in reported_files:
                raise ExportProcessingExecutorError(
                    "Duplicate reported output file ID: {}".format(file_id)
                )

            if not isinstance(path, str) or not path.strip():
                raise ExportProcessingExecutorError(
                    "Reported output file paths must be non-empty strings."
                )

            reported_files[file_id] = path

        # Build a lookup of the complete manifest file records.
        registered_records = {}

        for file_record in output_file_records:
            if not isinstance(file_record, dict):
                raise ExportProcessingExecutorError(
                    "Each output file record must be a dictionary."
                )

            file_id = file_record.get("fileId")
            path = file_record.get("path")

            if not isinstance(file_id, str) or not file_id.strip():
                raise ExportProcessingExecutorError(
                    "Output file record IDs must be non-empty strings."
                )

            if file_id in registered_records:
                raise ExportProcessingExecutorError(
                    "Duplicate output file record ID: {}".format(file_id)
                )

            if not isinstance(path, str) or not path.strip():
                raise ExportProcessingExecutorError(
                    "Output file record paths must be non-empty strings."
                )

            registered_records[file_id] = path

        # Require exact identity and path agreement between both collections.
        if set(reported_files) != set(registered_records):
            raise ExportProcessingExecutorError(
                "Reported output files do not match output file records."
            )

        for file_id, reported_path in reported_files.items():
            if registered_records[file_id] != reported_path:
                raise ExportProcessingExecutorError(
                    "Output path mismatch for file '{}': {}".format(
                        file_id, file_id
                    )
                )

    def _record_failure(
        self,
        manifest,
        request,
        input_file_ids,
        started_at,
        processing_id
    ):
        # Attempt to record failure without masking the original exception.
        try:
            self.history_recorder.record(
                manifest=manifest,
                request=request,
                result=None,
                status="Failed",
                input_file_ids=input_file_ids,
                started_at=started_at,
                completed_at=datetime.now(timezone.utc).isoformat(),
                processing_id=processing_id
            )
        except Exception:
            pass
