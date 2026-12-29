"""Parameter contracts for standard and custom material operations."""


class MaterialOperationContract:
    """Describe the accepted parameters for a material operation."""

    def __init__(
        self,
        required_parameters=None,
        optional_parameters=None,
        allow_unknown_parameters=False,
    ):
        self.required_parameters = tuple(
            required_parameters or ()
        )
        self.optional_parameters = tuple(
            optional_parameters or ()
        )
        self.allow_unknown_parameters = allow_unknown_parameters

        # Reject overlapping parameter declarations.
        if set(self.required_parameters) & set(self.optional_parameters):
            raise ValueError(
                "Required and optional parameters must not overlap."
            )

        # Ensure parameter names are valid and unambiguous.
        all_parameters = (
            self.required_parameters + self.optional_parameters
        )

        if any(
            not isinstance(name, str) or not name.strip()
            for name in all_parameters
        ):
            raise ValueError(
                "Parameter names must be non-empty strings."
            )

        if len(set(all_parameters)) != len(all_parameters):
            raise ValueError(
                "Parameter names must be unique."
            )

        if not isinstance(allow_unknown_parameters, bool):
            raise ValueError(
                "allow_unknown_parameters must be a boolean."
            )

    def validate(self, parameters):
        """Return parameter contract errors without modifying input."""

        errors = []

        # Ensure parameters are supplied as an object.
        if not isinstance(parameters, dict):
            return ["Operation parameters must be an object."]

        # Check required parameter presence.
        for name in self.required_parameters:
            if name not in parameters:
                errors.append(
                    "Required parameter '{}' is missing.".format(name)
                )

        # Reject parameters not declared by this contract when configured.
        if not self.allow_unknown_parameters:
            accepted = set(
                self.required_parameters + self.optional_parameters
            )

            for name in parameters:
                if name not in accepted:
                    errors.append(
                        "Unknown operation parameter '{}'.".format(name)
                    )

        return errors