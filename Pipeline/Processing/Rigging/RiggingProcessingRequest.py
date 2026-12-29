
"""Request model for common rigging processing operations."""


class RiggingProcessingRequest:
    """Describe one rigging operation targeting a registered skeleton."""

    def __init__(
        self,
        skeleton_id,
        operation,
        mesh_id=None,
        parameters=None,
    ):
        self.skeleton_id = skeleton_id
        self.mesh_id = mesh_id
        self.operation = operation
        self.parameters = {} if parameters is None else parameters
