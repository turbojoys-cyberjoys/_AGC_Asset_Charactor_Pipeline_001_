
from copy import deepcopy
from datetime import datetime, timezone

from Pipeline.Core.ManifestFileManager import register_manifest_file
from Pipeline.Processing.Rigging.RiggingProcessingHistoryRecorder import (
    RiggingProcessingHistoryError,
    RiggingProcessingHistoryRecorder,
)


class RiggingProcessingExecutionError(Exception):
    """Raised when rigging processing execution or integration fails."""


class RiggingProcessingExecutor:
    """Coordinates rigging processing and manifest integration."""

    def __init__(self, processor, history_recorder=None):
        # Keep the processor independent from the manifest integration layer.
        if processor is None:
            raise ValueError("A rigging processor is required.")

        self.processor = processor
        self.history_recorder = (
            history_recorder
            if history_recorder is not None
            else RiggingProcessingHistoryRecorder()
        )

    def process(
        self,
        manifest,
        request,
        output_file_records=None,
        processing_id=None,
    ):
        # Validate the top-level inputs before starting the operation.
        if not isinstance(manifest, dict):
            raise RiggingProcessingExecutionError(
                "Manifest must be a dictionary."
            )

        if request is None:
            raise RiggingProcessingExecutionError(
                "A rigging processing request is required."
            )

        if output_file_records is None:
            output_file_records = []

        if not isinstance(output_file_records, list):
            raise RiggingProcessingExecutionError(
                "output_file_records must be a list."
            )

        if any(not isinstance(record, dict) for record in output_file_records):
            raise RiggingProcessingExecutionError(
                "Every output file record must be a dictionary."
            )

        # Capture the operation start time before invoking the processor.
        started_at = datetime.now(timezone.utc).isoformat()

        # Work on a staged manifest so integration changes remain atomic.
        staged_manifest = deepcopy(manifest)

        try:
            result = self.processor.process(staged_manifest, request)
        except Exception:
            # Preserve a failed processing record on the original manifest.
            completed_at = datetime.now(timezone.utc).isoformat()

            try:
                self.history_recorder.record(
                    manifest=manifest,
                    request=request,
                    result=None,
                    status="Failed",
                    started_at=started_at,
                    completed_at=completed_at,
                    processing_id=processing_id,
                )
            except Exception as history_error:
                raise RiggingProcessingExecutionError(
                    "Rigging processing failed and its failure history "
                    "could not be recorded: {}".format(history_error)
                ) from history_error

            raise

        # Validate the processor result before integrating any output files.
        if result is None:
            raise RiggingProcessingExecutionError(
                "Rigging processor returned no result."
            )

        result_status = getattr(result, "status", None)

        if result_status not in ("Completed", "Failed", "Skipped"):
            raise RiggingProcessingExecutionError(
                "Rigging processor returned an invalid status."
            )

        result_output_ids = getattr(result, "output_file_ids", None)

        if not isinstance(result_output_ids, list):
            raise RiggingProcessingExecutionError(
                "Rigging result output_file_ids must be a list."
            )

        # Register output files only for completed operations.
        try:
            if result_status == "Completed":
                supplied_output_ids = [
                    record.get("fileId")
                    for record in output_file_records
                ]

                if len(supplied_output_ids) != len(set(supplied_output_ids)):
                    raise RiggingProcessingExecutionError(
                        "Output file records contain duplicate file IDs."
                    )

                for file_record in output_file_records:
                    register_manifest_file(
                        staged_manifest,
                        file_record,
                    )

                # Ensure every declared output is registered in the staged manifest.
                files = staged_manifest.get("files")

                if not isinstance(files, list):
                    raise RiggingProcessingExecutionError(
                        "Manifest files registry must be a list."
                    )

                registered_file_ids = {
                    record.get("fileId")
                    for record in files
                    if isinstance(record, dict)
                }

                for file_id in result_output_ids:
                    if file_id not in registered_file_ids:
                        raise RiggingProcessingExecutionError(
                            "Output file '{}' is not registered.".format(
                                file_id
                            )
                        )

            elif result_output_ids:
                raise RiggingProcessingExecutionError(
                    "Failed or skipped operations must not declare output files."
                )

            # Record the operation in the staged manifest.
            completed_at = datetime.now(timezone.utc).isoformat()

            self.history_recorder.record(
                manifest=staged_manifest,
                request=request,
                result=result,
                started_at=started_at,
                completed_at=completed_at,
                processing_id=processing_id,
            )

        except Exception as integration_error:
            # Do not commit partially integrated files or history.
            completed_at = datetime.now(timezone.utc).isoformat()

            try:
                self.history_recorder.record(
                    manifest=manifest,
                    request=request,
                    result=None,
                    status="Failed",
                    started_at=started_at,
                    completed_at=completed_at,
                    processing_id=processing_id,
                )
            except Exception as history_error:
                raise RiggingProcessingExecutionError(
                    "Rigging integration failed and its failure history "
                    "could not be recorded: {}".format(history_error)
                ) from integration_error

            if isinstance(
                integration_error,
                RiggingProcessingExecutionError,
            ):
                raise

            if isinstance(
                integration_error,
                RiggingProcessingHistoryError,
            ):
                raise RiggingProcessingExecutionError(
                    "Rigging processing history integration failed: {}".format(
                        integration_error
                    )
                ) from integration_error

            raise RiggingProcessingExecutionError(
                "Rigging processing integration failed: {}".format(
                    integration_error
                )
            ) from integration_error

        # Commit only the two sections owned by this executor.
        manifest["files"] = deepcopy(staged_manifest["files"])
        manifest["production"]["processingHistory"] = deepcopy(
            staged_manifest["production"]["processingHistory"]
        )

        return result
