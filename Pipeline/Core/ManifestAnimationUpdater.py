
import copy

from ManifestAnimationManager import (
    _get_animation_registry,
    _validate_animation_record,
)


def update_manifest_animation(manifest, animation_id, updates):
    # Validate the target logical animation identifier.
    if not isinstance(animation_id, str) or not animation_id.strip():
        raise ValueError("animation_id must be a non-empty string.")

    # Validate the update payload before processing the record.
    if not isinstance(updates, dict):
        raise ValueError("updates must be a dictionary.")

    # Prevent changes to the animation's stable logical identifier.
    if (
        "animationId" in updates
        and updates["animationId"] != animation_id
    ):
        raise ValueError("animationId cannot be changed.")

    animations = _get_animation_registry(manifest)

    # Locate the target record and reject duplicate identifiers.
    matching_indices = [
        index
        for index, record in enumerate(animations)
        if (
            isinstance(record, dict)
            and record.get("animationId") == animation_id
        )
    ]

    if not matching_indices:
        raise ValueError(
            "Animation does not exist: {}".format(animation_id)
        )

    if len(matching_indices) > 1:
        raise ValueError(
            "Duplicate animationId found: {}".format(animation_id)
        )

    index = matching_indices[0]

    # Build the updated record independently of the original.
    updated_record = copy.deepcopy(animations[index])

    for key, value in updates.items():
        if key == "animationId":
            continue

        updated_record[key] = copy.deepcopy(value)

    # Validate the complete merged record before committing changes.
    _validate_animation_record(updated_record)

    # Commit the validated record atomically.
    animations[index] = copy.deepcopy(updated_record)

    return copy.deepcopy(updated_record)
