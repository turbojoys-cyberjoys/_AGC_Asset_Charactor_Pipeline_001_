
import copy


def _get_animation_registry(manifest):
    # Validate the manifest root before accessing its animation registry.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Ensure the animation registry exists and has the expected type.
    animations = manifest.get("animations")

    if not isinstance(animations, list):
        raise ValueError("Manifest animations must be a list.")

    return animations


def _validate_animation_record(animation_record):
    # Ensure the incoming animation record is an object.
    if not isinstance(animation_record, dict):
        raise ValueError("Animation record must be a dictionary.")

    # Validate all required animation identity and relationship fields.
    required_fields = (
        "animationId",
        "assetName",
        "skeletonId",
        "sourceFileId",
    )

    for field in required_fields:
        value = animation_record.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "Animation record requires a non-empty {}.".format(field)
            )


def register_manifest_animation(manifest, animation_record):
    # Validate the incoming record before modifying the manifest.
    _validate_animation_record(animation_record)

    animations = _get_animation_registry(manifest)

    animation_id = animation_record["animationId"]

    # Reject duplicate logical animation identifiers.
    for existing in animations:
        if (
            isinstance(existing, dict)
            and existing.get("animationId") == animation_id
        ):
            raise ValueError(
                "Animation already exists: {}".format(animation_id)
            )

    # Store a deep copy to prevent external mutation of manifest data.
    stored_record = copy.deepcopy(animation_record)
    animations.append(stored_record)

    return copy.deepcopy(stored_record)


def get_manifest_animation(manifest, animation_id):
    # Validate the requested logical animation identifier.
    if not isinstance(animation_id, str) or not animation_id.strip():
        raise ValueError("animation_id must be a non-empty string.")

    animations = _get_animation_registry(manifest)

    # Locate the requested animation record.
    for animation in animations:
        if (
            isinstance(animation, dict)
            and animation.get("animationId") == animation_id
        ):
            return copy.deepcopy(animation)

    return None


def list_manifest_animations(manifest, skeleton_id=None):
    # Validate an optional skeleton filter.
    if skeleton_id is not None:
        if not isinstance(skeleton_id, str) or not skeleton_id.strip():
            raise ValueError("skeleton_id must be a non-empty string.")

    animations = _get_animation_registry(manifest)

    # Return independent copies of matching animation records.
    result = []

    for animation in animations:
        if not isinstance(animation, dict):
            continue

        if (
            skeleton_id is not None
            and animation.get("skeletonId") != skeleton_id
        ):
            continue

        result.append(copy.deepcopy(animation))

    return result
