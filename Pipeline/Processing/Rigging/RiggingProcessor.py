
"""Common handler-based processor for rigging operations."""

from copy import deepcopy

from Pipeline.Core.ManifestFileManager import (
    get_manifest_file,
)
from Pipeline.Core.ManifestSkeletonManager import (
    get_manifest_skeleton,
)
from Pipeline.Processing.Rigging.RiggingProcessingRequest import (
    RiggingProcessingRequest,
)
from Pipeline.Processing.Rigging.RiggingProcessingOutputValidator import (
    validate_rigging_processing_output,
)


class RiggingProcessingError(Exception):
    """Raised when rigging processing cannot be completed."""


class RiggingProcessor:
    """Resolve registered rig data and dispatch rigging handlers."""

    def __init__(self):
        self._handlers = {}

    def register_handler(self, operation, handler, contract=None):
        """Register a handler and its optional parameter contract."""

        # Validate the operation identifier.
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError(
                "operation must be a non-empty string."
            )

        # Ensure the supplied handler can be called.
        if not callable(handler):
            raise ValueError(
                "handler must be callable."
            )

        # Validate the optional contract interface.
        if (
            contract is not None
            and not callable(getattr(contract, "validate", None))
        ):
            raise ValueError(
                "contract must expose a callable validate method."
            )

        # Prevent accidental replacement of an existing handler.
        if operation in self._handlers:
            raise ValueError(
                "A handler is already registered for operation '{}'."
                .format(operation)
            )

        self._handlers[operation] = {
            "handler": handler,
            "contract": contract,
        }

    @staticmethod
    def _resolve_skeleton(manifest, skeleton_id):
        """Resolve a registered skeleton and its source file."""

        # Resolve the skeleton through the established skeleton registry.
        try:
            skeleton = get_manifest_skeleton(
                manifest,
                skeleton_id,
            )
        except Exception as error:
            raise RiggingProcessingError(
                "Could not resolve skeleton '{}': {}"
                .format(skeleton_id, error)
            ) from error

        if skeleton is None:
            raise RiggingProcessingError(
                "Skeleton '{}' is not registered in the manifest."
                .format(skeleton_id)
            )

        if not isinstance(skeleton, dict):
            raise RiggingProcessingError(
                "Registered skeleton '{}' must be an object."
                .format(skeleton_id)
            )

        source_file_id = skeleton.get("sourceFileId")

        if (
            not isinstance(source_file_id, str)
            or not source_file_id.strip()
        ):
            raise RiggingProcessingError(
                "Skeleton '{}' has an invalid sourceFileId."
                .format(skeleton_id)
            )

        # Resolve the skeleton source through the central file registry.
        try:
            source_file = get_manifest_file(
                manifest,
                source_file_id,
            )
        except Exception as error:
            raise RiggingProcessingError(
                "Could not resolve skeleton source file '{}': {}"
                .format(source_file_id, error)
            ) from error

        if source_file is None:
            raise RiggingProcessingError(
                "Skeleton '{}' references unknown source file ID '{}'."
                .format(skeleton_id, source_file_id)
            )

        return skeleton, source_file

    @staticmethod
    def _resolve_mesh(manifest, mesh_id):
        """Resolve an optional mesh and its source file."""

        # Validate the geometry registry container.
        geometry = manifest.get("geometry")

        if not isinstance(geometry, dict):
            raise RiggingProcessingError(
                "Manifest geometry must be an object."
            )

        meshes = geometry.get("meshes")

        if not isinstance(meshes, list):
            raise RiggingProcessingError(
                "Manifest geometry.meshes must be a list."
            )

        matching_mesh = None
        seen_mesh_ids = set()

        # Validate mesh identifiers while locating the requested mesh.
        for index, mesh in enumerate(meshes):
            if not isinstance(mesh, dict):
                raise RiggingProcessingError(
                    "Manifest geometry.meshes[{}] must be an object."
                    .format(index)
                )

            registered_id = mesh.get("meshId")
            source_file_id = mesh.get("sourceFileId")

            if (
                not isinstance(registered_id, str)
                or not registered_id.strip()
            ):
                raise RiggingProcessingError(
                    "Manifest geometry.meshes[{}].meshId "
                    "must be a non-empty string.".format(index)
                )

            if (
                not isinstance(source_file_id, str)
                or not source_file_id.strip()
            ):
                raise RiggingProcessingError(
                    "Manifest geometry.meshes[{}].sourceFileId "
                    "must be a non-empty string.".format(index)
                )

            if registered_id in seen_mesh_ids:
                raise RiggingProcessingError(
                    "Duplicate meshId '{}' in manifest."
                    .format(registered_id)
                )

            seen_mesh_ids.add(registered_id)

            if registered_id == mesh_id:
                matching_mesh = mesh

        if matching_mesh is None:
            raise RiggingProcessingError(
                "Mesh '{}' is not registered in the manifest."
                .format(mesh_id)
            )

        # Resolve the mesh source through the central file registry.
        source_file_id = matching_mesh["sourceFileId"]

        try:
            source_file = get_manifest_file(
                manifest,
                source_file_id,
            )
        except Exception as error:
            raise RiggingProcessingError(
                "Could not resolve mesh source file '{}': {}"
                .format(source_file_id, error)
            ) from error

        if source_file is None:
            raise RiggingProcessingError(
                "Mesh '{}' references unknown source file ID '{}'."
                .format(mesh_id, source_file_id)
            )

        return matching_mesh, source_file

    def process(self, manifest, request):
        """Execute one registered rigging processing operation."""

        # Validate the request object before accessing its fields.
        if not isinstance(request, RiggingProcessingRequest):
            raise RiggingProcessingError(
                "request must be a RiggingProcessingRequest."
            )

        if (
            not isinstance(request.skeleton_id, str)
            or not request.skeleton_id.strip()
        ):
            raise RiggingProcessingError(
                "request.skeleton_id must be a non-empty string."
            )

        if (
            not isinstance(request.operation, str)
            or not request.operation.strip()
        ):
            raise RiggingProcessingError(
                "request.operation must be a non-empty string."
            )

        if request.mesh_id is not None and (
            not isinstance(request.mesh_id, str)
            or not request.mesh_id.strip()
        ):
            raise RiggingProcessingError(
                "request.mesh_id must be a non-empty string or None."
            )

        if not isinstance(request.parameters, dict):
            raise RiggingProcessingError(
                "request.parameters must be an object."
            )

        # Validate the manifest container.
        if not isinstance(manifest, dict):
            raise RiggingProcessingError(
                "manifest must be an object."
            )

        # Resolve the skeleton and its registered source file.
        skeleton, skeleton_source_file = self._resolve_skeleton(
            manifest,
            request.skeleton_id,
        )

        # Resolve the optional mesh target when one is supplied.
        mesh = None
        mesh_source_file = None

        if request.mesh_id is not None:
            mesh, mesh_source_file = self._resolve_mesh(
                manifest,
                request.mesh_id,
            )

        # Find the handler registered for this operation.
        registration = self._handlers.get(request.operation)

        if registration is None:
            raise RiggingProcessingError(
                "No handler is registered for operation '{}'."
                .format(request.operation)
            )

        contract = registration["contract"]

        # Validate operation parameters before invoking the handler.
        if contract is not None:
            contract_errors = contract.validate(
                deepcopy(request.parameters)
            )

            if contract_errors:
                raise RiggingProcessingError(
                    "Invalid parameters for operation '{}': {}"
                    .format(
                        request.operation,
                        "; ".join(contract_errors),
                    )
                )

        # Give the handler isolated copies of all supplied data.
        try:
            result = registration["handler"](
                deepcopy(request),
                deepcopy(skeleton),
                deepcopy(skeleton_source_file),
                deepcopy(mesh),
                deepcopy(mesh_source_file),
            )
        except Exception as error:
            raise RiggingProcessingError(
                "Rigging operation '{}' failed: {}"
                .format(request.operation, error)
            ) from error

        # Validate the returned result before exposing it to the caller.
        output_errors = validate_rigging_processing_output(
            result,
            request,
        )

        if output_errors:
            raise RiggingProcessingError(
                "Invalid result from rigging operation '{}': {}"
                .format(
                    request.operation,
                    "; ".join(output_errors),
                )
            )

        return result
