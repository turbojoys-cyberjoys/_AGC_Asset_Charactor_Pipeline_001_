
import copy

from ManifestTextureManager import (
    _get_texture_registry,
    _validate_texture_record,
)


def update_manifest_texture(manifest, texture_id, updates):
    # Validate the target logical texture identifier.
    if not isinstance(texture_id, str) or not texture_id.strip():
        raise ValueError("texture_id must be a non-empty string.")

    # Validate the update payload before processing the record.
    if not isinstance(updates, dict):
        raise ValueError("updates must be a dictionary.")

    if "textureId" in updates and updates["textureId"] != texture_id:
        raise ValueError("textureId cannot be changed.")

    textures = _get_texture_registry(manifest)

    # Locate the target record and reject duplicate identifiers.
    matching_indices = [
        index
        for index, record in enumerate(textures)
        if isinstance(record, dict)
        and record.get("textureId") == texture_id
    ]

    if not matching_indices:
        raise ValueError("Texture does not exist: {}".format(texture_id))

    if len(matching_indices) > 1:
        raise ValueError("Duplicate textureId found: {}".format(texture_id))

    index = matching_indices[0]

    # Build and validate the updated record without changing the original.
    updated_record = copy.deepcopy(textures[index])

    for key, value in updates.items():
        if key == "textureId":
            continue

        updated_record[key] = copy.deepcopy(value)

    _validate_texture_record(updated_record)

    # Commit the validated record atomically.
    textures[index] = copy.deepcopy(updated_record)

    return copy.deepcopy(updated_record)
