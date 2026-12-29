
import copy


def _get_texture_registry(manifest):
    # Validate the manifest root before accessing its texture registry.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Ensure the texture registry exists and has the expected type.
    textures = manifest.get("textures")

    if not isinstance(textures, list):
        raise ValueError("Manifest textures must be a list.")

    return textures


def _validate_texture_record(texture_record):
    # Ensure the incoming texture record is an object.
    if not isinstance(texture_record, dict):
        raise ValueError("Texture record must be a dictionary.")

    # Validate the required logical texture identifier.
    texture_id = texture_record.get("textureId")

    if not isinstance(texture_id, str) or not texture_id.strip():
        raise ValueError("Texture record requires a non-empty textureId.")


def register_manifest_texture(manifest, texture_record):
    # Validate the incoming record before modifying the manifest.
    _validate_texture_record(texture_record)

    textures = _get_texture_registry(manifest)

    texture_id = texture_record["textureId"]

    # Reject duplicate logical texture identifiers.
    for existing in textures:
        if isinstance(existing, dict) and existing.get("textureId") == texture_id:
            raise ValueError("Texture already exists: {}".format(texture_id))

    # Store a deep copy to prevent external mutation of manifest data.
    stored_record = copy.deepcopy(texture_record)
    textures.append(stored_record)

    return copy.deepcopy(stored_record)


def get_manifest_texture(manifest, texture_id):
    # Validate the requested logical identifier.
    if not isinstance(texture_id, str) or not texture_id.strip():
        raise ValueError("texture_id must be a non-empty string.")

    textures = _get_texture_registry(manifest)

    # Locate the requested texture record.
    for texture in textures:
        if isinstance(texture, dict) and texture.get("textureId") == texture_id:
            return copy.deepcopy(texture)

    return None


def list_manifest_textures(manifest, channel=None):
    # Validate an optional channel filter.
    if channel is not None:
        if not isinstance(channel, str) or not channel.strip():
            raise ValueError("channel must be a non-empty string.")

    textures = _get_texture_registry(manifest)

    # Return independent copies of matching records.
    result = []

    for texture in textures:
        if not isinstance(texture, dict):
            continue

        if channel is not None and texture.get("channel") != channel:
            continue

        result.append(copy.deepcopy(texture))

    return result
