
"""Coordinate UV processing and manifest integration."""

from copy import deepcopy
from datetime import datetime, timezone

from Pipeline.Core.ManifestFileManager import (
    get_manifest_file,
    register_manifest_file,
)
from Pipeline.Processing.UV.UVProcessingHistoryRecorder import (
    UVProcessingHistoryRecorder,
)


class UVProcessingExecutionError(Exception):
    """Raised when UV processing results cannot be integrated."""


class UVProcessingExecutor:
    """Execute UV operations and integrate their results into a manifest."""

    def __init__(self, processor, history_recorder=None):
        # Require a processor exposing the common process interface.
        if not callable(getattr(processor, "process", None)):
            raise ValueError(
                "processor must expose a callable process method."
            )

        self.processor = processor

        # Use the standard recorder unless the caller supplies one.
        if history_recorder is None:
            history_recorder = UVProcessingHistoryRecorder()

        if not callable(getattr(history_recorder, "record", None)):
            raise ValueError(
                "history_recorder must expose a callable record method."
            )

        self.history_recorder = history_recorder

    @staticmethod
    def _utc_now():
        """Return the current UTC time as an ISO timestamp."""

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate_output_file_records(
        manifest,
        output_file_ids,
        output_file_records,
    ):
        """Validate and register files produced by the UV operation."""

        if output_file_records is None:
            output_file_records = []

        if not isinstance(output_file_records, list):
            raise UVProcessingExecutionError(
                "output_file_records must be a list."
            )

        records_by_id = {}

        # Validate record containers and identify duplicate file IDs.
        for index, file_record in enumerate(output_file_records):
            if not isinstance(file_record, dict):
                raise UVProcessingExecutionError(
                    "output_file_records[{}] must be an object."
                    .format(index)
                )

            file_id = file_record.get("fileId")

            if not isinstance(file_id, str) or not file_id.strip():
                raise UVProcessingExecutionError(
                    "output_file_records[{}].fileId "
                    "must be a non-empty string.".format(index)
                )

            if file_id in records_by_id:
                raise UVProcessingExecutionError(
                    "Duplicate output file record for ID '{}'."
                    .format(file_id)
                )

            records_by_id[file_id] = file_record

        # Ensure every result output ID is unique and correctly registered.
        if not isinstance(output_file_ids, list):
            raise UVProcessingExecutionError(
                "Processing result output_file_ids must be a list."
            )

        seen_output_ids = set()

        for file_id in output_file_ids:
            if not isinstance(file_id, str) or not file_id.strip():
                raise UVProcessingExecutionError(
                    "Processing result contains an invalid output file ID."
                )

            if file_id in seen_output_ids:
                raise UVProcessingExecutionError(
                    "Processing result contains duplicate output file ID '{}'."
                    .format(file_id)
                )

            seen_output_ids.add(file_id)

            existing_file = get_manifest_file(manifest, file_id)
            supplied_record = records_by_id.get(file_id)

            if existing_file is not None:
                if supplied_record is not None:
                    raise UVProcessingExecutionError(
                        "Output file '{}' is already registered; "
                        "do not supply another file record."
                        .format(file_id)
                    )
                continue

            if supplied_record is None:
                raise UVProcessingExecutionError(
                    "No file record was supplied for new output file '{}'."
                    .format(file_id)
                )

            # Register the new output through the central file manager.
            try:
                register_manifest_file(
                    manifest,
                    supplied_record,
                )
            except Exception as error:
                raise UVProcessingExecutionError(
                    "Could not register output file '{}': {}"
                    .format(file_id, error)
                ) from error

        # Reject records that do not correspond to a result output.
        unexpected_ids = set(records_by_id) - seen_output_ids

        if unexpected_ids:
            raise UVProcessingExecutionError(
                "Output file records contain IDs not returned by "
                "the processing result: {}."
                .format(", ".join(sorted(unexpected_ids)))
            )

    @staticmethod
    def _commit_manifest_changes(manifest, staged_manifest):
        """Commit only the file registry and processing history."""

        if not isinstance(manifest.get("files"), list):
            raise UVProcessingExecutionError(
                "Original manifest files must be a list."
            )

        production = manifest.get("production")

        if not isinstance(production, dict):
            raise UVProcessingExecutionError(
                "Original manifest production must be an object."
            )

        staged_production = staged_manifest.get("production")

        if not isinstance(staged_production, dict):
            raise UVProcessingExecutionError(
                "Staged manifest production must be an object."
            )

        staged_history = staged_production.get("processingHistory")

        if not isinstance(staged_history, list):
            raise UVProcessingExecutionError(
                "Staged processingHistory must be a list."
            )

        staged_files = staged_manifest.get("files")

        if not isinstance(staged_files, list):
            raise UVProcessingExecutionError(
                "Staged manifest files must be a list."
            )

        # Replace only the two sections owned by this integration workflow.
        manifest["files"] = deepcopy(staged_files)
        production["processingHistory"] = deepcopy(staged_history)

    def _record_failure(
        self,
        manifest,
        request,
        started_at,
        processing_id,
    ):
        """Retain a failed processing record on the original manifest."""

        self.history_recorder.record(
            manifest,
            request,
            result=None,
            status="Failed",
            started_at=started_at,
            completed_at=self._utc_now(),
            processing_id=processing_id,
        )

    def process(
        self,
        manifest,
        request,
        output_file_records=None,
        processing_id=None,
    ):
        """Execute one UV operation and integrate its result."""

        # Validate the top-level manifest before creating a staged copy.
        if not isinstance(manifest, dict):
            raise UVProcessingExecutionError(
                "manifest must be an object."
            )

        started_at = self._utc_now()

        # Isolate processing and integration changes from the original.
        staged_manifest = deepcopy(manifest)

        try:
            # Run the common UV processor against the staged manifest.
            result = self.processor.process(
                staged_manifest,
                request,
            )
        except Exception:
            # Keep the original processing exception as the reported failure.
            try:
                self._record_failure(
                    manifest,
                    request,
                    started_at,
                    processing_id,
                )
            except Exception:
                pass

            raise

        try:
            # Register new output files before recording their references.
            self._validate_output_file_records(
                staged_manifest,
                result.output_file_ids,
                output_file_records,
            )

            # Record the operation only after all output files are available.
            self.history_recorder.record(
                staged_manifest,
                request,
                result=result,
                started_at=started_at,
                completed_at=self._utc_now(),
                processing_id=processing_id,
            )

            # Commit only after file registration and history validation pass.
            self._commit_manifest_changes(
                manifest,
                staged_manifest,
            )

        except Exception as error:
            # Discard staged changes and retain failure history on the original.
            try:
                self._record_failure(
                    manifest,
                    request,
                    started_at,
                    processing_id,
                )
            except Exception:
                pass

            if isinstance(error, UVProcessingExecutionError):
                raise

            raise UVProcessingExecutionError(
                "Could not integrate UV processing result: {}"
                .format(error)
            ) from error

        return result
