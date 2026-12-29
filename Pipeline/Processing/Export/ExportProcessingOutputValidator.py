
from Pipeline.Processing.Export.ExportProcessingResult import (
    ExportProcessingResult
)

from Pipeline.Core.ManifestExportValidator import (
    _is_safe_relative_path
)


VALID_EXPORT_STATUSES = (
    "Completed",
    "Failed",
    "Skipped"
)


def validate_export_processing_output(
    result,
    expected_engine=None,
    expected_version_id=None,
    expected_operation=None
):
    """Validate an export handler's processing result."""

    # Ensure the handler returned the expected result model.
    if not isinstance(result, ExportProcessingResult):
        raise ValueError(
            "Export handler must return ExportProcessingResult."
        )

    # Validate export request identity.
    if not isinstance(result.engine, str) or not result.engine.strip():
        raise ValueError("Result engine must be a non-empty string.")

    if (
        not isinstance(result.version_id, str)
        or not result.version_id.strip()
    ):
        raise ValueError("Result version_id must be a non-empty string.")

    if (
        not isinstance(result.operation, str)
        or not result.operation.strip()
    ):
        raise ValueError("Result operation must be a non-empty string.")

    # Ensure the result belongs to the original request.
    if expected_engine is not None and result.engine != expected_engine:
        raise ValueError("Result engine does not match the request.")

    if (
        expected_version_id is not None
        and result.version_id != expected_version_id
    ):
        raise ValueError("Result version_id does not match the request.")

    if (
        expected_operation is not None
        and result.operation != expected_operation
    ):
        raise ValueError("Result operation does not match the request.")

    # Validate the execution status.
    if result.status not in VALID_EXPORT_STATUSES:
        raise ValueError("Invalid export processing status.")

    # Validate the output file-reference collection.
    if not isinstance(result.output_files, list):
        raise ValueError("Result output_files must be a list.")

    seen_file_ids = set()

    for index, file_record in enumerate(result.output_files):
        # Ensure each output provides its registry identity and path.
        if not isinstance(file_record, dict):
            raise ValueError(
                "Output file at index {} must be a dictionary.".format(
                    index
                )
            )

        file_id = file_record.get("fileId")
        path = file_record.get("path")

        if not isinstance(file_id, str) or not file_id.strip():
            raise ValueError(
                "Output file at index {} requires a non-empty fileId.".format(
                    index
                )
            )

        # Require a safe character-relative output path.
        if not _is_safe_relative_path(path):
            raise ValueError(
                "Output file at index {} requires a safe relative path.".format(
                    index
                )
            )

        # Prevent duplicate file references in one export result.
        if file_id in seen_file_ids:
            raise ValueError(
                "Duplicate output fileId '{}'.".format(file_id)
            )

        seen_file_ids.add(file_id)

    # Validate diagnostic information.
    if not isinstance(result.messages, list):
        raise ValueError("Result messages must be a list.")

    if not all(isinstance(message, str) for message in result.messages):
        raise ValueError("Result messages must contain strings only.")

    if result.error is not None and not isinstance(result.error, str):
        raise ValueError("Result error must be a string or None.")

    return True
