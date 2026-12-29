
def find_manifest_material_references(manifest, material_id):
    """
    Find all known manifest references to a material.

    Supported reference locations:
    - geometry.meshes[].materialAssignments[].materialId
    - assetVersioning.versions[].snapshot.materialIds

    Returns reference records containing section, recordId, and field.
    The function does not modify the manifest.
    """

    # Validate the manifest root.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    # Validate the requested material ID.
    if not isinstance(material_id, str) or not material_id.strip():
        raise ValueError("material_id must be a non-empty string.")

    references = []

    # Inspect geometry for material assignments.
    geometry = manifest.get("geometry", {})

    if not isinstance(geometry, dict):
        raise ValueError("geometry must be an object.")

    meshes = geometry.get("meshes", [])

    if not isinstance(meshes, list):
        raise ValueError("geometry.meshes must be a list.")

    for mesh_index, mesh in enumerate(meshes):

        # Reject malformed mesh records.
        if not isinstance(mesh, dict):
            raise ValueError(
                "geometry.meshes[{}] must be an object.".format(mesh_index)
            )

        # Read the material assignments for this mesh.
        assignments = mesh.get("materialAssignments", [])

        if not isinstance(assignments, list):
            raise ValueError(
                "geometry.meshes[{}].materialAssignments must be a list."
                .format(mesh_index)
            )

        # Inspect each material assignment.
        for assignment_index, assignment in enumerate(assignments):

            # Reject malformed assignment records.
            if not isinstance(assignment, dict):
                raise ValueError(
                    "geometry.meshes[{}].materialAssignments[{}] "
                    "must be an object.".format(
                        mesh_index,
                        assignment_index
                    )
                )

            # Validate material IDs when the reference field is present.
            if "materialId" not in assignment:
                continue

            referenced_id = assignment["materialId"]

            if (
                not isinstance(referenced_id, str)
                or not referenced_id.strip()
            ):
                raise ValueError(
                    "geometry.meshes[{}].materialAssignments[{}].materialId "
                    "must be a non-empty string.".format(
                        mesh_index,
                        assignment_index
                    )
                )

            # Record assignments that reference the requested material.
            if referenced_id == material_id:
                references.append({
                    "section": "geometry.meshes.materialAssignments",
                    "recordId": mesh.get("meshId"),
                    "field": "materialId",
                })

    # Inspect version snapshots for historical material references.
    asset_versioning = manifest.get("assetVersioning", {})

    if not isinstance(asset_versioning, dict):
        raise ValueError("assetVersioning must be an object.")

    versions = asset_versioning.get("versions", [])

    if not isinstance(versions, list):
        raise ValueError("assetVersioning.versions must be a list.")

    for version_index, version in enumerate(versions):

        # Reject malformed version records.
        if not isinstance(version, dict):
            raise ValueError(
                "assetVersioning.versions[{}] must be an object.".format(
                    version_index
                )
            )

        # Validate the version snapshot.
        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            raise ValueError(
                "assetVersioning.versions[{}].snapshot must be an object."
                .format(version_index)
            )

        material_ids = snapshot.get("materialIds", [])

        if not isinstance(material_ids, list):
            raise ValueError(
                "assetVersioning.versions[{}].snapshot.materialIds "
                "must be a list.".format(version_index)
            )

        # Inspect each historical material reference.
        for material_index, referenced_id in enumerate(material_ids):

            if (
                not isinstance(referenced_id, str)
                or not referenced_id.strip()
            ):
                raise ValueError(
                    "assetVersioning.versions[{}].snapshot.materialIds[{}] "
                    "must be a non-empty string.".format(
                        version_index,
                        material_index
                    )
                )

            # Record historical references to the requested material.
            if referenced_id == material_id:
                references.append({
                    "section": "assetVersioning.versions.snapshot",
                    "recordId": version.get("versionId"),
                    "field": "materialIds",
                })

    return references
