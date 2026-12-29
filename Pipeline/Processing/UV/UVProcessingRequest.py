"""Request model for common UV processing operations."""


class UVProcessingRequest:
    """Describe one UV operation to perform on a registered mesh."""

    def __init__(self, mesh_id, operation, parameters=None):
        self.mesh_id = mesh_id
        self.operation = operation
        self.parameters = {} if parameters is None else parameters