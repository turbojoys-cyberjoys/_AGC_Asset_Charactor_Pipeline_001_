"""Common handler-based processor for UV operations."""

from copy import deepcopy

from Pipeline.Processing.UV.UVProcessingRequest import (
    UVProcessingRequest,
)
from Pipeline.Processing.UV.UVProcessingOutputValidator import (
    validate_uv_processing_output,
)


class UVProcessingError(Exception):
    """Raised when UV processing cannot be completed."""


class UVProcessor:
    """Resolve registered meshes and dispatch UV processing handlers."""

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
    def _resolve_mesh(manifest, mesh_id):
        """Find one registered mesh and its source file."""

        # Validate the geometry registry container.
        geometry = manifest.get("geometry")

        if not isinstance(geometry, dict):
            raise UVProcessingError(
                "Manifest geometry must be an object."
            )

        meshes = geometry.get("meshes")

        if not isinstance(meshes, list):
            raise UVProcessingError(
                "Manifest geometry.meshes must be a list."
            )

        matching_mesh = None
        seen_mesh_ids = set()

        # Validate mesh identifiers while resolving the requested mesh.
        for index, mesh in enumerate(meshes):
            if not isinstance(mesh, dict):
                raise UVProcessingError(
                    "Manifest geometry.meshes[{}] must be an object."
                    .format(index)
                )

            registered_id = mesh.get("meshId")
            source_file_id = mesh.get("sourceFileId")

            if (
                not isinstance(registered_id, str)
                or not registered_id.strip()
            ):
                raise UVProcessingError(
                    "Manifest geometry.meshes[{}].meshId "
                    "must be a non-empty string.".format(index)
                )

            if (
                not isinstance(source_file_id, str)
                or not source_file_id.strip()
            ):
                raise UVProcessingError(
                    "Manifest geometry.meshes[{}].sourceFileId "
                    "must be a non-empty string.".format(index)
                )

            if registered_id in seen_mesh_ids:
                raise UVProcessingError(
                    "Duplicate meshId '{}' in manifest."
                    .format(registered_id)
                )

            seen_mesh_ids.add(registered_id)

            if registered_id == mesh_id:
                matching_mesh = mesh

        if matching_mesh is None:
            raise UVProcessingError(
                "Mesh '{}' is not registered in the manifest."
                .format(mesh_id)
            )

        # Resolve the mesh's source file through the central file registry.
        files = manifest.get("files")

        if not isinstance(files, list):
            raise UVProcessingError(
                "Manifest files must be a list."
            )

        source_file_id = matching_mesh["sourceFileId"]
        matching_file = None
        seen_file_ids = set()

        for index, file_record in enumerate(files):
            if not isinstance(file_record, dict):
                raise UVProcessingError(
                    "Manifest files[{}] must be an object."
                    .format(index)
                )

            file_id = file_record.get("fileId")

            if not isinstance(file_id, str) or not file_id.strip():
                raise UVProcessingError(
                    "Manifest files[{}].fileId "
                    "must be a non-empty string.".format(index)
                )

            if file_id in seen_file_ids:
                raise UVProcessingError(
                    "Duplicate fileId '{}' in manifest."
                    .format(file_id)
                )

            seen_file_ids.add(file_id)

            if file_id == source_file_id:
                matching_file = file_record

        if matching_file is None:
            raise UVProcessingError(
                "Mesh '{}' references unknown source file ID '{}'."
                .format(mesh_id, source_file_id)
            )

        return matching_mesh, matching_file

    def process(self, manifest, request):
        """Execute one registered UV processing operation."""

        # Validate the request object before accessing its fields.
        if not isinstance(request, UVProcessingRequest):
            raise UVProcessingError(
                "request must be a UVProcessingRequest."
            )

        if (
            not isinstance(request.mesh_id, str)
            or not request.mesh_id.strip()
        ):
            raise UVProcessingError(
                "request.mesh_id must be a non-empty string."
            )

        if (
            not isinstance(request.operation, str)
            or not request.operation.strip()
        ):
            raise UVProcessingError(
                "request.operation must be a non-empty string."
            )

        if not isinstance(request.parameters, dict):
            raise UVProcessingError(
                "request.parameters must be an object."
            )

        # Validate the manifest container.
        if not isinstance(manifest, dict):
            raise UVProcessingError(
                "manifest must be an object."
            )

        # Resolve the target mesh and source file without modifying the manifest.
        mesh, source_file = self._resolve_mesh(
            manifest,
            request.mesh_id,
        )

        # Find the handler registered for this operation.
        registration = self._handlers.get(request.operation)

        if registration is None:
            raise UVProcessingError(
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
                raise UVProcessingError(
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
                deepcopy(mesh),
                deepcopy(source_file),
            )
        except Exception as error:
            raise UVProcessingError(
                "UV operation '{}' failed: {}"
                .format(request.operation, error)
            ) from error

        # Validate the returned result before exposing it to the caller.
        output_errors = validate_uv_processing_output(
            result,
            request,
        )

        if output_errors:
            raise UVProcessingError(
                "Invalid result from UV operation '{}': {}"
                .format(
                    request.operation,
                    "; ".join(output_errors),
                )
            )

        return result