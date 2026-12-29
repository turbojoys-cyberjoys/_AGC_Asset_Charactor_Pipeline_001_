
import copy

from ManifestMaterialManager import (
    _get_material_registry,
    _validate_material_record,
)


def update_manifest_material(manifest, material_id, updates):
    """
    Update selected fields in an existing material record.

    The material ID is immutable. Updates are validated on a temporary copy
    and committed only after validation succeeds.
    """

    # Validate the requested material ID.
    if not isinstance(material_id, str) or not material_id.strip():
        raise ValueError("material_id must be a non-empty string.")

    # Validate the update payload.
    if not isinstance(updates, dict):
        raise TypeError("updates must be a dictionary.")

    # Prevent changes to the material's identity.
    if "materialId" in updates:
        raise ValueError("materialId is immutable and cannot be updated.")

    # Locate the material registry.
    materials = _get_material_registry(manifest)

    # Find the requested material record.
    target_material = None

    for material in materials:
        if (
            isinstance(material, dict)
            and material.get("materialId") == material_id
        ):
            target_material = material
            break

    # Reject updates when the material does not exist.
    if target_material is None:
        raise ValueError("Material not found: {}".format(material_id))

    # Create a temporary copy to protect the original record.
    updated_material = copy.deepcopy(target_material)

    # Apply updates to the temporary record.
    updated_material.update(copy.deepcopy(updates))

    # Validate the complete merged material record.
    _validate_material_record(updated_material)

    # Commit only after all validation succeeds.
    target_material.clear()
    target_material.update(updated_material)

    # Return an independent copy of the updated record.
    return copy.deepcopy(target_material)
