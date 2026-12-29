"""Execute animation processing with atomic manifest integration."""

from copy import deepcopy

from Pipeline.Core.ManifestFileManager import register_manifest_file
from Pipeline.Processing.Animation.AnimationProcessingHistoryRecorder import (
    AnimationProcessingHistoryError,
    AnimationProcessingHistoryRecorder,
)


class AnimationProcessingExecutionError(Exception):
    """Raised when animation processing cannot be integrated into the manifest."""


class AnimationProcessingExecutor:
    """Coordinate animation processing, output registration, and history recording."""

    VALID_STATUSES = ("Completed", "Failed", "Skipped")

    def __init__(self, processor, history_recorder=None):
        if processor is None:
            raise ValueError("processor is required.")
        self.processor = processor
        self.history_recorder = (
            history_recorder
            if history_recorder is not None
            else AnimationProcessingHistoryRecorder()
        )

    @staticmethod
    def _validate_output_file_records(output_file_records, expected_file_ids):
        # Require a one-to-one mapping between result output IDs and file records.
        if output_file_records is None:
            output_file_records = []
        if not isinstance(output_file_records, list):
            raise AnimationProcessingExecutionError(
                "output_file_records must be a list."
            )

        expected = list(expected_file_ids)
        if len(expected) != len(set(expected)):
            raise AnimationProcessingExecutionError(
                "Result contains duplicate output file IDs."
            )

        seen = set()
        for record in output_file_records:
            if not isinstance(record, dict):
                raise AnimationProcessingExecutionError(
                    "Each output file record must be a dictionary."
                )
            for field in ("fileId", "role", "path", "format"):
                value = record.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise AnimationProcessingExecutionError(
                        "Output file record '{}' must contain a non-empty '{}'.".format(
                            record.get("fileId", "<unknown>"), field
                        )
                    )
            file_id = record["fileId"]
            if file_id in seen:
                raise AnimationProcessingExecutionError(
                    "Duplicate output file record '{}'.".format(file_id)
                )
            seen.add(file_id)

        if seen != set(expected):
            raise AnimationProcessingExecutionError(
                "Output file records must exactly match result.output_file_ids."
            )
        return output_file_records

    def _record_failure(self, manifest, request, processing_id):
        # Preserve failure history on the original manifest after a failed attempt.
        try:
            self.history_recorder.record(
                manifest,
                request,
                result=None,
                status="Failed",
                processing_id=processing_id,
            )
        except Exception:
            # Do not replace the original processing/integration exception.
            pass

    def process(
        self,
        manifest,
        request,
        output_file_records=None,
        processing_id=None,
    ):
        """Run the processor and atomically commit output files plus history."""
        try:
            # Execute the handler without allowing it to mutate the manifest.
            result = self.processor.process(manifest, request)
        except Exception:
            self._record_failure(manifest, request, processing_id)
            raise

        try:
            if result is None:
                raise AnimationProcessingExecutionError(
                    "Animation processor returned no result."
                )

            status = getattr(result, "status", None)
            if status not in self.VALID_STATUSES:
                raise AnimationProcessingExecutionError(
                    "Unsupported processing result status '{}'.".format(status)
                )

            output_file_ids = getattr(result, "output_file_ids", None)
            if not isinstance(output_file_ids, list):
                raise AnimationProcessingExecutionError(
                    "Result output_file_ids must be a list."
                )
            if status in ("Failed", "Skipped") and output_file_ids:
                raise AnimationProcessingExecutionError(
                    "{} results cannot contain output files.".format(status)
                )

            # Work on a staged manifest so partial output registration is never exposed.
            staged_manifest = deepcopy(manifest)
            records = self._validate_output_file_records(
                output_file_records, output_file_ids
            )

            # Register all output files before validating and recording the operation.
            for file_record in records:
                register_manifest_file(staged_manifest, file_record)

            self.history_recorder.record(
                staged_manifest,
                request,
                result=result,
                status=status,
                processing_id=processing_id,
            )

            # Commit only the two sections owned by this executor.
            manifest["files"] = deepcopy(staged_manifest["files"])
            manifest["production"]["processingHistory"] = deepcopy(
                staged_manifest["production"]["processingHistory"]
            )
            return result

        except Exception as exc:
            self._record_failure(manifest, request, processing_id)
            if isinstance(exc, AnimationProcessingExecutionError):
                raise
            raise AnimationProcessingExecutionError(
                "Animation processing integration failed: {}".format(exc)
            ) from exc
