
"""Common handler-based asset validation processor."""

from copy import deepcopy

from Pipeline.Validation.ValidationOutputValidator import (
    validate_validation_rule_result,
)
from Pipeline.Validation.ValidationRuleResult import (
    ValidationRuleResult,
)


class ValidationProcessingError(Exception):
    """Raised when validation execution cannot be completed."""


class ValidationProcessor:
    """Execute configurable validation rules through registered handlers."""

    def __init__(self):
        self._handlers = {}

    def register_handler(self, validator_name, handler):
        """Register a handler for a validator identifier."""

        # Validate the handler identifier.
        if (
            not isinstance(validator_name, str)
            or not validator_name.strip()
        ):
            raise ValueError(
                "validator_name must be a non-empty string"
            )

        # Validate the handler implementation.
        if not callable(handler):
            raise ValueError("handler must be callable")

        # Prevent accidental replacement of existing handlers.
        if validator_name in self._handlers:
            raise ValueError(
                "Handler '{}' is already registered".format(
                    validator_name
                )
            )

        self._handlers[validator_name] = handler

    def unregister_handler(self, validator_name):
        """Remove a registered handler."""

        return self._handlers.pop(validator_name, None) is not None

    def list_registered_handlers(self):
        """Return registered validator identifiers."""

        return sorted(self._handlers.keys())

    def execute(self, request, rules, context=None):
        """Execute all enabled rules selected by the request."""

        from Pipeline.Validation.ValidationRequest import (
            ValidationRequest,
        )
        from Pipeline.Validation.ValidationRule import (
            ValidationRule,
        )

        # Validate the execution request.
        if not isinstance(request, ValidationRequest):
            raise ValidationProcessingError(
                "request must be a ValidationRequest"
            )

        # Validate the supplied rule collection.
        if not isinstance(rules, (list, tuple)):
            raise ValidationProcessingError(
                "rules must be a list or tuple"
            )

        # Validate individual rules and prevent duplicate identities.
        seen_rule_ids = set()

        for index, rule in enumerate(rules):
            if not isinstance(rule, ValidationRule):
                raise ValidationProcessingError(
                    "rules[{}] must be a ValidationRule".format(index)
                )

            if rule.rule_id in seen_rule_ids:
                raise ValidationProcessingError(
                    "Duplicate validation rule ID '{}'".format(
                        rule.rule_id
                    )
                )

            seen_rule_ids.add(rule.rule_id)

        # Select rules according to the request filters.
        selected_rules = []

        for rule in rules:
            if not rule.enabled:
                continue

            if request.rule_ids and rule.rule_id not in request.rule_ids:
                continue

            if (
                request.categories
                and rule.category not in request.categories
            ):
                continue

            selected_rules.append(rule)

        # Execute each selected rule using its registered handler.
        results = []

        for rule in selected_rules:
            handler = self._handlers.get(rule.validator)

            if handler is None:
                raise ValidationProcessingError(
                    "No handler registered for validator '{}'".format(
                        rule.validator
                    )
                )

            try:
                # Isolate handler execution from caller-owned data.
                handler_result = handler(
                    deepcopy(request),
                    deepcopy(rule),
                    deepcopy(context),
                )

            except Exception as exc:
                raise ValidationProcessingError(
                    "Validation handler '{}' failed: {}".format(
                        rule.validator, exc
                    )
                ) from exc

            # Validate the handler output before accepting it.
            errors = validate_validation_rule_result(
                handler_result,
                rule,
            )

            if errors:
                raise ValidationProcessingError(
                    "Invalid result from validator '{}': {}".format(
                        rule.validator,
                        "; ".join(errors),
                    )
                )

            results.append(handler_result)

        return results
