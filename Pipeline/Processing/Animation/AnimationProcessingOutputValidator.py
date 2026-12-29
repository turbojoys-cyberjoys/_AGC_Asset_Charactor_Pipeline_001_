
from Pipeline.Processing.Animation.AnimationProcessingResult import (
    AnimationProcessingResult,
)


VALID_ANIMATION_PROCESSING_STATUSES = (
    "Completed",
    "Failed",
    "Skipped",
)


def validate_animation_processing_output(result, request):
    """Return validation errors for an animation processing result."""

    errors = []

    # Validate the result object before inspecting its fields.
    if not isinstance(result, AnimationProcessingResult):
        return ["Result must be an AnimationProcessingResult."]

    # Confirm that the result belongs to the requested animation.
    if result.animation_id != request.animation_id:
        errors.append(
            "Result animation_id does not match the request."
        )

    # Confirm that the result identifies a valid skeleton.
    if not isinstance(result.skeleton_id, str) or not result.skeleton_id:
        errors.append(
            "Result skeleton_id must be a non-empty string."
        )

    if result.operation != request.operation:
        errors.append(
            "Result operation does not match the request."
        )

    # Only the common processing statuses are accepted.
    if result.status not in VALID_ANIMATION_PROCESSING_STATUSES:
        errors.append(
            "Result status must be Completed, Failed, or Skipped."
        )

    # Output file references must be unique non-empty strings.
    if not isinstance(result.output_file_ids, list):
        errors.append(
            "Result output_file_ids must be a list."
        )
    else:
        output_ids_are_valid = all(
            isinstance(file_id, str) and bool(file_id)
            for file_id in result.output_file_ids
        )

        if not output_ids_are_valid:
            errors.append(
                "Result output_file_ids must contain non-empty strings."
            )
        elif len(result.output_file_ids) != len(set(result.output_file_ids)):
            errors.append(
                "Result output_file_ids must not contain duplicates."
            )

    # Messages must be a list of strings.
    if not isinstance(result.messages, list):
        errors.append(
            "Result messages must be a list."
        )
    elif any(not isinstance(message, str) for message in result.messages):
        errors.append(
            "Result messages must contain only strings."
        )

    # Error text must be a string.
    if not isinstance(result.error, str):
        errors.append(
            "Result error must be a string."
        )

    return errors
