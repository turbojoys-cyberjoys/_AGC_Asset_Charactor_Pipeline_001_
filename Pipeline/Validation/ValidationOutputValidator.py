
"""Validate outputs returned by validation rule handlers."""

from Pipeline.Validation.ValidationRuleResult import (
    ValidationRuleResult,
)


def validate_validation_rule_result(result, expected_rule):
    """Return errors describing an invalid rule result."""

    errors = []

    # Ensure the handler returned the expected result type.
    if not isinstance(result, ValidationRuleResult):
        return [
            "Validation handler must return a ValidationRuleResult"
        ]

    # Ensure the result belongs to the rule being executed.
    if result.rule_id != expected_rule.rule_id:
        errors.append(
            "Result rule ID does not match the executed rule"
        )

    # Ensure the handler preserves configured rule severity.
    if result.severity != expected_rule.severity:
        errors.append(
            "Result severity does not match the configured rule severity"
        )

    return errors
