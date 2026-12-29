
"""Registry for loaded validation rule definitions."""

from copy import deepcopy

from Pipeline.Validation.ValidationRule import ValidationRule


class ValidationRuleRegistryError(Exception):
    """Raised when validation rule registry operations fail."""


class ValidationRuleRegistry:
    """Store and retrieve validation rules by their identifiers."""

    def __init__(self):
        self._rules = {}

    def register_rule(self, rule):
        """Register one validation rule."""

        self.register_rules([rule])

    def register_rules(self, rules):
        """Register multiple rules as one atomic operation."""

        # Validate the supplied collection.
        if not isinstance(rules, (list, tuple)):
            raise ValidationRuleRegistryError(
                "rules must be a list or tuple"
            )

        pending_rules = {}
        
        # Validate every rule before modifying the registry.
        for index, rule in enumerate(rules):
            if not isinstance(rule, ValidationRule):
                raise ValidationRuleRegistryError(
                    "rules[{}] must be a ValidationRule".format(index)
                )

            rule_id = rule.rule_id

            # Reject duplicates inside the incoming batch.
            if rule_id in pending_rules:
                raise ValidationRuleRegistryError(
                    "Duplicate rule ID '{}' in registration batch".format(
                        rule_id
                    )
                )

            # Reject identifiers already registered.
            if rule_id in self._rules:
                raise ValidationRuleRegistryError(
                    "Rule ID '{}' is already registered".format(
                        rule_id
                    )
                )

            pending_rules[rule_id] = deepcopy(rule)

        # Commit only after the entire batch has passed validation.
        self._rules.update(pending_rules)

    def unregister_rule(self, rule_id):
        """Remove a registered rule."""

        return self._rules.pop(rule_id, None) is not None

    def get_rule(self, rule_id):
        """Return a copy of one registered rule, or None."""

        rule = self._rules.get(rule_id)

        if rule is None:
            return None

        return deepcopy(rule)

    def list_rules(self, category=None, enabled_only=False):
        """Return registered rules with optional filters."""

        if not isinstance(enabled_only, bool):
            raise ValueError("enabled_only must be a boolean")

        # Validate an optional category filter.
        if category is not None:
            if not isinstance(category, str) or not category.strip():
                raise ValueError(
                    "category must be a non-empty string"
                )

        # Preserve registration order while applying filters.
        results = []

        for rule in self._rules.values():
            if category is not None and rule.category != category:
                continue

            if enabled_only and not rule.enabled:
                continue

            results.append(deepcopy(rule))

        return results

    def count(self):
        """Return the number of registered rules."""

        return len(self._rules)

    def clear(self):
        """Remove all registered rules."""

        self._rules.clear()
