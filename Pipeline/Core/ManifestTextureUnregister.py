
import copy

from ManifestTextureManager import _get_texture_registry
from ManifestTextureReferenceQuery import (
    find_manifest_texture_references,
)


def unregister_manifest_texture(manifest, texture_id):
    # Validate the manifest root and requested logical identifier.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    if not isinstance(texture_id, str) or not texture_id.strip():
        raise ValueError("texture_id must be a non-empty string.")

    textures = _get_texture_registry(manifest)

    # Locate the requested record and reject duplicate identifiers.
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

    # Prevent removal while another manifest record references the texture.
    references = find_manifest_texture_references(manifest, texture_id)

    if references:
        raise ValueError(
            "Cannot unregister texture '{}': it is still referenced.".format(
                texture_id
            )
        )

    # Remove only the logical registry record.
    updated_manifest = copy.deepcopy(manifest)
    updated_textures = updated_manifest["textures"]

    del updated_textures[matching_indices[0]]

    return updated_manifest
