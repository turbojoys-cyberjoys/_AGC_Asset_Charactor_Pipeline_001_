
class ExportOperationContract:
    """Defines the accepted parameters for an export operation."""

    def __init__(
        self,
        operation,
        required_parameters=None,
        optional_parameters=None
    ):
        # Store the operation identity.
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("operation must be a non-empty string.")

        self.operation = operation

        # Normalize the accepted parameter-name collections.
        self.required_parameters = (
            set() if required_parameters is None
            else set(required_parameters)
        )

        self.optional_parameters = (
            set() if optional_parameters is None
            else set(optional_parameters)
        )

        # Reject overlapping or invalid parameter definitions.
        if self.required_parameters.intersection(
            self.optional_parameters
        ):
            raise ValueError(
                "Required and optional parameters must not overlap."
            )

        for parameter in (
            self.required_parameters | self.optional_parameters
        ):
            if not isinstance(parameter, str) or not parameter.strip():
                raise ValueError(
                    "Parameter names must be non-empty strings."
                )

    def validate(self, parameters):
        """Validate required and unknown parameter names."""

        # Ensure operation parameters are represented by a dictionary.
        if not isinstance(parameters, dict):
            raise ValueError("Operation parameters must be a dictionary.")

        # Reject missing required parameters.
        missing = self.required_parameters - set(parameters)

        if missing:
            raise ValueError(
                "Missing required parameters: {}".format(
                    ", ".join(sorted(missing))
                )
            )

        # Reject parameters not declared by this operation.
        allowed = self.required_parameters | self.optional_parameters
        unknown = set(parameters) - allowed

        if unknown:
            raise ValueError(
                "Unknown parameters: {}".format(
                    ", ".join(sorted(unknown))
                )
            )

        return True
