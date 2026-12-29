
from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)


VALID_PROCESSING_STATUSES = {
    "Completed",
    "Failed",
    "Skipped",
}


def validate_geometry_processing_result(
    result,
    expected_mesh_id=None,
    expected_operation=None,
):
    """Validate a geometry handler result and its request identity."""

    errors = []

    # Ensure the handler returned the common result representation.
    if not isinstance(result, GeometryProcessingResult):
        return [
            "Geometry handler must return a GeometryProcessingResult."
        ]

    # Validate the result mesh identifier.
    if not isinstance(result.mesh_id, str) or not result.mesh_id.strip():
        errors.append(
            "Geometry processing result mesh_id must be a non-empty string."
        )

    # Validate the result operation identifier.
    if (
        not isinstance(result.operation, str)
        or not result.operation.strip()
    ):
        errors.append(
            "Geometry processing result operation must be a non-empty string."
        )

    # Validate the operation status against the common status vocabulary.
    if (
        not isinstance(result.status, str)
        or result.status not in VALID_PROCESSING_STATUSES
    ):
        errors.append(
            "Unsupported geometry processing status: "
            + str(result.status)
        )

    # Validate the output file ID collection.
    if not isinstance(result.output_file_ids, list):
        errors.append(
            "Geometry processing output_file_ids must be a list."
        )
    else:
        seen_file_ids = set()

        for index, file_id in enumerate(result.output_file_ids):
            # Ensure every output file reference is a non-empty string.
            if not isinstance(file_id, str) or not file_id.strip():
                errors.append(
                    "Geometry processing output_file_ids["
                    + str(index)
                    + "] must be a non-empty string."
                )
                continue

            # Prevent duplicate output references in one result.
            if file_id in seen_file_ids:
                errors.append(
                    "Duplicate geometry processing output file ID: "
                    + file_id
                )
            else:
                seen_file_ids.add(file_id)

    # Validate optional handler messages.
    if not isinstance(result.messages, list):
        errors.append(
            "Geometry processing messages must be a list."
        )
    else:
        for index, message in enumerate(result.messages):
            if not isinstance(message, str):
                errors.append(
                    "Geometry processing messages["
                    + str(index)
                    + "] must be a string."
                )

    # Validate the error field independently of the operation status.
    if not isinstance(result.error, str):
        errors.append(
            "Geometry processing error must be a string."
        )

    # Ensure the handler did not return a result for another mesh.
    if (
        expected_mesh_id is not None
        and result.mesh_id != expected_mesh_id
    ):
        errors.append(
            "Geometry handler returned a result for a different mesh."
        )

    # Ensure the handler did not return a result for another operation.
    if (
        expected_operation is not None
        and result.operation != expected_operation
    ):
        errors.append(
            "Geometry handler returned a result for a different operation."
        )

    return errors
