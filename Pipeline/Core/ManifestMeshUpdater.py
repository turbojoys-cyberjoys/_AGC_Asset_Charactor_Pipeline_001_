
import copy

from ManifestMeshManager import (
    _get_mesh_registry,
    _validate_mesh_record,
)


def update_manifest_mesh(manifest, mesh_id, updates):
    """
    Update selected fields in an existing mesh record.

    The mesh ID is immutable. Updates are applied to a temporary copy,
    validated, and committed only after all checks succeed.

    Returns a deep copy of the updated mesh record.
    """

    # Validate the requested mesh ID.
    if not isinstance(mesh_id, str) or not mesh_id.strip():
        raise ValueError("mesh_id must be a non-empty string.")

    # Validate the update payload before accessing the registry.
    if not isinstance(updates, dict):
        raise TypeError("updates must be a dictionary.")

    # Prevent callers from changing the identity of an existing mesh.
    if "meshId" in updates:
        raise ValueError("meshId is immutable and cannot be updated.")

    # Locate the mesh registry using the shared registry validation.
    meshes = _get_mesh_registry(manifest)

    # Find the target mesh record.
    target_mesh = None

    for mesh in meshes:
        if isinstance(mesh, dict) and mesh.get("meshId") == mesh_id:
            target_mesh = mesh
            break

    # Reject updates for meshes that do not exist.
    if target_mesh is None:
        raise ValueError("Mesh not found: {}".format(mesh_id))

    # Create a temporary copy so failed updates cannot modify the manifest.
    updated_mesh = copy.deepcopy(target_mesh)

    # Apply the requested fields to the temporary record.
    updated_mesh.update(copy.deepcopy(updates))

    # Validate the complete merged record before committing it.
    _validate_mesh_record(updated_mesh)

    # Commit the update only after validation succeeds.
    target_mesh.clear()
    target_mesh.update(updated_mesh)

    # Return an independent copy of the updated record.
    return copy.deepcopy(target_mesh)
