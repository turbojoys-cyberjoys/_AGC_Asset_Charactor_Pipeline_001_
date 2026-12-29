
"""Load and validate JSON-based validation rule configurations."""

import json
from pathlib import Path

from Pipeline.Validation.ValidationRule import ValidationRule


SUPPORTED_SCHEMA_VERSION = "1.0"

_ALLOWED_CONFIG_FIELDS = {
    "schemaVersion",
    "rules",
}

_ALLOWED_RULE_FIELDS = {
    "ruleId",
    "category",
    "validator",
    "severity",
    "enabled",
    "parameters",
}

_REQUIRED_RULE_FIELDS = {
    "ruleId",
    "validator",
}


class ValidationRuleConfigError(Exception):
    """Raised when a validation rule configuration is invalid."""


def _validate_config_root(config, file_path):
    """Validate the configuration document structure."""

    if not isinstance(config, dict):
        raise ValidationRuleConfigError(
            "{}: configuration root must be an object".format(
                file_path
            )
        )

    # Reject unsupported root properties.
    unknown_fields = set(config.keys()) - _ALLOWED_CONFIG_FIELDS

    if unknown_fields:
        raise ValidationRuleConfigError(
            "{}: unsupported configuration fields: {}".format(
                file_path,
                ", ".join(sorted(unknown_fields)),
            )
        )

    # Ensure the configuration declares its schema version.
    schema_version = config.get("schemaVersion")

    if schema_version != SUPPORTED_SCHEMA_VERSION:
        raise ValidationRuleConfigError(
            "{}: schemaVersion must be '{}'".format(
                file_path,
                SUPPORTED_SCHEMA_VERSION,
            )
        )

    # Ensure the rule collection exists and has the correct type.
    if "rules" not in config:
        raise ValidationRuleConfigError(
            "{}: rules is required".format(file_path)
        )

    if not isinstance(config["rules"], list):
        raise ValidationRuleConfigError(
            "{}: rules must be an array".format(file_path)
        )


def _build_validation_rule(rule_data, default_category, location):
    """Validate one JSON rule and create its model."""

    if not isinstance(rule_data, dict):
        raise ValidationRuleConfigError(
            "{}: rule definition must be an object".format(location)
        )

    # Reject unknown rule properties to catch configuration mistakes.
    unknown_fields = set(rule_data.keys()) - _ALLOWED_RULE_FIELDS

    if unknown_fields:
        raise ValidationRuleConfigError(
            "{}: unsupported rule fields: {}".format(
                location,
                ", ".join(sorted(unknown_fields)),
            )
        )

    # Check all mandatory rule properties.
    missing_fields = _REQUIRED_RULE_FIELDS - set(rule_data.keys())

    if missing_fields:
        raise ValidationRuleConfigError(
            "{}: missing required fields: {}".format(
                location,
                ", ".join(sorted(missing_fields)),
            )
        )

    # Use the configuration filename category unless overridden.
    category = rule_data.get("category", default_category)

    if not isinstance(category, str) or not category.strip():
        raise ValidationRuleConfigError(
            "{}: category must be a non-empty string".format(location)
        )

    # Apply and validate the optional severity setting.
    severity = rule_data.get("severity", "error")

    if not isinstance(severity, str):
        raise ValidationRuleConfigError(
            "{}: severity must be a string".format(location)
        )

    # Apply and validate the enabled setting.
    enabled = rule_data.get("enabled", True)

    if not isinstance(enabled, bool):
        raise ValidationRuleConfigError(
            "{}: enabled must be a boolean".format(location)
        )

    # Apply and validate the optional parameters object.
    parameters = rule_data.get("parameters", {})

    if not isinstance(parameters, dict):
        raise ValidationRuleConfigError(
            "{}: parameters must be an object".format(location)
        )

    try:
        # Construct the shared rule model after validating its fields.
        return ValidationRule(
            rule_id=rule_data["ruleId"],
            category=category,
            validator=rule_data["validator"],
            severity=severity,
            enabled=enabled,
            parameters=parameters,
        )

    except (TypeError, ValueError) as exc:
        raise ValidationRuleConfigError(
            "{}: {}".format(location, exc)
        ) from exc


def load_validation_rules(file_path, category=None):
    """Load validation rules from one JSON configuration file."""

    path = Path(file_path)

    # Ensure the requested configuration file exists.
    if not path.is_file():
        raise ValidationRuleConfigError(
            "Validation rule configuration does not exist: {}".format(
                path
            )
        )

    try:
        # Read and decode the JSON configuration.
        with path.open("r", encoding="utf-8") as config_file:
            config = json.load(config_file)

    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationRuleConfigError(
            "Unable to read validation rule configuration '{}': {}".format(
                path,
                exc,
            )
        ) from exc

    # Validate the document before processing individual rules.
    _validate_config_root(config, path)

    # Derive the default category from the filename when necessary.
    default_category = category

    if default_category is None:
        default_category = path.stem.lower()

    if (
        not isinstance(default_category, str)
        or not default_category.strip()
    ):
        raise ValidationRuleConfigError(
            "Default category must be a non-empty string"
        )

    # Construct each rule while preserving its configuration order.
    rules = []

    for index, rule_data in enumerate(config["rules"]):
        location = "{}: rules[{}]".format(path, index)

        rules.append(
            _build_validation_rule(
                rule_data,
                default_category,
                location,
            )
        )

    return rules


def load_validation_rule_directory(directory_path):
    """Load all JSON validation rule configurations in a directory."""

    path = Path(directory_path)

    # Ensure the requested configuration directory exists.
    if not path.is_dir():
        raise ValidationRuleConfigError(
            "Validation rule directory does not exist: {}".format(
                path
            )
        )

    # Load configuration files in a predictable order.
    config_files = sorted(path.glob("*.json"))

    rules = []

    for config_file in config_files:
        # Preserve the category inferred from each configuration filename.
        rules.extend(load_validation_rules(config_file))

    return rules
