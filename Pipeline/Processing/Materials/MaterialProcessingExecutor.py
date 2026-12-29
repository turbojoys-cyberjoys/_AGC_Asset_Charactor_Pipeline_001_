"""Coordinate material processing, file registration, and history."""

from copy import deepcopy
from datetime import datetime, timezone

from Pipeline.Core.ManifestFileManager import (
    register_manifest_file,
)

from Pipeline.Processing.Materials.MaterialProcessingHistoryRecorder import (
    MaterialProcessingHistoryError,
    MaterialProcessingHistoryRecorder,
)


class MaterialProcessingExecutionError(Exception):
    """Raised when material execution or manifest integration fails."""


class MaterialProcessingExecutor:
    """Execute material operations and integrate their manifest records."""

    def __init__(self, processor, history_recorder=None):
        # Ensure the supplied processor exposes the common process interface.
        if (
            processor is None
            or not callable(getattr(processor, "process", None))
        ):
            raise ValueError(
                "A material processor with a callable process method is required."
            )

        self.processor = processor

        # Reuse the standard history recorder unless one is supplied.
        if history_recorder is None:
            history_recorder = MaterialProcessingHistoryRecorder()

        if not isinstance(
            history_recorder,
            MaterialProcessingHistoryRecorder,
        ):
            raise ValueError(
                "history_recorder must be a MaterialProcessingHistoryRecorder."
            )

        self.history_recorder = history_recorder

    @staticmethod
    def _get_timestamp():
        """Return the current UTC timestamp."""

        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _get_registered_file_ids(manifest):
        """Collect registered file identifiers."""

        files = manifest.get("files")

        if not isinstance(files, list):
            raise MaterialProcessingExecutionError(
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
    def _validate_input_file_ids(input_file_ids, registered_file_ids):
        """Validate caller-supplied input file references."""

        if not isinstance(input_file_ids, list):
            raise MaterialProcessingExecutionError(
                "input_file_ids must be a list."
            )

        seen_ids = set()

        for index, file_id in enumerate(input_file_ids):
            if not isinstance(file_id, str) or not file_id.strip():
                raise MaterialProcessingExecutionError(
                    "input_file_ids[{}] must be a non-empty string."
                    .format(index)
                )

            if file_id in seen_ids:
                raise MaterialProcessingExecutionError(
                    "Duplicate input file ID: " + file_id
                )

            seen_ids.add(file_id)

            if file_id not in registered_file_ids:
                raise MaterialProcessingExecutionError(
                    "Input file ID is not registered: " + file_id
                )

    @staticmethod
    def _validate_output_file_records(
        output_file_ids,
        output_file_records,
        registered_file_ids,
    ):
        """Validate the complete output file registration batch."""

        if not isinstance(output_file_ids, list):
            raise MaterialProcessingExecutionError(
                "Processing result output_file_ids must be a list."
            )

        if not isinstance(output_file_records, list):
            raise MaterialProcessingExecutionError(
                "output_file_records must be a list."
            )

        # Validate output IDs and reject duplicate references.
        output_ids = set()

        for index, file_id in enumerate(output_file_ids):
            if not isinstance(file_id, str) or not file_id.strip():
                raise MaterialProcessingExecutionError(
                    "Processing result output_file_ids[{}] "
                    "must be a non-empty string.".format(index)
                )

            if file_id in output_ids:
                raise MaterialProcessingExecutionError(
                    "Duplicate output file ID: " + file_id
                )

            output_ids.add(file_id)

        expected_new_ids = output_ids - registered_file_ids
        supplied_ids = set()

        # Validate every supplied output file record before registration.
        for index, record in enumerate(output_file_records):
            if not isinstance(record, dict):
                raise MaterialProcessingExecutionError(
                    "output_file_records[{}] must be an object."
                    .format(index)
                )

            for field in ("fileId", "role", "path", "format"):
                value = record.get(field)

                if not isinstance(value, str) or not value.strip():
                    raise MaterialProcessingExecutionError(
                        "output_file_records[{}].{} "
                        "must be a non-empty string."
                        .format(index, field)
                    )

            file_id = record["fileId"]

            if file_id in supplied_ids:
                raise MaterialProcessingExecutionError(
                    "Duplicate output file record ID: " + file_id
                )

            supplied_ids.add(file_id)

            if file_id not in output_ids:
                raise MaterialProcessingExecutionError(
                    "Output file record is not referenced by the result: "
                    + file_id
                )

            if file_id in registered_file_ids:
                raise MaterialProcessingExecutionError(
                    "Output file is already registered: " + file_id
                )

        # Ensure every newly referenced output has a matching file record.
        if supplied_ids != expected_new_ids:
            missing_ids = sorted(expected_new_ids - supplied_ids)

            raise MaterialProcessingExecutionError(
                "Missing output file records for: "
                + ", ".join(missing_ids)
            )

    def _register_output_files(
        self,
        manifest,
        result,
        output_file_records,
    ):
        """Register all generated output files."""

        registered_file_ids = self._get_registered_file_ids(manifest)

        # Validate the complete output batch before modifying the registry.
        self._validate_output_file_records(
            result.output_file_ids,
            output_file_records,
            registered_file_ids,
        )

        # Use the existing file manager for consistent registry behavior.
        for file_record in output_file_records:
            register_manifest_file(
                manifest,
                file_record,
            )

    @staticmethod
    def _commit_manifest_changes(original_manifest, staged_manifest):
        """Commit only the sections modified by material execution."""

        original_manifest["files"] = staged_manifest["files"]

        original_manifest["production"]["processingHistory"] = (
            staged_manifest["production"]["processingHistory"]
        )

    def _record_failed_execution(
        self,
        manifest,
        request,
        input_file_ids,
        started_at,
        completed_at,
        processing_id,
    ):
        """Append a failed processing record without output references."""

        return self.history_recorder.record(
            manifest,
            request,
            status="Failed",
            input_file_ids=input_file_ids,
            started_at=started_at,
            completed_at=completed_at,
            processing_id=processing_id,
        )

    def process(
        self,
        manifest,
        request,
        input_file_ids=None,
        output_file_records=None,
        processing_id=None,
    ):
        """Execute a material operation and integrate its manifest history."""

        # Validate the top-level containers before starting execution.
        if not isinstance(manifest, dict):
            raise MaterialProcessingExecutionError(
                "Manifest must be an object."
            )

        if input_file_ids is None:
            input_file_ids = []

        if output_file_records is None:
            output_file_records = []

        if not isinstance(input_file_ids, list):
            raise MaterialProcessingExecutionError(
                "input_file_ids must be a list."
            )

        if not isinstance(output_file_records, list):
            raise MaterialProcessingExecutionError(
                "output_file_records must be a list."
            )

        # Ensure input references are valid before invoking the handler.
        registered_file_ids = self._get_registered_file_ids(manifest)

        self._validate_input_file_ids(
            input_file_ids,
            registered_file_ids,
        )

        # Preserve an isolated copy of the input references for history.
        input_file_ids = list(input_file_ids)

        started_at = self._get_timestamp()

        # Execute the operation through the existing material processor.
        try:
            result = self.processor.process(
                manifest,
                request,
            )
        except Exception as processing_error:
            completed_at = self._get_timestamp()

            try:
                # Record the failed attempt before propagating the error.
                self._record_failed_execution(
                    manifest,
                    request,
                    input_file_ids,
                    started_at,
                    completed_at,
                    processing_id,
                )
            except Exception as history_error:
                raise MaterialProcessingExecutionError(
                    "Material processing failed and its failure history "
                    "could not be recorded: "
                    + str(history_error)
                ) from processing_error

            raise

        completed_at = self._get_timestamp()

        # Stage registry and history changes on a private manifest copy.
        staged_manifest = deepcopy(manifest)

        try:
            # Register output files before recording their references.
            self._register_output_files(
                staged_manifest,
                result,
                output_file_records,
            )

            # Append the validated processing record to the staged manifest.
            self.history_recorder.record(
                staged_manifest,
                request,
                result=result,
                input_file_ids=input_file_ids,
                started_at=started_at,
                completed_at=completed_at,
                processing_id=processing_id,
            )

        except Exception as integration_error:
            try:
                # Discard staged output registrations and record the failure.
                self._record_failed_execution(
                    manifest,
                    request,
                    input_file_ids,
                    started_at,
                    completed_at,
                    processing_id,
                )
            except Exception as history_error:
                raise MaterialProcessingExecutionError(
                    "Material processing completed, but manifest integration "
                    "failed and failure history could not be recorded: "
                    + str(history_error)
                ) from integration_error

            raise MaterialProcessingExecutionError(
                "Material processing completed, but manifest integration "
                "failed: "
                + str(integration_error)
            ) from integration_error

        # Commit the registry and history together after validation succeeds.
        self._commit_manifest_changes(
            manifest,
            staged_manifest,
        )

        return result