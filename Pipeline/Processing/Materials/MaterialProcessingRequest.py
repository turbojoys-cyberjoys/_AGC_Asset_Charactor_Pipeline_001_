"""Request model for common material processing operations."""


class MaterialProcessingRequest:
    """Describe one operation to perform on a registered material."""

    def __init__(self, material_id, operation, parameters=None):
        self.material_id = material_id
        self.operation = operation
        self.parameters = {} if parameters is None else parameters