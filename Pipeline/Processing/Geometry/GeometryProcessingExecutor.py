from copy import deepcopy
from datetime import datetime, timezone

from Pipeline.Core.ManifestFileManager import (
    register_manifest_file,
)

from Pipeline.Processing.Geometry.GeometryProcessingHistoryRecorder import (
    GeometryProcessingHistoryError,
    GeometryProcessingHistoryRecorder,
)


class GeometryProcessingExecutionError(Exception):
    """Raised when geometry execution or its manifest integration fails."""


class GeometryProcessingExecutor:
    """Coordinate geometry processing, file registration, and history."""

    def __init__(self, processor, history_recorder=None):
        # Ensure the supplied processor exposes the common process interface.
        if (
            processor is None
            or not callable(getattr(processor, "process", None))
        ):
            raise ValueError(
                "A geometry processor with a callable process method is required."
            )

        self.processor = processor

        # Reuse the common history recorder unless one is supplied.
        if history_recorder is None:
            history_recorder = GeometryProcessingHistoryRecorder()

        if not isinstance(
            history_recorder,
            GeometryProcessingHistoryRecorder,
        ):
            raise ValueError(
                "history_recorder must be a GeometryProcessingHistoryRecorder."
            )

        self.history_recorder = history_recorder

    @staticmethod
    def _get_timestamp():
        """Return the current UTC timestamp in ISO 8601 format."""

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _get_registered_file_ids(manifest):
        """Collect existing registered file identifiers."""

        files = manifest.get("files")

        if not isinstance(files, list):
            raise GeometryProcessingExecutionError(
                "Manifest files must be a list."
            )

        registered_file_ids = set()

        for record in files:
            if not isinstance(record, dict):
                continue

            file_id = record.get("fileId")

            if isinstance(file_id, str) and file_id.strip():
                registered_file_ids.add(file_id)

        return registered_file_ids

    @staticmethod
    def _validate_output_file_records(
        output_file_ids,
        output_file_records,
        registered_file_ids,
    ):
        """Validate output file records before registering any of them."""

        if not isinstance(output_file_ids, list):
            raise GeometryProcessingExecutionError(
                "Processing result output_file_ids must be a list."
            )

        if not isinstance(output_file_records, list):
            raise GeometryProcessingExecutionError(
                "output_file_records must be a list."
            )

        # Validate output identifiers and reject duplicates.
        output_ids = set()

        for index, file_id in enumerate(output_file_ids):
            if not isinstance(file_id, str) or not file_id.strip():
                raise GeometryProcessingExecutionError(
                    "Processing result output_file_ids["
                    + str(index)
                    + "] must be a non-empty string."
                )

            if file_id in output_ids:
                raise GeometryProcessingExecutionError(
                    "Processing result contains duplicate output file ID: "
                    + file_id
                )

            output_ids.add(file_id)

        # Only output files that are not already registered need new records.
        expected_new_ids = output_ids - registered_file_ids
        supplied_ids = set()

        for index, record in enumerate(output_file_records):
            # Ensure each supplied file record has the expected structure.
            if not isinstance(record, dict):
                raise GeometryProcessingExecutionError(
                    "output_file_records["
                    + str(index)
                    + "] must be an object."
                )

            # Validate the required file registry fields.
            for field in ("fileId", "role", "path", "format"):
                value = record.get(field)

                if not isinstance(value, str) or not value.strip():
                    raise GeometryProcessingExecutionError(
                        "output_file_records["
                        + str(index)
                        + "]."
                        + field
                        + " must be a non-empty string."
                    )

            file_id = record["fileId"]

            # Reject duplicate records within the supplied batch.
            if file_id in supplied_ids:
                raise GeometryProcessingExecutionError(
                    "Duplicate output file record ID: " + file_id
                )

            supplied_ids.add(file_id)

            # Prevent registration of files not reported by the operation.
            if file_id not in output_ids:
                raise GeometryProcessingExecutionError(
                    "Output file record is not referenced by the result: "
                    + file_id
                )

            # Existing file IDs must not be registered a second time.
            if file_id in registered_file_ids:
                raise GeometryProcessingExecutionError(
                    "Output file is already registered: " + file_id
                )

        # Every new output reference must have a corresponding file record.
        if supplied_ids != expected_new_ids:
            missing_ids = sorted(expected_new_ids - supplied_ids)

            raise GeometryProcessingExecutionError(
                "Missing output file records for: "
                + ", ".join(missing_ids)
            )

    def _register_output_files(
        self,
        manifest,
        result,
        output_file_records,
    ):
        """Register generated output files on the supplied manifest."""

        # Resolve existing file IDs before preparing the registration batch.
        registered_file_ids = self._get_registered_file_ids(manifest)

        # Validate the complete batch before making any registry changes.
        self._validate_output_file_records(
            result.output_file_ids,
            output_file_records,
            registered_file_ids,
        )

        # Register each validated output file through the common file manager.
        for file_record in output_file_records:
            register_manifest_file(
                manifest,
                file_record,
            )

    @staticmethod
    def _commit_manifest_changes(original_manifest, staged_manifest):
        """Commit the staged file registry and processing history."""

        # Replace only the sections modified by this execution.
        original_manifest["files"] = staged_manifest["files"]

        original_manifest["production"]["processingHistory"] = (
            staged_manifest["production"]["processingHistory"]
        )

    def _record_failed_execution(
        self,
        manifest,
        request,
        started_at,
        completed_at,
        processing_id,
    ):
        """Append a failure record without output references."""

        return self.history_recorder.record(
            manifest,
            request,
            status="Failed",
            started_at=started_at,
            completed_at=completed_at,
            processing_id=processing_id,
        )

    def process(
        self,
        manifest,
        request,
        output_file_records=None,
        processing_id=None,
    ):
        """Execute a geometry operation and integrate its manifest history."""

        # Validate the basic manifest container before starting execution.
        if not isinstance(manifest, dict):
            raise GeometryProcessingExecutionError(
                "Manifest must be an object."
            )

        if output_file_records is None:
            output_file_records = []

        if not isinstance(output_file_records, list):
            raise GeometryProcessingExecutionError(
                "output_file_records must be a list."
            )

        # Capture the execution start time.
        started_at = self._get_timestamp()

        # Dispatch the geometry operation through the existing processor.
        try:
            result = self.processor.process(
                manifest,
                request,
            )
        except Exception as processing_error:
            # Preserve failed execution history before propagating the error.
            completed_at = self._get_timestamp()

            try:
                self._record_failed_execution(
                    manifest,
                    request,
                    started_at,
                    completed_at,
                    processing_id,
                )
            except Exception as history_error:
                raise GeometryProcessingExecutionError(
                    "Geometry processing failed and its failure history "
                    "could not be recorded: "
                    + str(history_error)
                ) from processing_error

            # Preserve the original processor exception.
            raise

        # Capture completion after the processing handler returns.
        completed_at = self._get_timestamp()

        # Stage file registration and history changes on a private copy.
        staged_manifest = deepcopy(manifest)

        try:
            # Register all generated output files before recording references.
            self._register_output_files(
                staged_manifest,
                result,
                output_file_records,
            )

            # Append the processing record using the existing manifest schema.
            self.history_recorder.record(
                staged_manifest,
                request,
                result=result,
                started_at=started_at,
                completed_at=completed_at,
                processing_id=processing_id,
            )

        except Exception as integration_error:
            # Record the failed integration on the original manifest.
            # The staged file registrations are discarded.
            try:
                self._record_failed_execution(
                    manifest,
                    request,
                    started_at,
                    completed_at,
                    processing_id,
                )
            except Exception as history_error:
                raise GeometryProcessingExecutionError(
                    "Geometry processing completed, but manifest integration "
                    "failed and failure history could not be recorded: "
                    + str(history_error)
                ) from integration_error

            raise GeometryProcessingExecutionError(
                "Geometry processing completed, but manifest integration "
                "failed: "
                + str(integration_error)
            ) from integration_error

        # Commit both registry and history changes after successful validation.
        self._commit_manifest_changes(
            manifest,
            staged_manifest,
        )

        return result