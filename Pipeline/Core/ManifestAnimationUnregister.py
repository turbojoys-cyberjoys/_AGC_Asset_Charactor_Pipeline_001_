
import copy

from ManifestAnimationManager import _get_animation_registry
from ManifestAnimationReferenceQuery import (
    find_manifest_animation_references,
)


def unregister_manifest_animation(manifest, animation_id):
    # Validate the manifest root and requested logical identifier.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    if not isinstance(animation_id, str) or not animation_id.strip():
        raise ValueError("animation_id must be a non-empty string.")

    animations = _get_animation_registry(manifest)

    # Locate the requested record and reject duplicate identifiers.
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

    # Prevent removal while a version snapshot references this animation.
    references = find_manifest_animation_references(
        manifest,
        animation_id,
    )

    if references:
        raise ValueError(
            "Cannot unregister animation '{}': it is still referenced.".format(
                animation_id
            )
        )

    # Remove only the logical animation record.
    updated_manifest = copy.deepcopy(manifest)
    updated_animations = updated_manifest["animations"]

    del updated_animations[matching_indices[0]]

    return updated_manifest
