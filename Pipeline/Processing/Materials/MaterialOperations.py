"""Standard material processing operation definitions."""

from Pipeline.Processing.Materials.MaterialOperationContract import (
    MaterialOperationContract,
)


# Keep standard operation identifiers in one central location.
SET_MATERIAL_PROPERTIES = "SetMaterialProperties"
ASSIGN_TEXTURE = "AssignTexture"
REMOVE_TEXTURE_ASSIGNMENT = "RemoveTextureAssignment"
SET_MATERIAL_PARAMETER = "SetMaterialParameter"
RENAME_MATERIAL = "RenameMaterial"
COPY_MATERIAL_PROPERTIES = "CopyMaterialProperties"


STANDARD_MATERIAL_OPERATIONS = (
    SET_MATERIAL_PROPERTIES,
    ASSIGN_TEXTURE,
    REMOVE_TEXTURE_ASSIGNMENT,
    SET_MATERIAL_PARAMETER,
    RENAME_MATERIAL,
    COPY_MATERIAL_PROPERTIES,
)


def create_set_material_properties_contract():
    """Create the contract for applying a group of material properties."""

    return MaterialOperationContract(
        required_parameters=("properties",),
        optional_parameters=("replaceExisting",),
    )


def create_assign_texture_contract():
    """Create the contract for assigning a texture to a material slot."""

    return MaterialOperationContract(
        required_parameters=("textureId", "textureSlot"),
        optional_parameters=("uvSetId",),
    )


def create_remove_texture_assignment_contract():
    """Create the contract for removing a texture assignment."""

    return MaterialOperationContract(
        required_parameters=("textureSlot",),
    )


def create_set_material_parameter_contract():
    """Create the contract for setting an individual material parameter."""

    return MaterialOperationContract(
        required_parameters=("parameterName", "value"),
    )


def create_rename_material_contract():
    """Create the contract for renaming a material."""

    return MaterialOperationContract(
        required_parameters=("name",),
    )


def create_copy_material_properties_contract():
    """Create the contract for copying selected material properties."""

    return MaterialOperationContract(
        required_parameters=("sourceMaterialId", "propertyNames"),
        optional_parameters=("overwriteExisting",),
    )


def create_standard_material_operation_contracts():
    """Return contracts for all standard material operations."""

    return {
        SET_MATERIAL_PROPERTIES:
            create_set_material_properties_contract(),

        ASSIGN_TEXTURE:
            create_assign_texture_contract(),

        REMOVE_TEXTURE_ASSIGNMENT:
            create_remove_texture_assignment_contract(),

        SET_MATERIAL_PARAMETER:
            create_set_material_parameter_contract(),

        RENAME_MATERIAL:
            create_rename_material_contract(),

        COPY_MATERIAL_PROPERTIES:
            create_copy_material_properties_contract(),
    }