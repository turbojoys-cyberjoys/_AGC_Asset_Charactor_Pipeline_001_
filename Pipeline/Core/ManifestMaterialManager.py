
import copy


def _get_material_registry(manifest):
    """
    Retrieve and validate the manifest material registry.
    """

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise TypeError("manifest must be a dictionary.")

    # Ensure the material collection exists with the expected structure.
    materials = manifest.get("materials")

    if not isinstance(materials, list):
        raise ValueError("manifest materials must be a list.")

    return materials


def _validate_material_record(material_record):
    """
    Validate the required fields of a material record.
    """

    # Ensure the material record is a dictionary.
    if not isinstance(material_record, dict):
        raise TypeError("material_record must be a dictionary.")

    # Validate the required material ID.
    material_id = material_record.get("materialId")

    if not isinstance(material_id, str) or not material_id.strip():
        raise ValueError(
            "Material materialId must be a non-empty string."
        )


def register_manifest_material(manifest, material_record):
    """
    Register a new material record in the manifest.

    Returns a deep copy of the registered material record.
    """

    # Validate the incoming material record.
    _validate_material_record(material_record)

    # Locate the material registry.
    materials = _get_material_registry(manifest)

    # Prevent duplicate material IDs.
    material_id = material_record["materialId"]

    for existing_material in materials:
        if (
            isinstance(existing_material, dict)
            and existing_material.get("materialId") == material_id
        ):
            raise ValueError(
                "Material already exists: {}".format(material_id)
            )

    # Create an independent copy before registering the material.
    registered_material = copy.deepcopy(material_record)

    # Add the new material record to the registry.
    materials.append(registered_material)

    # Return an independent copy to the caller.
    return copy.deepcopy(registered_material)


def get_manifest_material(manifest, material_id):
    """
    Retrieve a material record by its material ID.

    Returns a deep copy of the record, or None if it does not exist.
    """

    # Validate the requested material ID.
    if not isinstance(material_id, str) or not material_id.strip():
        raise ValueError("material_id must be a non-empty string.")

    # Locate the material registry.
    materials = _get_material_registry(manifest)

    # Find the requested material record.
    for material in materials:
        if (
            isinstance(material, dict)
            and material.get("materialId") == material_id
        ):
            return copy.deepcopy(material)

    # Return None when the material does not exist.
    return None


def list_manifest_materials(manifest):
    """
    Retrieve all material records from the manifest.

    Returns a list of independent deep copies.
    """

    # Locate the material registry.
    materials = _get_material_registry(manifest)

    # Return independent copies without exposing internal records.
    return copy.deepcopy(materials)
