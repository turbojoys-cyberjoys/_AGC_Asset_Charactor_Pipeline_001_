
import copy

from ManifestMeshManager import _get_mesh_registry
from ManifestMeshReferenceQuery import find_manifest_mesh_references


def unregister_manifest_mesh(manifest, mesh_id):
    """
    Remove a mesh record from the manifest registry.

    The mesh cannot be removed while known manifest references exist.

    This function only removes the registry record.
    It does not delete the physical mesh file.

    Returns a deep copy of the removed mesh record.
    """

    # Validate the manifest root before accessing the mesh registry.
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be a dictionary.")

    # Validate the requested mesh ID before accessing the registry.
    if not isinstance(mesh_id, str) or not mesh_id.strip():
        raise ValueError("mesh_id must be a non-empty string.")

    # Locate the mesh registry using the shared registry validation.
    meshes = _get_mesh_registry(manifest)

    # Find all matching records so duplicate IDs cannot cause ambiguity.
    matching_indices = [
        index
        for index, mesh in enumerate(meshes)
        if isinstance(mesh, dict) and mesh.get("meshId") == mesh_id
    ]

    # Reject removal when the requested mesh does not exist.
    if not matching_indices:
        raise ValueError("Mesh not found: {}".format(mesh_id))

    # Reject an ambiguous registry containing duplicate mesh IDs.
    if len(matching_indices) > 1:
        raise ValueError(
            "Cannot unregister mesh '{}': duplicate mesh IDs exist."
            .format(mesh_id)
        )

    # Check all known manifest locations before removing the mesh.
    references = find_manifest_mesh_references(manifest, mesh_id)

    # Preserve the mesh whenever another manifest record depends on it.
    if references:
        reference_descriptions = [
            "{} [{}]".format(
                reference["section"],
                reference["recordId"]
            )
            for reference in references
        ]

        raise ValueError(
            "Cannot unregister mesh '{}': it is still referenced by: {}"
            .format(mesh_id, ", ".join(reference_descriptions))
        )

    # Preserve an independent copy of the record being removed.
    removed_mesh = copy.deepcopy(meshes[matching_indices[0]])

    # Remove only the manifest registry entry.
    # The physical source file remains untouched.
    del meshes[matching_indices[0]]

    return removed_mesh
