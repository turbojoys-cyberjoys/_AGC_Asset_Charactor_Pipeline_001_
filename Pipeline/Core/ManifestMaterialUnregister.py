
import copy

from ManifestMaterialManager import _get_material_registry
from ManifestMaterialReferenceQuery import (
    find_manifest_material_references,
)


def unregister_manifest_material(manifest, material_id):
    """
    Remove an unreferenced material record from the manifest.

    The operation removes only the manifest registry record.
    It does not delete physical material or texture files.

    Returns an independent copy of the updated manifest.
    """

    # Validate the manifest root.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    # Validate the requested material ID.
    if not isinstance(material_id, str) or not material_id.strip():
        raise ValueError("material_id must be a non-empty string.")

    # Locate the material registry.
    materials = _get_material_registry(manifest)

    # Find all matching material records.
    matching_indices = []

    for index, material in enumerate(materials):
        if (
            isinstance(material, dict)
            and material.get("materialId") == material_id
        ):
            matching_indices.append(index)

    # Reject materials that do not exist.
    if not matching_indices:
        raise ValueError("Material not found: {}".format(material_id))

    # Reject duplicate IDs rather than removing an arbitrary record.
    if len(matching_indices) > 1:
        raise ValueError(
            "Duplicate material ID found: {}".format(material_id)
        )

    # Check current mesh assignments and historical version references.
    references = find_manifest_material_references(
        manifest,
        material_id
    )

    # Prevent removal while any known reference remains.
    if references:
        reference_details = ", ".join(
            "{} ({})".format(
                reference["section"],
                reference.get("recordId")
            )
            for reference in references
        )

        raise ValueError(
            "Cannot unregister material '{}': it is still referenced by: {}"
            .format(material_id, reference_details)
        )

    # Create an independent copy before modifying the registry.
    updated_manifest = copy.deepcopy(manifest)

    # Locate the material registry in the copied manifest.
    updated_materials = _get_material_registry(updated_manifest)

    # Remove only the material registry record.
    updated_materials.pop(matching_indices[0])

    # Return the updated manifest without modifying the original.
    return updated_manifest
