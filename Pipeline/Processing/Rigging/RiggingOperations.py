
"""Standard operation catalogue for common rigging processing."""

from Pipeline.Processing.Rigging.RiggingOperationContract import (
    RiggingOperationContract,
)


# Centralize operation identifiers for common callers and DCC adapters.
VALIDATE_SKELETON = "ValidateSkeleton"
MAP_SKELETON_TO_CANONICAL = "MapSkeletonToCanonical"
BIND_MESH = "BindMesh"
UNBIND_MESH = "UnbindMesh"
CONFIGURE_SKINNING = "ConfigureSkinning"
NORMALIZE_SKIN_WEIGHTS = "NormalizeSkinWeights"
LIMIT_SKIN_INFLUENCES = "LimitSkinInfluences"
TRANSFER_SKIN_WEIGHTS = "TransferSkinWeights"


def create_validate_skeleton_contract():
    """Create the parameter contract for skeleton validation."""

    return RiggingOperationContract(
        optional_parameters=(
            "strict",
            "validateHierarchy",
            "validateNaming",
        ),
    )


def create_map_skeleton_to_canonical_contract():
    """Create the parameter contract for canonical skeleton mapping."""

    return RiggingOperationContract(
        required_parameters=("targetProfileId",),
        optional_parameters=(
            "mappingRules",
            "allowUnmappedBones",
        ),
    )


def create_bind_mesh_contract():
    """Create the parameter contract for mesh binding."""

    return RiggingOperationContract(
        optional_parameters=(
            "weightMode",
            "maxInfluences",
            "normalizeWeights",
        ),
    )


def create_unbind_mesh_contract():
    """Create the parameter contract for removing a mesh binding."""

    return RiggingOperationContract(
        optional_parameters=("preserveWeights",),
    )


def create_configure_skinning_contract():
    """Create the parameter contract for skinning configuration."""

    return RiggingOperationContract(
        required_parameters=("weightMode",),
        optional_parameters=(
            "maxInfluences",
            "normalizeWeights",
        ),
    )


def create_normalize_skin_weights_contract():
    """Create the parameter contract for skin-weight normalization."""

    return RiggingOperationContract(
        optional_parameters=(
            "tolerance",
            "zeroWeightPolicy",
        ),
    )


def create_limit_skin_influences_contract():
    """Create the parameter contract for limiting bone influences."""

    return RiggingOperationContract(
        required_parameters=("maxInfluences",),
        optional_parameters=(
            "preserveTotalWeight",
            "zeroWeightPolicy",
        ),
    )


def create_transfer_skin_weights_contract():
    """Create the parameter contract for transferring skin weights."""

    return RiggingOperationContract(
        required_parameters=("sourceMeshId",),
        optional_parameters=(
            "method",
            "maxDistance",
            "normalizeWeights",
        ),
    )


def create_standard_rigging_operation_contracts():
    """Create fresh contracts for all standard rigging operations."""

    # Give each operation an independent contract instance.
    return {
        VALIDATE_SKELETON: create_validate_skeleton_contract(),
        MAP_SKELETON_TO_CANONICAL:
            create_map_skeleton_to_canonical_contract(),
        BIND_MESH: create_bind_mesh_contract(),
        UNBIND_MESH: create_unbind_mesh_contract(),
        CONFIGURE_SKINNING: create_configure_skinning_contract(),
        NORMALIZE_SKIN_WEIGHTS:
            create_normalize_skin_weights_contract(),
        LIMIT_SKIN_INFLUENCES:
            create_limit_skin_influences_contract(),
        TRANSFER_SKIN_WEIGHTS:
            create_transfer_skin_weights_contract(),
    }
