
from copy import deepcopy

from Pipeline.Core.ManifestAnimationManager import (
    get_manifest_animation,
)
from Pipeline.Core.ManifestFileManager import get_manifest_file
from Pipeline.Core.ManifestSkeletonManager import (
    get_manifest_skeleton,
)
from Pipeline.Processing.Animation.AnimationOperationContract import (
    AnimationOperationContract,
)
from Pipeline.Processing.Animation.AnimationProcessingOutputValidator import (
    validate_animation_processing_output,
)
from Pipeline.Processing.Animation.AnimationProcessingResult import (
    AnimationProcessingResult,
)


class AnimationProcessingError(Exception):
    """Raised when animation processing cannot be completed."""


class AnimationProcessor:
    """Runs registered handlers against manifest animation records."""

    def __init__(self):
        # Store handlers and their contracts by operation name.
        self._handlers = {}

    def register_handler(
        self,
        operation,
        handler,
        contract=None,
    ):
        # Validate the operation name before registering its handler.
        if not isinstance(operation, str) or not operation:
            raise ValueError(
                "Operation must be a non-empty string."
            )

        if not callable(handler):
            raise ValueError(
                "Handler must be callable."
            )

        if contract is not None and not isinstance(
            contract,
            AnimationOperationContract,
        ):
            raise ValueError(
                "Contract must be an AnimationOperationContract."
            )

        # Reject duplicate operation registrations.
        if operation in self._handlers:
            raise ValueError(
                "Handler for operation '{}' is already registered.".format(
                    operation
                )
            )

        self._handlers[operation] = {
            "handler": handler,
            "contract": contract,
        }

    def process(self, manifest, request):
        """Execute the handler registered for the requested operation."""

        # Validate the request before accessing the manifest.
        from Pipeline.Processing.Animation.AnimationProcessingRequest import (
            AnimationProcessingRequest,
        )

        if not isinstance(request, AnimationProcessingRequest):
            raise AnimationProcessingError(
                "Request must be an AnimationProcessingRequest."
            )

        if not isinstance(request.animation_id, str) or not request.animation_id:
            raise AnimationProcessingError(
                "Request animation_id must be a non-empty string."
            )

        if not isinstance(request.operation, str) or not request.operation:
            raise AnimationProcessingError(
                "Request operation must be a non-empty string."
            )

        if not isinstance(request.parameters, dict):
            raise AnimationProcessingError(
                "Request parameters must be a dictionary."
            )

        if not isinstance(manifest, dict):
            raise AnimationProcessingError(
                "Manifest must be a dictionary."
            )

        # Resolve the registered handler for this operation.
        registration = self._handlers.get(request.operation)

        if registration is None:
            raise AnimationProcessingError(
                "No handler registered for operation '{}'.".format(
                    request.operation
                )
            )

        handler = registration["handler"]
        contract = registration["contract"]

        # Validate operation parameters against the registered contract.
        if contract is not None:
            parameter_errors = contract.validate(request.parameters)

            if parameter_errors:
                raise AnimationProcessingError(
                    "Invalid operation parameters: {}".format(
                        "; ".join(parameter_errors)
                    )
                )

        # Resolve the animation record from the manifest registry.
        try:
            animation = get_manifest_animation(
                manifest,
                request.animation_id,
            )
        except Exception as exc:
            raise AnimationProcessingError(
                "Unable to resolve animation '{}'.".format(
                    request.animation_id
                )
            ) from exc

        if not isinstance(animation, dict):
            raise AnimationProcessingError(
                "Animation '{}' was not found.".format(
                    request.animation_id
                )
            )

        # Resolve the animation's registered source file.
        source_file_id = animation.get("sourceFileId")

        if not isinstance(source_file_id, str) or not source_file_id:
            raise AnimationProcessingError(
                "Animation '{}' has no valid sourceFileId.".format(
                    request.animation_id
                )
            )

        try:
            animation_source_file = get_manifest_file(
                manifest,
                source_file_id,
            )
        except Exception as exc:
            raise AnimationProcessingError(
                "Unable to resolve animation source file '{}'.".format(
                    source_file_id
                )
            ) from exc

        if not isinstance(animation_source_file, dict):
            raise AnimationProcessingError(
                "Animation source file '{}' was not found.".format(
                    source_file_id
                )
            )

        # Resolve the skeleton referenced by the animation.
        skeleton_id = animation.get("skeletonId")

        if not isinstance(skeleton_id, str) or not skeleton_id:
            raise AnimationProcessingError(
                "Animation '{}' has no valid skeletonId.".format(
                    request.animation_id
                )
            )

        try:
            skeleton = get_manifest_skeleton(
                manifest,
                skeleton_id,
            )
        except Exception as exc:
            raise AnimationProcessingError(
                "Unable to resolve animation skeleton '{}'.".format(
                    skeleton_id
                )
            ) from exc

        if not isinstance(skeleton, dict):
            raise AnimationProcessingError(
                "Animation skeleton '{}' was not found.".format(
                    skeleton_id
                )
            )

        # Resolve the skeleton's registered source file.
        skeleton_source_file_id = skeleton.get("sourceFileId")

        if (
            not isinstance(skeleton_source_file_id, str)
            or not skeleton_source_file_id
        ):
            raise AnimationProcessingError(
                "Skeleton '{}' has no valid sourceFileId.".format(
                    skeleton_id
                )
            )

        try:
            skeleton_source_file = get_manifest_file(
                manifest,
                skeleton_source_file_id,
            )
        except Exception as exc:
            raise AnimationProcessingError(
                "Unable to resolve skeleton source file '{}'.".format(
                    skeleton_source_file_id
                )
            ) from exc

        if not isinstance(skeleton_source_file, dict):
            raise AnimationProcessingError(
                "Skeleton source file '{}' was not found.".format(
                    skeleton_source_file_id
                )
            )

        # Pass isolated copies to the handler to protect manifest records.
        try:
            result = handler(
                deepcopy(request),
                deepcopy(animation),
                deepcopy(animation_source_file),
                deepcopy(skeleton),
                deepcopy(skeleton_source_file),
            )
        except Exception as exc:
            raise AnimationProcessingError(
                "Animation handler '{}' failed: {}".format(
                    request.operation,
                    exc,
                )
            ) from exc

        # Validate the returned result before exposing it to the caller.
        result_errors = validate_animation_processing_output(
            result,
            request,
        )

        if result_errors:
            raise AnimationProcessingError(
                "Invalid animation processing result: {}".format(
                    "; ".join(result_errors)
                )
            )

        # Ensure the handler reports the same skeleton resolved from the manifest.
        if result.skeleton_id != skeleton_id:
            raise AnimationProcessingError(
                "Result skeleton_id does not match the animation manifest."
            )

        return result
