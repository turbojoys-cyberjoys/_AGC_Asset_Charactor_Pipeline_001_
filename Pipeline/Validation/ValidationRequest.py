
"""Request model for common asset validation."""

from dataclasses import dataclass


def _validate_string_collection(value, field_name):
    """Validate and normalize a collection of non-empty strings."""

    if not isinstance(value, (list, tuple)):
        raise ValueError(
            "{} must be a list or tuple".format(field_name)
        )

    normalized = []

    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(
                "{}[{}] must be a non-empty string".format(
                    field_name, index
                )
            )

        if item in normalized:
            raise ValueError(
                "{} contains duplicate value '{}'".format(
                    field_name, item
                )
            )

        normalized.append(item)

    return tuple(normalized)


@dataclass(frozen=True)
class ValidationRequest:
    """Describe the scope of one validation execution."""

    target_version_id: str
    rule_ids: tuple = ()
    categories: tuple = ()
    target_file_ids: tuple = ()

    def __post_init__(self):
        # Validate the target asset version.
        if (
            not isinstance(self.target_version_id, str)
            or not self.target_version_id.strip()
        ):
            raise ValueError(
                "target_version_id must be a non-empty string"
            )

        # Normalize optional rule filters.
        object.__setattr__(
            self,
            "rule_ids",
            _validate_string_collection(
                self.rule_ids, "rule_ids"
            )
        )

        # Normalize optional category filters.
        object.__setattr__(
            self,
            "categories",
            _validate_string_collection(
                self.categories, "categories"
            )
        )

        # Normalize target file references.
        object.__setattr__(
            self,
            "target_file_ids",
            _validate_string_collection(
                self.target_file_ids, "target_file_ids"
            )
        )
