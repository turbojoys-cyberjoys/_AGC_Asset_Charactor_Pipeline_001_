"""Factories for stages that connect existing Core and Validation services."""

from Pipeline.Core.ManifestVersionManager import create_manifest_version
from Pipeline.Orchestration.PipelineStage import PipelineStage
from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationServiceFactory import create_validation_service


def create_initial_version_stage(
    change_type="Initial",
    description="Initial character asset version.",
    version_creator=None,
):
    """Create a stage that records the initial manifest version."""

    # Validate stage configuration before the orchestrator accepts the stage.
    if not isinstance(change_type, str):
        raise TypeError("change_type must be a string.")
    if not change_type.strip():
        raise ValueError("change_type must not be empty.")
    if not isinstance(description, str):
        raise TypeError("description must be a string.")
    if not description.strip():
        raise ValueError("description must not be empty.")

    # Keep the existing version manager replaceable for integration tests.
    if version_creator is None:
        version_creator = create_manifest_version
    if not callable(version_creator):
        raise TypeError("version_creator must be callable.")

    def handle_initial_version(context):
        # Require the manifest supplied by PipelineOrchestrator.
        manifest = context.get("manifest")
        if not isinstance(manifest, dict):
            raise ValueError(
                "Pipeline context must contain a manifest dictionary."
            )

        # Delegate version validation, snapshotting, and history to Core.
        return version_creator(
            manifest,
            change_type,
            description,
        )

    return PipelineStage("InitialVersion", handle_initial_version)


def create_validation_stage(
    config_directory,
    rule_ids=(),
    categories=(),
    target_file_ids=(),
    service=None,
    service_factory=None,
    validation_context_factory=None,
):
    """Create a stage that executes the configured asset validation service.

    Runtime validation data can be supplied in the orchestration context.
    By default, the complete shared pipeline context is passed through so
    providers can supply sections such as ``geometry`` alongside ``manifest``.
    """

    # Resolve the standard factory while preserving dependency injection.
    if service_factory is None:
        service_factory = create_validation_service
    if not callable(service_factory):
        raise TypeError("service_factory must be callable.")

    # Build the service once so rule configuration is loaded before execution.
    if service is None:
        if config_directory is None:
            raise ValueError(
                "config_directory is required when service is not supplied."
            )
        service = service_factory(config_directory=config_directory)

    # Ensure the injected or constructed service supports execution.
    if not callable(getattr(service, "execute", None)):
        raise TypeError("service must provide a callable execute method.")

    # Allow callers to shape runtime data without replacing validation logic.
    if (
        validation_context_factory is not None
        and not callable(validation_context_factory)
    ):
        raise TypeError(
            "validation_context_factory must be callable when supplied."
        )

    def handle_validation(context):
        # Validate the shared manifest before building a version-scoped request.
        manifest = context.get("manifest")
        if not isinstance(manifest, dict):
            raise ValueError(
                "Pipeline context must contain a manifest dictionary."
            )

        versioning = manifest.get("assetVersioning")
        if not isinstance(versioning, dict):
            raise ValueError(
                "Manifest assetVersioning must be a dictionary."
            )

        target_version_id = versioning.get("currentVersionId")
        if (
            not isinstance(target_version_id, str)
            or not target_version_id.strip()
        ):
            raise ValueError(
                "Manifest must have a current version before validation."
            )

        # Use the manifest's current version as the validation target.
        request = ValidationRequest(
            target_version_id=target_version_id,
            rule_ids=rule_ids,
            categories=categories,
            target_file_ids=target_file_ids,
        )

        # Preserve runtime provider data while allowing a custom context adapter.
        validation_context = context
        if validation_context_factory is not None:
            validation_context = validation_context_factory(context)

        if (
            validation_context is not None
            and not isinstance(validation_context, dict)
        ):
            raise TypeError(
                "Validation context factory must return a dictionary or None."
            )

        # The existing service records validation history in the shared manifest.
        return service.execute(
            manifest=manifest,
            request=request,
            context=validation_context,
        )

    return PipelineStage("Validation", handle_validation)
