
"""Validation of production history record structures."""


PRODUCTION_HISTORY_FIELDS = (
    "generationHistory",
    "processingHistory",
    "validationHistory",
    "approvalHistory",
)


def validate_manifest_production(manifest):
    """Validate the basic structure of production history records.

    Detailed record fields are intentionally left to future,
    specialized validation rules.

    Structural validation remains responsible for checking that
    production is an object and each history field is an array.
    """

    errors = []

    if not isinstance(manifest, dict):
        return errors

    production = manifest.get("production")

    # These conditions are handled by ManifestValidator.
    if not isinstance(production, dict):
        return errors

    for history_field in PRODUCTION_HISTORY_FIELDS:
        records = production.get(history_field)

        # Missing or incorrectly typed collections are handled
        # by the structural validator.
        if not isinstance(records, list):
            continue

        for index, record in enumerate(records):
            if not isinstance(record, dict):
                errors.append(
                    f"production.{history_field}[{index}] must be an object."
                )

    return errors
