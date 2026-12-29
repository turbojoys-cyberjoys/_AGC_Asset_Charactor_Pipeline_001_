
"""
Manifest Mesh Manager

Manages logical mesh records in a character manifest's geometry section.
Cross-reference validation is handled by ManifestReferenceValidator.
"""

import copy


def _get_mesh_registry(manifest):
    """Retrieve and validate the geometry mesh registry."""

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Validate the geometry section.
    geometry = manifest.get("geometry")
    if not isinstance(geometry, dict):
        raise ValueError("Manifest geometry must be a dictionary.")

    # Validate the logical mesh collection.
    meshes = geometry.get("meshes")
    if not isinstance(meshes, list):
        raise ValueError("Manifest geometry.meshes must be a list.")

    return meshes


def _validate_mesh_record(mesh_record):
    """Validate the required fields of a logical mesh record."""

    # Ensure the incoming record has the expected structure.
    if not isinstance(mesh_record, dict):
        raise TypeError("Mesh record must be a dictionary.")

    # Validate the mesh's stable identifier.
    mesh_id = mesh_record.get("meshId")
    if not isinstance(mesh_id, str) or not mesh_id.strip():
        raise ValueError("Mesh record meshId must be a non-empty string.")

    # Validate the source file reference.
    source_file_id = mesh_record.get("sourceFileId")
    if not isinstance(source_file_id, str) or not source_file_id.strip():
        raise ValueError(
            "Mesh record sourceFileId must be a non-empty string."
        )

    # Validate whether the mesh is intended for deformation.
    deformable = mesh_record.get("deformable")
    if not isinstance(deformable, bool):
        raise ValueError("Mesh record deformable must be a boolean.")


def register_manifest_mesh(manifest, mesh_record):
    """
    Register a new logical mesh record.

    The supplied record is copied before insertion.
    Returns an independent copy of the registered record.
    """

    # Validate the incoming mesh record before changing the manifest.
    _validate_mesh_record(mesh_record)

    # Retrieve the existing mesh registry.
    meshes = _get_mesh_registry(manifest)

    # Prevent duplicate logical mesh identifiers.
    mesh_id = mesh_record["meshId"]

    for existing_mesh in meshes:
        if not isinstance(existing_mesh, dict):
            raise ValueError(
                "Manifest mesh registry contains an invalid record."
            )

        if existing_mesh.get("meshId") == mesh_id:
            raise ValueError(
                "Mesh ID is already registered: {}".format(mesh_id)
            )

    # Store an independent copy of the incoming mesh record.
    registered_record = copy.deepcopy(mesh_record)
    meshes.append(registered_record)

    # Return a separate copy to protect the stored record.
    return copy.deepcopy(registered_record)


def get_manifest_mesh(manifest, mesh_id):
    """
    Retrieve a logical mesh record by mesh ID.

    Returns None when the requested ID is not registered.
    """

    # Validate the requested mesh identifier.
    if not isinstance(mesh_id, str) or not mesh_id.strip():
        raise ValueError("mesh_id must be a non-empty string.")

    # Retrieve the mesh registry before searching.
    meshes = _get_mesh_registry(manifest)

    # Return an independent copy of the matching record.
    for mesh_record in meshes:
        if not isinstance(mesh_record, dict):
            raise ValueError(
                "Manifest mesh registry contains an invalid record."
            )

        if mesh_record.get("meshId") == mesh_id:
            return copy.deepcopy(mesh_record)

    return None


def list_manifest_meshes(manifest, deformable=None):
    """
    Return registered logical mesh records.

    When deformable is supplied, only meshes with the matching
    deformable value are returned.
    """

    # Validate the optional deformable filter.
    if deformable is not None and not isinstance(deformable, bool):
        raise ValueError("deformable must be a boolean or None.")

    # Retrieve the mesh registry.
    meshes = _get_mesh_registry(manifest)

    # Build a separate result collection.
    result = []

    for mesh_record in meshes:
        if not isinstance(mesh_record, dict):
            raise ValueError(
                "Manifest mesh registry contains an invalid record."
            )

        # Apply the deformable filter when one was requested.
        if (
            deformable is not None
            and mesh_record.get("deformable") != deformable
        ):
            continue

        result.append(copy.deepcopy(mesh_record))

    return result
