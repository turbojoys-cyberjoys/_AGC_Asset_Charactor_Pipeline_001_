
from Pipeline.Processing.Animation.AnimationOperationContract import (
    AnimationOperationContract,
)


# Standard animation operation names.
VALIDATE_ANIMATION = "ValidateAnimation"
RETARGET_ANIMATION = "RetargetAnimation"
SET_ANIMATION_FRAME_RANGE = "SetAnimationFrameRange"
SET_ANIMATION_FRAME_RATE = "SetAnimationFrameRate"
CONFIGURE_ANIMATION_LOOP = "ConfigureAnimationLoop"
CONFIGURE_ROOT_MOTION = "ConfigureRootMotion"
RENAME_ANIMATION = "RenameAnimation"
DUPLICATE_ANIMATION = "DuplicateAnimation"


def create_validate_animation_contract():
    # Validation options are optional because the handler can provide defaults.
    return AnimationOperationContract(
        optional_parameters=[
            "strict",
            "validateFrameRange",
            "validateSkeletonReference",
            "validateRootMotion",
        ]
    )


def create_retarget_animation_contract():
    # Retargeting must identify the destination skeleton.
    return AnimationOperationContract(
        required_parameters=[
            "targetSkeletonId",
        ],
        optional_parameters=[
            "mappingRules",
            "allowUnmappedBones",
        ],
    )


def create_set_animation_frame_range_contract():
    # Both ends of the requested frame range are required.
    return AnimationOperationContract(
        required_parameters=[
            "startFrame",
            "endFrame",
        ],
        optional_parameters=[
            "preserveDuration",
        ],
    )


def create_set_animation_frame_rate_contract():
    # The target frame rate is required for a frame-rate change.
    return AnimationOperationContract(
        required_parameters=[
            "frameRate",
        ],
        optional_parameters=[
            "resample",
        ],
    )


def create_configure_animation_loop_contract():
    # Loop configuration must explicitly state whether looping is enabled.
    return AnimationOperationContract(
        required_parameters=[
            "loop",
        ],
        optional_parameters=[
            "loopStartFrame",
            "loopEndFrame",
        ],
    )


def create_configure_root_motion_contract():
    # Root-motion mode is required; extraction details are optional.
    return AnimationOperationContract(
        required_parameters=[
            "mode",
        ],
        optional_parameters=[
            "rootBone",
            "extractTranslation",
            "extractRotation",
        ],
    )


def create_rename_animation_contract():
    # Renaming requires the new animation name.
    return AnimationOperationContract(
        required_parameters=[
            "name",
        ]
    )


def create_duplicate_animation_contract():
    # Duplication requires a new unique animation identity.
    return AnimationOperationContract(
        required_parameters=[
            "newAnimationId",
        ],
        optional_parameters=[
            "name",
        ],
    )


def create_standard_animation_operation_contracts():
    """Return a fresh mapping of all standard animation contracts."""

    # Create a new contract instance for every operation registration.
    return {
        VALIDATE_ANIMATION: create_validate_animation_contract(),
        RETARGET_ANIMATION: create_retarget_animation_contract(),
        SET_ANIMATION_FRAME_RANGE: (
            create_set_animation_frame_range_contract()
        ),
        SET_ANIMATION_FRAME_RATE: (
            create_set_animation_frame_rate_contract()
        ),
        CONFIGURE_ANIMATION_LOOP: (
            create_configure_animation_loop_contract()
        ),
        CONFIGURE_ROOT_MOTION: create_configure_root_motion_contract(),
        RENAME_ANIMATION: create_rename_animation_contract(),
        DUPLICATE_ANIMATION: create_duplicate_animation_contract(),
    }
