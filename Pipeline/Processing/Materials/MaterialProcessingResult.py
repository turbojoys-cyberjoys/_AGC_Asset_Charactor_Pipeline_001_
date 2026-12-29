"""Result model for common material processing operations."""


class MaterialProcessingResult:
    """Represent the outcome of one material processing operation."""

    def __init__(
        self,
        material_id,
        operation,
        status="Completed",
        output_file_ids=None,
        messages=None,
        error=None,
    ):
        self.material_id = material_id
        self.operation = operation
        self.status = status
        self.output_file_ids = (
            [] if output_file_ids is None else output_file_ids
        )
        self.messages = [] if messages is None else messages
        self.error = error

    @property
    def is_success(self):
        """Return whether the operation completed successfully."""

        return self.status == "Completed"