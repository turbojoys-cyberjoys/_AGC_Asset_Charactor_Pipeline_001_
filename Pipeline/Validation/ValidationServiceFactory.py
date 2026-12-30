"""Factory for creating a fully configured asset validation service."""

from Pipeline.Validation.ValidationProcessor import ValidationProcessor
from Pipeline.Validation.ValidationService import ValidationService

from Pipeline.Validation.GeometryValidationHandlers import (
    register_geometry_validation_handlers,
)

from Pipeline.Validation.SkeletonValidationHandlers import (
    register_skeleton_validation_handlers,
)

from Pipeline.Validation.AnimationValidationHandlers import (
    register_animation_validation_handlers,
)

from Pipeline.Validation.TextureValidationHandlers import (
    register_texture_validation_handlers,
)


def create_validation_service(
    config_directory,
    processor=None,
    history_recorder=None,
    validator_name="ValidationProcessor",
    clock=None,
):
    """
    Create and configure the common asset validation service.

    Args:
        config_directory: Directory containing validation rule JSON files.
        processor: Optional custom validation processor.
        history_recorder: Optional validation history recorder.
        validator_name: Name stored in validation history.
        clock: Optional clock used for deterministic timestamps.

    Returns:
        ValidationService: A configured service with built-in handlers
        registered and validation rules loaded.
    """

    # Create the default processor when no custom processor is supplied.
    if processor is None:
        processor = ValidationProcessor()

    # Construct the service using the existing replaceable dependencies.
    service = ValidationService(
        config_directory=config_directory,
        processor=processor,
        history_recorder=history_recorder,
        validator_name=validator_name,
        clock=clock,
    )

    # Register geometry validation handlers.
    register_geometry_validation_handlers(service)

    # Register skeleton validation handlers.
    register_skeleton_validation_handlers(service)

    # Register animation validation handlers.
    register_animation_validation_handlers(service)

    # Register texture validation handlers.
    register_texture_validation_handlers(service)

    # Load all configured rules after their handlers are available.
    service.load_rules()

    return service
