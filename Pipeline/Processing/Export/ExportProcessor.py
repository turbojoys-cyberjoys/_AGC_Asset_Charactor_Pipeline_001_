
import copy

from Pipeline.Core.ManifestTargetManager import get_manifest_target

from Pipeline.Processing.Export.ExportProcessingRequest import (
    ExportProcessingRequest
)

from Pipeline.Processing.Export.ExportProcessingOutputValidator import (
    validate_export_processing_output
)


class ExportProcessingError(Exception):
    """Raised when an export processing operation fails."""


class ExportProcessor:
    """Coordinates export processing through registered handlers."""

    def __init__(self):
        # Store registered operation handlers and their contracts.
        self._handlers = {}

    def register_handler(self, operation, handler, contract):
        """Register a handler and its operation contract."""

        # Validate the operation identifier.
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("operation must be a non-empty string.")

        # Validate the handler callback.
        if not callable(handler):
            raise ValueError("handler must be callable.")

        # Ensure the supplied contract belongs to this operation.
        if contract is None or contract.operation != operation:
            raise ValueError(
                "Operation contract does not match the operation."
            )

        # Prevent accidental replacement of an existing handler.
        if operation in self._handlers:
            raise ValueError(
                "Handler already registered for operation: {}".format(
                    operation
                )
            )

        self._handlers[operation] = {
            "handler": handler,
            "contract": contract
        }

    def process(self, manifest, request):
        """Execute an export operation without modifying the manifest."""

        # Validate the request model.
        if not isinstance(request, ExportProcessingRequest):
            raise ExportProcessingError(
                "request must be an ExportProcessingRequest."
            )

        # Validate the manifest root.
        if not isinstance(manifest, dict):
            raise ExportProcessingError(
                "Manifest must be a dictionary."
            )

        # Validate the request identity.
        if not isinstance(request.engine, str) or not request.engine.strip():
            raise ExportProcessingError(
                "Request engine must be a non-empty string."
            )

        if (
            not isinstance(request.version_id, str)
            or not request.version_id.strip()
        ):
            raise ExportProcessingError(
                "Request version_id must be a non-empty string."
            )

        if (
            not isinstance(request.operation, str)
            or not request.operation.strip()
        ):
            raise ExportProcessingError(
                "Request operation must be a non-empty string."
            )

        # Resolve the registered handler and its parameter contract.
        registration = self._handlers.get(request.operation)

        if registration is None:
            raise ExportProcessingError(
                "No handler registered for operation: {}".format(
                    request.operation
                )
            )

        # Validate operation parameters before resolving export context.
        try:
            registration["contract"].validate(request.parameters)
        except Exception as exc:
            raise ExportProcessingError(
                "Invalid export operation parameters: {}".format(exc)
            )

        # Resolve the configured target for the requested engine.
        try:
            target = get_manifest_target(manifest, request.engine)
        except Exception as exc:
            raise ExportProcessingError(
                "Unable to resolve export target: {}".format(exc)
            )

        if target is None:
            raise ExportProcessingError(
                "No export target configured for engine '{}'.".format(
                    request.engine
                )
            )

        # Validate the target's export configuration.
        if (
            not isinstance(target.get("exportProfile"), str)
            or not target["exportProfile"].strip()
        ):
            raise ExportProcessingError(
                "Target requires a valid exportProfile."
            )

        if (
            not isinstance(target.get("exportPath"), str)
            or not target["exportPath"].strip()
        ):
            raise ExportProcessingError(
                "Target requires a valid exportPath."
            )

        # Do not export to a target that has been disabled.
        if target.get("enabled") is not True:
            raise ExportProcessingError(
                "Export target '{}' is disabled.".format(request.engine)
            )

        # Resolve the requested asset version.
        versioning = manifest.get("assetVersioning")

        if not isinstance(versioning, dict):
            raise ExportProcessingError(
                "Manifest assetVersioning must be a dictionary."
            )

        versions = versioning.get("versions")

        if not isinstance(versions, list):
            raise ExportProcessingError(
                "Manifest assetVersioning.versions must be a list."
            )

        matching_versions = [
            version
            for version in versions
            if isinstance(version, dict)
            and version.get("versionId") == request.version_id
        ]

        # Reject missing or ambiguous version references.
        if len(matching_versions) == 0:
            raise ExportProcessingError(
                "Unknown asset version: {}".format(request.version_id)
            )

        if len(matching_versions) > 1:
            raise ExportProcessingError(
                "Duplicate asset version identifier: {}".format(
                    request.version_id
                )
            )

        version = matching_versions[0]

        # Give the handler independent copies of all processing inputs.
        handler_request = copy.deepcopy(request)
        handler_manifest = copy.deepcopy(manifest)
        handler_target = copy.deepcopy(target)
        handler_version = copy.deepcopy(version)

        # Execute the engine-specific export handler.
        try:
            result = registration["handler"](
                handler_request,
                handler_manifest,
                handler_target,
                handler_version
            )
        except Exception as exc:
            raise ExportProcessingError(
                "Export handler failed: {}".format(exc)
            )

        # Validate the handler result against the original request.
        try:
            validate_export_processing_output(
                result,
                expected_engine=request.engine,
                expected_version_id=request.version_id,
                expected_operation=request.operation
            )
        except Exception as exc:
            raise ExportProcessingError(
                "Invalid export processing result: {}".format(exc)
            )

        return result
