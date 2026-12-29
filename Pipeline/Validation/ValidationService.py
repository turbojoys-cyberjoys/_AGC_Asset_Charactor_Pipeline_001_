
"""High-level service for configuring and executing asset validation."""

from pathlib import Path

from Pipeline.Validation.ValidationExecutor import ValidationExecutor
from Pipeline.Validation.ValidationHistoryRecorder import (
    ValidationHistoryRecorder,
)
from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationRuleConfigLoader import (
    load_validation_rule_directory,
)
from Pipeline.Validation.ValidationRuleRegistry import (
    ValidationRuleRegistry,
)


class ValidationServiceError(Exception):
    """Raised when the validation service cannot complete an operation."""


class ValidationService:
    """Coordinates rule configuration, registration, and execution."""

    def __init__(
        self,
        config_directory,
        processor,
        history_recorder=None,
        validator_name="ValidationService",
        clock=None,
    ):
        # Validate the configuration directory input.
        if isinstance(config_directory, str):
            if not config_directory.strip():
                raise ValueError("Config directory must not be empty.")
        elif not isinstance(config_directory, Path):
            raise TypeError(
                "Config directory must be a string or Path."
            )

        # Ensure the processor supports validation execution.
        if not callable(getattr(processor, "execute", None)):
            raise ValueError(
                "Processor must provide an execute method."
            )

        # Normalize the configuration directory without requiring it to exist yet.
        self._config_directory = Path(config_directory)

        # Keep the processor and history recorder replaceable.
        self._processor = processor

        if history_recorder is None:
            history_recorder = ValidationHistoryRecorder()

        # Construct the executor around the same processor instance.
        self._executor = ValidationExecutor(
            processor=processor,
            history_recorder=history_recorder,
            validator_name=validator_name,
            clock=clock,
        )

        # Start with an empty registry until configuration is loaded.
        self._registry = ValidationRuleRegistry()
        self._rules_loaded = False

    def load_rules(self):
        """Load all rule configuration files and replace the active registry.

        The active registry is replaced only after every configuration file
        has been loaded and all rule IDs have passed duplicate validation.

        Returns:
            list: Registered validation rules.
        """

        # Confirm that the configured location exists and is a directory.
        if not self._config_directory.exists():
            raise ValidationServiceError(
                "Validation rule directory does not exist: {}".format(
                    self._config_directory
                )
            )

        if not self._config_directory.is_dir():
            raise ValidationServiceError(
                "Validation rule path is not a directory: {}".format(
                    self._config_directory
                )
            )

        # Load all configured rules before changing the active registry.
        try:
            loaded_rules = load_validation_rule_directory(
                self._config_directory
            )

            # Build a temporary registry to preserve the current one on failure.
            staged_registry = ValidationRuleRegistry()
            staged_registry.register_rules(loaded_rules)

        except Exception as exc:
            raise ValidationServiceError(
                "Unable to load validation rules: {}".format(exc)
            ) from exc

        # Replace the active registry only after the complete batch succeeds.
        self._registry = staged_registry
        self._rules_loaded = True

        return self.list_rules()

    def list_rules(self, category=None, enabled_only=False):
        """Return configured rules with optional filters."""

        # Do not expose the registry's internal rule objects.
        return self._registry.list_rules(
            category=category,
            enabled_only=enabled_only,
        )

    def get_rule(self, rule_id):
        """Retrieve one configured rule by its identifier."""

        return self._registry.get_rule(rule_id)

    def rule_count(self):
        """Return the number of registered rules."""

        return self._registry.count()

    def register_handler(self, validator_name, handler):
        """Register a handler with the underlying validation processor."""

        # Ensure the processor supports handler registration.
        register = getattr(self._processor, "register_handler", None)

        if not callable(register):
            raise ValidationServiceError(
                "Processor does not support handler registration."
            )

        return register(validator_name, handler)

    def unregister_handler(self, validator_name):
        """Unregister a handler from the underlying processor."""

        # Ensure the processor supports handler removal.
        unregister = getattr(self._processor, "unregister_handler", None)

        if not callable(unregister):
            raise ValidationServiceError(
                "Processor does not support handler removal."
            )

        return unregister(validator_name)

    def execute(self, manifest, request, context=None):
        """Execute all loaded rules selected by the supplied request."""

        # Require explicit configuration loading before execution.
        if not self._rules_loaded:
            raise ValidationServiceError(
                "Validation rules have not been loaded."
            )

        # Avoid reporting a successful validation when no rules exist.
        rules = self._registry.list_rules()

        if not rules:
            raise ValidationServiceError(
                "No validation rules are configured."
            )

        # Validate the request before delegating to the executor.
        if not isinstance(request, ValidationRequest):
            raise ValueError(
                "Request must be a ValidationRequest."
            )

        # Let the processor apply request filters and execute matching rules.
        return self._executor.execute(
            manifest=manifest,
            request=request,
            rules=rules,
            context=context,
        )
