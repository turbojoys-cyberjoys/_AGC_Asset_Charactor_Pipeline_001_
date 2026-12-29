
"""Standard operation contracts for character asset export."""

from Pipeline.Processing.Export.ExportOperationContract import (
    ExportOperationContract
)


# Define the standard export operation identifiers.
VALIDATE_EXPORT = "ValidateExport"
PREPARE_EXPORT = "PrepareExport"
EXPORT_GEOMETRY = "ExportGeometry"
EXPORT_RIG = "ExportRig"
EXPORT_ANIMATIONS = "ExportAnimations"
EXPORT_MATERIALS = "ExportMaterials"
EXPORT_TEXTURES = "ExportTextures"
VALIDATE_EXPORT_OUTPUT = "ValidateExportOutput"
PACKAGE_EXPORT = "PackageExport"


# Validate prerequisites before starting an export.
def create_validate_export_contract():
    return ExportOperationContract(
        operation=VALIDATE_EXPORT,
        optional_parameters=(
            "strict",
            "validateSourceFiles",
            "validateTarget"
        )
    )


# Select the character components to prepare for export.
def create_prepare_export_contract():
    return ExportOperationContract(
        operation=PREPARE_EXPORT,
        optional_parameters=(
            "includeMeshes",
            "includeSkeleton",
            "includeAnimations",
            "includeMaterials",
            "includeTextures"
        )
    )


# Define optional geometry export selection and LOD behavior.
def create_export_geometry_contract():
    return ExportOperationContract(
        operation=EXPORT_GEOMETRY,
        optional_parameters=(
            "meshIds",
            "includeLODs"
        )
    )


# Define optional rig and skinning export behavior.
def create_export_rig_contract():
    return ExportOperationContract(
        operation=EXPORT_RIG,
        optional_parameters=(
            "includeSkinning",
            "includeBlendShapes"
        )
    )


# Define optional animation export selection and baking behavior.
def create_export_animations_contract():
    return ExportOperationContract(
        operation=EXPORT_ANIMATIONS,
        optional_parameters=(
            "animationIds",
            "bakeAnimation",
            "sampleRate"
        )
    )


# Define optional material export selection and texture references.
def create_export_materials_contract():
    return ExportOperationContract(
        operation=EXPORT_MATERIALS,
        optional_parameters=(
            "materialIds",
            "includeTextures"
        )
    )


# Define optional texture export selection and output constraints.
def create_export_textures_contract():
    return ExportOperationContract(
        operation=EXPORT_TEXTURES,
        optional_parameters=(
            "textureIds",
            "preserveColorSpace",
            "maxTextureSize"
        )
    )


# Validate the files produced by an export operation.
def create_validate_export_output_contract():
    return ExportOperationContract(
        operation=VALIDATE_EXPORT_OUTPUT,
        optional_parameters=(
            "verifyFiles",
            "verifyPaths",
            "verifyFormats"
        )
    )


# Package the exported files into a named deliverable.
def create_package_export_contract():
    return ExportOperationContract(
        operation=PACKAGE_EXPORT,
        required_parameters=(
            "packageName",
        ),
        optional_parameters=(
            "includeDependencies",
            "overwriteExisting"
        )
    )


# Return a fresh collection of all standard export contracts.
def create_standard_export_operation_contracts():
    return {
        VALIDATE_EXPORT: create_validate_export_contract(),
        PREPARE_EXPORT: create_prepare_export_contract(),
        EXPORT_GEOMETRY: create_export_geometry_contract(),
        EXPORT_RIG: create_export_rig_contract(),
        EXPORT_ANIMATIONS: create_export_animations_contract(),
        EXPORT_MATERIALS: create_export_materials_contract(),
        EXPORT_TEXTURES: create_export_textures_contract(),
        VALIDATE_EXPORT_OUTPUT: create_validate_export_output_contract(),
        PACKAGE_EXPORT: create_package_export_contract()
    }
