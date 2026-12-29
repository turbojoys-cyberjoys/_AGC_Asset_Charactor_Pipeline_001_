"""Record animation-processing operations in the character manifest."""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from Pipeline.Core.ManifestAnimationManager import get_manifest_animation
from Pipeline.Core.ManifestFileManager import get_manifest_file
from Pipeline.Core.ManifestProcessingValidator import validate_manifest_processing
from Pipeline.Core.ManifestSkeletonManager import get_manifest_skeleton
from Pipeline.Processing.Animation.AnimationProcessingResult import (
    AnimationProcessingResult,
)


class AnimationProcessingHistoryError(Exception):
    """Raised when an animation-processing history record is invalid."""


class AnimationProcessingHistoryRecorder:
    """Validate and append immutable animation-processing history records."""

    VALID_STATUSES = ("Completed", "Failed", "Skipped")

    def __init__(self, processor_name="AnimationProcessor"):
        self.processor_name = processor_name

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate_timestamp(value, field_name):
        # Require an ISO-8601 timestamp with an explicit timezone.
        if not isinstance(value, str) or not value.strip():
            raise AnimationProcessingHistoryError(
                "{} must be a non-empty ISO-8601 timestamp.".format(field_name)
            )
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (TypeError, ValueError):
            raise AnimationProcessingHistoryError(
                "{} must be a valid ISO-8601 timestamp.".format(field_name)
            )
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise AnimationProcessingHistoryError(
                "{} must include a timezone.".format(field_name)
            )
        return parsed

    @staticmethod
    def _require_non_empty_string(value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise AnimationProcessingHistoryError(
                "{} must be a non-empty string.".format(field_name)
            )

    def _resolve_animation_and_skeleton(self, manifest, request):
        # Resolve the animation and its associated skeleton from the manifest.
        try:
            animation = get_manifest_animation(manifest, request.animation_id)
        except Exception as exc:
            raise AnimationProcessingHistoryError(
                "Unable to resolve animation '{}': {}".format(
                    request.animation_id, exc
                )
            )

        if not isinstance(animation, dict):
            raise AnimationProcessingHistoryError(
                "Animation '{}' was not found.".format(request.animation_id)
            )

        skeleton_id = animation.get("skeletonId")
        self._require_non_empty_string(skeleton_id, "animation.skeletonId")

        # Resolve the skeleton so its source file can be included in history.
        try:
            skeleton = get_manifest_skeleton(manifest, skeleton_id)
        except Exception as exc:
            raise AnimationProcessingHistoryError(
                "Unable to resolve skeleton '{}': {}".format(skeleton_id, exc)
            )

        if not isinstance(skeleton, dict):
            raise AnimationProcessingHistoryError(
                "Skeleton '{}' was not found.".format(skeleton_id)
            )

        return animation, skeleton, skeleton_id

    def _resolve_input_file_ids(self, manifest, animation, skeleton):
        # Animation and skeleton source files are the complete known inputs.
        input_file_ids = []
        for source in (animation, skeleton):
            file_id = source.get("sourceFileId")
            self._require_non_empty_string(file_id, "sourceFileId")
            if file_id not in input_file_ids:
                input_file_ids.append(file_id)

        # Every recorded input must already exist in the central file registry.
        for file_id in input_file_ids:
            try:
                file_record = get_manifest_file(manifest, file_id)
            except Exception as exc:
                raise AnimationProcessingHistoryError(
                    "Unable to resolve input file '{}': {}".format(file_id, exc)
                )
            if not isinstance(file_record, dict):
                raise AnimationProcessingHistoryError(
                    "Input file '{}' is not registered.".format(file_id)
                )

        return input_file_ids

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
        """Validate and append one processing record.

        A missing result is permitted only for a failed operation, allowing the
        executor to preserve a failure record when a handler raises an exception.
        """
        try:
            if not isinstance(manifest, dict):
                raise AnimationProcessingHistoryError("manifest must be a dictionary.")
            if request is None:
                raise AnimationProcessingHistoryError("request is required.")

            self._require_non_empty_string(
                getattr(request, "animation_id", None), "request.animation_id"
            )
            self._require_non_empty_string(
                getattr(request, "operation", None), "request.operation"
            )

            parameters = getattr(request, "parameters", {})
            if not isinstance(parameters, dict):
                raise AnimationProcessingHistoryError(
                    "request.parameters must be a dictionary."
                )

            animation, skeleton, skeleton_id = (
                self._resolve_animation_and_skeleton(manifest, request)
            )
            input_file_ids = self._resolve_input_file_ids(
                manifest, animation, skeleton
            )

            # Determine the final status and verify result identity when present.
            final_status = status
            if result is not None:
                if not isinstance(result, AnimationProcessingResult):
                    raise AnimationProcessingHistoryError(
                        "result must be an AnimationProcessingResult."
                    )
                if result.animation_id != request.animation_id:
                    raise AnimationProcessingHistoryError(
                        "Result animationId does not match the request."
                    )
                if result.skeleton_id != skeleton_id:
                    raise AnimationProcessingHistoryError(
                        "Result skeletonId does not match the manifest animation."
                    )
                if result.operation != request.operation:
                    raise AnimationProcessingHistoryError(
                        "Result operation does not match the request."
                    )
                if final_status is None:
                    final_status = result.status
                elif final_status != result.status and final_status != "Failed":
                    raise AnimationProcessingHistoryError(
                        "Explicit status does not match the result status."
                    )
                output_file_ids = deepcopy(result.output_file_ids)
            else:
                output_file_ids = []
                if final_status is None:
                    final_status = "Failed"

            if final_status not in self.VALID_STATUSES:
                raise AnimationProcessingHistoryError(
                    "Unsupported processing status '{}'.".format(final_status)
                )
            if result is None and final_status != "Failed":
                raise AnimationProcessingHistoryError(
                    "A missing result can only be recorded as Failed."
                )
            if final_status in ("Failed", "Skipped") and output_file_ids:
                raise AnimationProcessingHistoryError(
                    "{} processing records cannot contain output files.".format(
                        final_status
                    )
                )
            if not isinstance(output_file_ids, list):
                raise AnimationProcessingHistoryError(
                    "result.output_file_ids must be a list."
                )

            # Validate unique output references and ensure each output is registered.
            seen_outputs = set()
            for file_id in output_file_ids:
                self._require_non_empty_string(file_id, "outputFileIds entry")
                if file_id in seen_outputs:
                    raise AnimationProcessingHistoryError(
                        "Duplicate output file ID '{}'.".format(file_id)
                    )
                seen_outputs.add(file_id)
                try:
                    output_record = get_manifest_file(manifest, file_id)
                except Exception as exc:
                    raise AnimationProcessingHistoryError(
                        "Unable to resolve output file '{}': {}".format(file_id, exc)
                    )
                if not isinstance(output_record, dict):
                    raise AnimationProcessingHistoryError(
                        "Output file '{}' is not registered.".format(file_id)
                    )

            # Generate timestamps and a stable processing identifier when omitted.
            if started_at is None:
                started_at = self._utc_now()
            if completed_at is None:
                completed_at = self._utc_now()
            start_time = self._validate_timestamp(started_at, "startedAt")
            end_time = self._validate_timestamp(completed_at, "completedAt")
            try:
                if end_time < start_time:
                    raise AnimationProcessingHistoryError(
                        "completedAt cannot be earlier than startedAt."
                    )
            except TypeError:
                raise AnimationProcessingHistoryError(
                    "startedAt and completedAt must use compatible timezones."
                )

            if processing_id is None:
                processing_id = "PROC_" + uuid4().hex[:12]
            self._require_non_empty_string(processing_id, "processing_id")

            # Reject IDs already present in the manifest history.
            production = manifest.get("production")
            if not isinstance(production, dict):
                raise AnimationProcessingHistoryError(
                    "manifest.production must be a dictionary."
                )
            history = production.get("processingHistory")
            if not isinstance(history, list):
                raise AnimationProcessingHistoryError(
                    "manifest.production.processingHistory must be a list."
                )
            if any(
                isinstance(item, dict) and item.get("processingId") == processing_id
                for item in history
            ):
                raise AnimationProcessingHistoryError(
                    "Processing ID '{}' already exists.".format(processing_id)
                )

            # Build a detached record so caller-owned parameters cannot mutate history.
            record = {
                "processingId": processing_id,
                "processor": self.processor_name,
                "operation": request.operation,
                "status": final_status,
                "startedAt": started_at,
                "completedAt": completed_at,
                "inputFileIds": input_file_ids,
                "outputFileIds": output_file_ids,
                "parameters": deepcopy(parameters),
            }

            # Validate the proposed record against the shared manifest schema first.
            staged_manifest = deepcopy(manifest)
            staged_manifest["production"]["processingHistory"].append(record)
            errors = validate_manifest_processing(staged_manifest)
            if errors:
                raise AnimationProcessingHistoryError(
                    "Processing history validation failed: {}".format(
                        "; ".join(str(error) for error in errors)
                    )
                )

            # Append only after every validation has succeeded.
            manifest["production"]["processingHistory"].append(record)
            return deepcopy(record)

        except AnimationProcessingHistoryError:
            raise
        except Exception as exc:
            raise AnimationProcessingHistoryError(
                "Unable to record animation processing history: {}".format(exc)
            )
