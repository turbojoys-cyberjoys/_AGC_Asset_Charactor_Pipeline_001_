
def find_manifest_mesh_references(manifest, mesh_id):
    """
    Find all known references to a mesh ID in the manifest.

    Scans:
    - rig.meshBindings[].meshId
    - assetVersioning.versions[].snapshot.meshIds

    Returns a list of dictionaries containing:
    section, recordId, and field.

    This function is read-only and does not modify the manifest.
    """

    # Validate the manifest root before inspecting its sections.
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be a dictionary.")

    # Validate the requested mesh ID.
    if not isinstance(mesh_id, str) or not mesh_id.strip():
        raise ValueError("mesh_id must be a non-empty string.")

    references = []

    # Inspect mesh bindings for references to the requested mesh.
    if "rig" in manifest:
        rig = manifest["rig"]

        if not isinstance(rig, dict):
            raise ValueError("manifest.rig must be a dictionary.")

        if "meshBindings" in rig:
            mesh_bindings = rig["meshBindings"]

            if not isinstance(mesh_bindings, list):
                raise ValueError("manifest.rig.meshBindings must be a list.")

            # Validate each binding record before checking its mesh reference.
            for index, binding in enumerate(mesh_bindings):
                if not isinstance(binding, dict):
                    raise ValueError(
                        "manifest.rig.meshBindings[{}] must be a dictionary."
                        .format(index)
                    )

                # Record the binding when it references the requested mesh.
                if binding.get("meshId") == mesh_id:
                    references.append({
                        "section": "rig.meshBindings",
                        "recordId": binding.get("skeletonId"),
                        "field": "meshId"
                    })

    # Inspect version snapshots for references to the requested mesh.
    if "assetVersioning" in manifest:
        asset_versioning = manifest["assetVersioning"]

        if not isinstance(asset_versioning, dict):
            raise ValueError(
                "manifest.assetVersioning must be a dictionary."
            )

        if "versions" in asset_versioning:
            versions = asset_versioning["versions"]

            if not isinstance(versions, list):
                raise ValueError(
                    "manifest.assetVersioning.versions must be a list."
                )

            # Inspect each version record independently.
            for index, version in enumerate(versions):
                if not isinstance(version, dict):
                    raise ValueError(
                        "manifest.assetVersioning.versions[{}] "
                        "must be a dictionary.".format(index)
                    )

                # Skip versions without a snapshot.
                if "snapshot" not in version:
                    continue

                snapshot = version["snapshot"]

                # Validate the snapshot before reading its mesh references.
                if not isinstance(snapshot, dict):
                    raise ValueError(
                        "manifest.assetVersioning.versions[{}].snapshot "
                        "must be a dictionary.".format(index)
                    )

                if "meshIds" not in snapshot:
                    continue

                mesh_ids = snapshot["meshIds"]

                if not isinstance(mesh_ids, list):
                    raise ValueError(
                        "manifest.assetVersioning.versions[{}].snapshot."
                        "meshIds must be a list.".format(index)
                    )

                # Record the version when its snapshot contains this mesh.
                if mesh_id in mesh_ids:
                    references.append({
                        "section": "assetVersioning.versions.snapshot",
                        "recordId": version.get("versionId"),
                        "field": "snapshot.meshIds"
                    })

    return references
