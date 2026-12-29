
"""Result model for common rigging processing operations."""


class RiggingProcessingResult:
    """Represent the outcome of one rigging processing operation."""

    def __init__(
        self,
        skeleton_id,
        operation,
        mesh_id=None,
        status="Completed",
        output_file_ids=None,
        messages=None,
        error=None,
    ):
        self.skeleton_id = skeleton_id
        self.mesh_id = mesh_id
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
