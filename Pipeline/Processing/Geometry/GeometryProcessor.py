
from copy import deepcopy

from Pipeline.Processing.Geometry.GeometryProcessingRequest import (
    GeometryProcessingRequest,
)
from Pipeline.Processing.Geometry.GeometryOperationContract import (
    GeometryOperationContract,
)
from Pipeline.Processing.Geometry.GeometryProcessingOutputValidator import (
    validate_geometry_processing_result,
)


class GeometryProcessingError(ValueError):
    """Raised when a geometry processing request cannot be executed."""


class GeometryProcessor:
    """Dispatch geometry processing requests to registered handlers."""

    def __init__(self):
        # Keep handlers and their optional contracts together by operation.
        self._handlers = {}
        self._contracts = {}

    def register_handler(self, operation, handler, contract=None):
        """Register a handler and its optional parameter contract."""

        # Validate the operation identifier before registering the handler.
        if not isinstance(operation, str) or not operation.strip():
            raise GeometryProcessingError(
                "Geometry operation must be a non-empty string."
            )

        # Validate that the supplied handler can be called.
        if not callable(handler):
            raise GeometryProcessingError(
                "Geometry operation handler must be callable."
            )

        # Validate an optional operation contract before storing it.
        if contract is not None:
            if not isinstance(contract, GeometryOperationContract):
                raise GeometryProcessingError(
                    "Contract must be a GeometryOperationContract."
                )

            if contract.operation != operation:
                raise GeometryProcessingError(
                    "Operation contract does not match the handler operation."
                )

        # Prevent accidental replacement of an existing operation handler.
        if operation in self._handlers:
            raise GeometryProcessingError(
                "Geometry operation handler is already registered: "
                + operation
            )

        self._handlers[operation] = handler
        self._contracts[operation] = contract

    def process(self, manifest, request):
        """Validate and dispatch a geometry processing request."""

        # Validate the request object before accessing its fields.
        if not isinstance(request, GeometryProcessingRequest):
            raise GeometryProcessingError(
                "Request must be a GeometryProcessingRequest."
            )

        # Validate the manifest root before accessing manifest sections.
        if not isinstance(manifest, dict):
            raise GeometryProcessingError(
                "Manifest root must be a JSON object."
            )

        # Validate the requested mesh identifier.
        if not isinstance(request.mesh_id, str) or not request.mesh_id.strip():
            raise GeometryProcessingError(
                "Mesh ID must be a non-empty string."
            )

        # Validate the requested operation identifier.
        if (
            not isinstance(request.operation, str)
            or not request.operation.strip()
        ):
            raise GeometryProcessingError(
                "Geometry operation must be a non-empty string."
            )

        # Validate operation parameters before passing them to a handler.
        if not isinstance(request.parameters, dict):
            raise GeometryProcessingError(
                "Geometry processing parameters must be an object."
            )

        # Resolve the handler registered for the requested operation.
        handler = self._handlers.get(request.operation)

        if handler is None:
            raise GeometryProcessingError(
                "No handler registered for geometry operation: "
                + request.operation
            )

        # Validate parameters against the registered operation contract.
        contract = self._contracts.get(request.operation)

        if contract is not None:
            parameter_errors = contract.validate_parameters(
                request.parameters
            )

            if parameter_errors:
                raise GeometryProcessingError(
                    "Geometry operation parameter validation failed:\n- "
                    + "\n- ".join(parameter_errors)
                )

        # Resolve the geometry section containing logical mesh records.
        geometry = manifest.get("geometry")

        if not isinstance(geometry, dict):
            raise GeometryProcessingError(
                "Manifest geometry section must be an object."
            )

        meshes = geometry.get("meshes")

        if not isinstance(meshes, list):
            raise GeometryProcessingError(
                "Manifest geometry.meshes must be a list."
            )

        # Find the requested mesh and reject ambiguous duplicate identifiers.
        matching_meshes = [
            mesh
            for mesh in meshes
            if isinstance(mesh, dict)
            and mesh.get("meshId") == request.mesh_id
        ]

        if not matching_meshes:
            raise GeometryProcessingError(
                "Mesh does not exist in the manifest: " + request.mesh_id
            )

        if len(matching_meshes) > 1:
            raise GeometryProcessingError(
                "Duplicate mesh ID found in the manifest: "
                + request.mesh_id
            )

        mesh_record = matching_meshes[0]

        # Resolve the source file referenced by the selected mesh.
        source_file_id = mesh_record.get("sourceFileId")

        if not isinstance(source_file_id, str) or not source_file_id.strip():
            raise GeometryProcessingError(
                "Mesh sourceFileId must be a non-empty string: "
                + request.mesh_id
            )

        files = manifest.get("files")

        if not isinstance(files, list):
            raise GeometryProcessingError(
                "Manifest files section must be a list."
            )

        # Locate the physical file registry record by its stable file ID.
        matching_files = [
            file_record
            for file_record in files
            if isinstance(file_record, dict)
            and file_record.get("fileId") == source_file_id
        ]

        if not matching_files:
            raise GeometryProcessingError(
                "Mesh source file does not exist in the manifest: "
                + source_file_id
            )

        if len(matching_files) > 1:
            raise GeometryProcessingError(
                "Duplicate source file ID found in the manifest: "
                + source_file_id
            )

        source_file_record = matching_files[0]

        # Create independent input copies to prevent accidental manifest edits.
        handler_request = GeometryProcessingRequest(
            mesh_id=request.mesh_id,
            operation=request.operation,
            parameters=deepcopy(request.parameters),
        )
        handler_mesh = deepcopy(mesh_record)
        handler_source_file = deepcopy(source_file_record)

        # Execute the operation and preserve the original failure as its cause.
        try:
            result = handler(
                request=handler_request,
                mesh_record=handler_mesh,
                source_file_record=handler_source_file,
            )
        except Exception as exc:
            raise GeometryProcessingError(
                "Geometry operation failed: " + request.operation
            ) from exc

        # Validate the complete result contract before returning to the caller.
        result_errors = validate_geometry_processing_result(
            result,
            expected_mesh_id=request.mesh_id,
            expected_operation=request.operation,
        )

        if result_errors:
            raise GeometryProcessingError(
                "Geometry processing result validation failed:\n- "
                + "\n- ".join(result_errors)
            )

        return result
