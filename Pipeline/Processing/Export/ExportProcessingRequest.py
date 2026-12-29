
class ExportProcessingRequest:
    """Describes a request to export a character asset."""

    def __init__(
        self,
        engine,
        version_id,
        operation,
        parameters=None
    ):
        # Store the requested target engine and asset version.
        self.engine = engine
        self.version_id = version_id

        # Store the operation and its optional parameters.
        self.operation = operation
        self.parameters = {} if parameters is None else parameters
