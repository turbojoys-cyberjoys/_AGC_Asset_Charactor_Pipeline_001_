
class GeometryOperationContract:
    """Define the accepted parameters for a geometry operation."""

    def __init__(
        self,
        operation,
        required_parameters=None,
        optional_parameters=None,
        allow_unknown_parameters=False,
    ):
        # Validate the operation identifier.
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError(
                "Geometry operation must be a non-empty string."
            )

        # Normalize omitted parameter definitions to empty collections.
        if required_parameters is None:
            required_parameters = ()

        if optional_parameters is None:
            optional_parameters = ()

        # Validate parameter definition containers.
        if not isinstance(required_parameters, (list, tuple)):
            raise ValueError(
                "Required parameters must be a list or tuple."
            )

        if not isinstance(optional_parameters, (list, tuple)):
            raise ValueError(
                "Optional parameters must be a list or tuple."
            )

        # Normalize both collections to tuples.
        # This allows consistent combination and prevents external mutation.
        required_parameters = tuple(required_parameters)
        optional_parameters = tuple(optional_parameters)

        # Validate parameter names before storing the contract.
        for parameter in required_parameters + optional_parameters:
            if not isinstance(parameter, str) or not parameter.strip():
                raise ValueError(
                    "Parameter names must be non-empty strings."
                )

        # Reject duplicate parameter definitions.
        if len(set(required_parameters)) != len(required_parameters):
            raise ValueError(
                "Required parameter definitions contain duplicates."
            )

        if len(set(optional_parameters)) != len(optional_parameters):
            raise ValueError(
                "Optional parameter definitions contain duplicates."
            )

        # Prevent a parameter from being both required and optional.
        overlapping_parameters = (
            set(required_parameters) & set(optional_parameters)
        )

        if overlapping_parameters:
            raise ValueError(
                "Parameters cannot be both required and optional: "
                + ", ".join(sorted(overlapping_parameters))
            )

        # Validate the unknown-parameter policy.
        if not isinstance(allow_unknown_parameters, bool):
            raise ValueError(
                "allow_unknown_parameters must be a boolean."
            )

        self.operation = operation
        self.required_parameters = required_parameters
        self.optional_parameters = optional_parameters
        self.allow_unknown_parameters = allow_unknown_parameters

    def validate_parameters(self, parameters):
        """Return parameter validation errors for this operation."""

        errors = []

        # Ensure parameters use the expected object representation.
        if not isinstance(parameters, dict):
            return ["Geometry processing parameters must be an object."]

        # Validate parameter names.
        for parameter_name in parameters:
            if (
                not isinstance(parameter_name, str)
                or not parameter_name.strip()
            ):
                errors.append(
                    "Geometry parameter names must be non-empty strings."
                )

        # Check that every required parameter has been supplied.
        for parameter_name in self.required_parameters:
            if parameter_name not in parameters:
                errors.append(
                    "Missing required parameter for "
                    + self.operation
                    + ": "
                    + parameter_name
                )

        # Reject parameters outside the declared contract when required.
        if not self.allow_unknown_parameters:
            accepted_parameters = (
                set(self.required_parameters)
                | set(self.optional_parameters)
            )

            for parameter_name in parameters:
                if (
                    isinstance(parameter_name, str)
                    and parameter_name not in accepted_parameters
                ):
                    errors.append(
                        "Unsupported parameter for "
                        + self.operation
                        + ": "
                        + parameter_name
                    )

        return errors
