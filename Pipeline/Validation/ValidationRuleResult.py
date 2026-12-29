
"""Result model for one executed validation rule."""

from dataclasses import dataclass

from Pipeline.Validation.ValidationRule import ALLOWED_SEVERITIES


ALLOWED_STATUSES = {
    "passed",
    "failed",
    "warning",
    "skipped",
}


@dataclass(frozen=True)
class ValidationRuleResult:
    """Represent the outcome of one validation rule."""

    rule_id: str
    severity: str
    status: str
    message: str = ""

    def __post_init__(self):
        # Validate the rule identity.
        if not isinstance(self.rule_id, str) or not self.rule_id.strip():
            raise ValueError(
                "rule_id must be a non-empty string"
            )

        # Validate the reported severity.
        if self.severity not in ALLOWED_SEVERITIES:
            raise ValueError(
                "severity must be one of: {}".format(
                    ", ".join(sorted(ALLOWED_SEVERITIES))
                )
            )

        # Validate the execution status.
        if self.status not in ALLOWED_STATUSES:
            raise ValueError(
                "status must be one of: {}".format(
                    ", ".join(sorted(ALLOWED_STATUSES))
                )
            )

        # Validate the optional result message.
        if not isinstance(self.message, str):
            raise ValueError("message must be a string")

    def to_dict(self):
        """Return a serializable representation."""

        return {
            "ruleId": self.rule_id,
            "severity": self.severity,
            "status": self.status,
            "message": self.message,
        }
