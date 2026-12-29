
"""Common validation rule definition."""

from copy import deepcopy
from dataclasses import dataclass, field


ALLOWED_SEVERITIES = {"error", "warning", "info"}


@dataclass(frozen=True)
class ValidationRule:
    """Define one configurable validation rule."""

    rule_id: str
    category: str
    validator: str
    severity: str = "error"
    enabled: bool = True
    parameters: dict = field(default_factory=dict)

    def __post_init__(self):
        # Validate the rule identifier.
        if not isinstance(self.rule_id, str) or not self.rule_id.strip():
            raise ValueError(
                "rule_id must be a non-empty string"
            )

        # Validate the rule category.
        if not isinstance(self.category, str) or not self.category.strip():
            raise ValueError(
                "category must be a non-empty string"
            )

        # Validate the handler identifier.
        if (
            not isinstance(self.validator, str)
            or not self.validator.strip()
        ):
            raise ValueError(
                "validator must be a non-empty string"
            )

        # Validate the configured severity.
        if self.severity not in ALLOWED_SEVERITIES:
            raise ValueError(
                "severity must be one of: {}".format(
                    ", ".join(sorted(ALLOWED_SEVERITIES))
                )
            )

        # Validate whether this rule is enabled.
        if not isinstance(self.enabled, bool):
            raise ValueError("enabled must be a boolean")

        # Validate and isolate the rule parameters.
        if not isinstance(self.parameters, dict):
            raise ValueError("parameters must be a dictionary")

        object.__setattr__(
            self,
            "parameters",
            deepcopy(self.parameters)
        )

    def to_dict(self):
        """Return a serializable copy of the rule definition."""

        return {
            "ruleId": self.rule_id,
            "category": self.category,
            "validator": self.validator,
            "severity": self.severity,
            "enabled": self.enabled,
            "parameters": deepcopy(self.parameters),
        }
