"""Validation of UV processing handler results."""

from Pipeline.Processing.UV.UVProcessingResult import (
    UVProcessingResult,
)


VALID_UV_PROCESSING_STATUSES = (
    "Completed",
    "Failed",
    "Skipped",
)


def validate_uv_processing_output(result, request):
    """Return errors found in a UV processing handler result."""

    errors = []

    # Ensure the handler returned the expected result type.
    if not isinstance(result, UVProcessingResult):
        return [
            "UV processing handler must return a UVProcessingResult."
        ]

    # Ensure the result belongs to the submitted request.
    if result.mesh_id != request.mesh_id:
        errors.append(
            "Processing result mesh_id does not match the request."
        )

    if result.operation != request.operation:
        errors.append(
            "Processing result operation does not match the request."
        )

    # Validate the operation status.
    if result.status not in VALID_UV_PROCESSING_STATUSES:
        errors.append(
            "Processing result status must be one of: "
            + ", ".join(VALID_UV_PROCESSING_STATUSES)
            + "."
        )

    # Validate generated file references.
    if not isinstance(result.output_file_ids, list):
        errors.append(
            "Processing result output_file_ids must be a list."
        )
    else:
        seen_file_ids = set()

        for index, file_id in enumerate(result.output_file_ids):
            if not isinstance(file_id, str) or not file_id.strip():
                errors.append(
                    "Processing result output_file_ids[{}] "
                    "must be a non-empty string.".format(index)
                )
                continue

            if file_id in seen_file_ids:
                errors.append(
                    "Processing result contains duplicate output "
                    "file ID '{}'.".format(file_id)
                )
                continue

            seen_file_ids.add(file_id)

    # Validate informational messages.
    if not isinstance(result.messages, list):
        errors.append(
            "Processing result messages must be a list."
        )
    elif any(
        not isinstance(message, str)
        for message in result.messages
    ):
        errors.append(
            "Processing result messages must contain only strings."
        )

    # An optional error description must be a string.
    if result.error is not None and not isinstance(result.error, str):
        errors.append(
            "Processing result error must be a string or None."
        )

    return errors