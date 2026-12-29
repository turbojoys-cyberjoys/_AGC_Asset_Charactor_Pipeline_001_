
class ExportProcessingResult:
    """Contains the result returned by an export operation handler."""

    def __init__(
        self,
        engine,
        version_id,
        operation,
        status,
        output_files=None,
        messages=None,
        error=None
    ):
        # Preserve the identity of the export request.
        self.engine = engine
        self.version_id = version_id
        self.operation = operation

        # Store the execution outcome and generated file references.
        self.status = status
        self.output_files = [] if output_files is None else output_files

        # Store optional diagnostic information.
        self.messages = [] if messages is None else messages
        self.error = error
