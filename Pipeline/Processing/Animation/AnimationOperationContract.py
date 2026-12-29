
class AnimationOperationContract:
    """Defines the accepted parameters for an animation operation."""

    def __init__(
        self,
        required_parameters=None,
        optional_parameters=None,
        allow_unknown_parameters=False,
    ):
        # Normalize omitted parameter collections to empty collections.
        required_parameters = (
            () if required_parameters is None else required_parameters
        )
        optional_parameters = (
            () if optional_parameters is None else optional_parameters
        )

        # Validate the parameter collections before storing the contract.
        if not isinstance(required_parameters, (list, tuple)):
            raise ValueError(
                "required_parameters must be a list or tuple."
            )

        if not isinstance(optional_parameters, (list, tuple)):
            raise ValueError(
                "optional_parameters must be a list or tuple."
            )

        if not isinstance(allow_unknown_parameters, bool):
            raise ValueError(
                "allow_unknown_parameters must be a boolean."
            )

        for name in list(required_parameters) + list(optional_parameters):
            if not isinstance(name, str) or not name:
                raise ValueError(
                    "Parameter names must be non-empty strings."
                )

        if len(required_parameters) != len(set(required_parameters)):
            raise ValueError(
                "Required parameter names must not contain duplicates."
            )

        if len(optional_parameters) != len(set(optional_parameters)):
            raise ValueError(
                "Optional parameter names must not contain duplicates."
            )

        if set(required_parameters).intersection(optional_parameters):
            raise ValueError(
                "Required and optional parameters must not overlap."
            )

        self.required_parameters = tuple(required_parameters)
        self.optional_parameters = tuple(optional_parameters)
        self.allow_unknown_parameters = allow_unknown_parameters

    def validate(self, parameters):
        """Return parameter-contract errors without raising exceptions."""

        # Parameters must be represented by a dictionary.
        if not isinstance(parameters, dict):
            return ["Operation parameters must be an object."]

        errors = []

        # Check that every required parameter is present.
        for name in self.required_parameters:
            if name not in parameters:
                errors.append(
                    "Required parameter '{}' is missing.".format(name)
                )

        # Reject parameters that are not declared by this contract.
        if not self.allow_unknown_parameters:
            allowed_parameters = (
                set(self.required_parameters)
                | set(self.optional_parameters)
            )

            for name in parameters:
                if name not in allowed_parameters:
                    errors.append(
                        "Unknown operation parameter '{}'.".format(name)
                    )

        return errors
