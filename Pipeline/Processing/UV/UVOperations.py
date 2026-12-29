
"""Standard operation catalogue for common UV processing.""" 

from Pipeline.Processing.UV.UVOperationContract import (
    UVOperationContract,
)


# Keep operation identifiers centralized so callers and DCC adapters
# use the same names when registering UV processing handlers.
GENERATE_PLANAR_UVS = "GeneratePlanarUVs"
GENERATE_BOX_UVS = "GenerateBoxUVs"
GENERATE_CYLINDRICAL_UVS = "GenerateCylindricalUVs"
GENERATE_SPHERICAL_UVS = "GenerateSphericalUVs"
UNWRAP_UVS = "UnwrapUVs"
PACK_UV_ISLANDS = "PackUVIslands"
NORMALIZE_UVS = "NormalizeUVs"
TRANSFORM_UVS = "TransformUVs"


def create_generate_planar_uvs_contract():
    """Create the parameter contract for planar UV projection."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "projectionAxis",
            "projectionOrigin",
            "projectionScale",
            "normalize",
        ),
    )


def create_generate_box_uvs_contract():
    """Create the parameter contract for box UV projection."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "projectionAxis",
            "projectionScale",
            "normalize",
        ),
    )


def create_generate_cylindrical_uvs_contract():
    """Create the parameter contract for cylindrical UV projection."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "projectionAxis",
            "seamAngle",
            "normalize",
        ),
    )


def create_generate_spherical_uvs_contract():
    """Create the parameter contract for spherical UV projection."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "projectionAxis",
            "seamAngle",
            "normalize",
        ),
    )


def create_unwrap_uvs_contract():
    """Create the parameter contract for UV unwrapping."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "method",
            "angleThreshold",
            "islandMargin",
        ),
    )


def create_pack_uv_islands_contract():
    """Create the parameter contract for UV island packing."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "resolution",
            "padding",
            "allowRotation",
            "normalize",
        ),
    )


def create_normalize_uvs_contract():
    """Create the parameter contract for UV coordinate normalization."""

    return UVOperationContract(
        required_parameters=("uvSetId",),
        optional_parameters=(
            "targetMin",
            "targetMax",
            "preserveAspectRatio",
        ),
    )


def create_transform_uvs_contract():
    """Create the parameter contract for UV coordinate transformation."""

    return UVOperationContract(
        required_parameters=("uvSetId", "transform"),
        optional_parameters=("pivot",),
    )


def create_standard_uv_operation_contracts():
    """Create fresh contracts for all standard UV operations."""

    # Build a new contract instance for each operation so callers can
    # safely maintain independent processor registrations.
    return {
        GENERATE_PLANAR_UVS: create_generate_planar_uvs_contract(),
        GENERATE_BOX_UVS: create_generate_box_uvs_contract(),
        GENERATE_CYLINDRICAL_UVS:
            create_generate_cylindrical_uvs_contract(),
        GENERATE_SPHERICAL_UVS:
            create_generate_spherical_uvs_contract(),
        UNWRAP_UVS: create_unwrap_uvs_contract(),
        PACK_UV_ISLANDS: create_pack_uv_islands_contract(),
        NORMALIZE_UVS: create_normalize_uvs_contract(),
        TRANSFORM_UVS: create_transform_uvs_contract(),
    }
