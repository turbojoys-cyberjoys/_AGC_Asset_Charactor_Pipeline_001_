
def find_manifest_texture_references(manifest, texture_id):
    # Validate the requested logical texture identifier.
    if not isinstance(texture_id, str) or not texture_id.strip():
        raise ValueError("texture_id must be a non-empty string.")

    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    references = []

    # Inspect material texture bindings.
    materials = manifest.get("materials", [])

    if not isinstance(materials, list):
        raise ValueError("Manifest materials must be a list.")

    for material in materials:
        if not isinstance(material, dict):
            raise ValueError("Material record must be a dictionary.")

        material_id = material.get("materialId")

        if not isinstance(material_id, str) or not material_id.strip():
            raise ValueError("Material record requires a valid materialId.")

        bindings = material.get("textureBindings", {})

        if not isinstance(bindings, dict):
            raise ValueError(
                "Material textureBindings must be a dictionary."
            )

        # Match the requested ID against each material channel binding.
        for channel, bound_texture_id in bindings.items():
            if not isinstance(bound_texture_id, str):
                raise ValueError(
                    "Material texture binding values must be strings."
                )

            if bound_texture_id == texture_id:
                references.append({
                    "section": "materials.textureBindings",
                    "recordId": material_id,
                    "field": "textureBindings.{}".format(channel),
                })

    # Inspect historical and current version snapshots.
    asset_versioning = manifest.get("assetVersioning", {})

    if not isinstance(asset_versioning, dict):
        raise ValueError("assetVersioning must be a dictionary.")

    versions = asset_versioning.get("versions", [])

    if not isinstance(versions, list):
        raise ValueError("assetVersioning.versions must be a list.")

    for version in versions:
        if not isinstance(version, dict):
            raise ValueError("Version record must be a dictionary.")

        version_id = version.get("versionId")

        if not isinstance(version_id, str) or not version_id.strip():
            raise ValueError("Version record requires a valid versionId.")

        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            raise ValueError("Version snapshot must be a dictionary.")

        texture_ids = snapshot.get("textureIds", [])

        if not isinstance(texture_ids, list):
            raise ValueError("Snapshot textureIds must be a list.")

        # Record a reference when the snapshot contains this texture ID.
        if texture_id in texture_ids:
            references.append({
                "section": "assetVersioning.versions.snapshot",
                "recordId": version_id,
                "field": "textureIds",
            })

    return references
