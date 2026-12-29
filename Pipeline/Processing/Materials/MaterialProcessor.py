"""Common handler-based processor for material operations."""

from copy import deepcopy

from Pipeline.Processing.Materials.MaterialProcessingRequest import (
    MaterialProcessingRequest,
)
from Pipeline.Processing.Materials.MaterialProcessingOutputValidator import (
    validate_material_processing_output,
)


class MaterialProcessingError(Exception):
    """Raised when material processing cannot be completed."""


class MaterialProcessor:
    """Resolve registered materials and dispatch processing handlers."""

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
    def _resolve_material(manifest, material_id):
        """Find one registered material and validate registry identity."""

        # Validate the manifest material registry container.
        materials = manifest.get("materials")

        if not isinstance(materials, list):
            raise MaterialProcessingError(
                "Manifest materials must be a list."
            )

        matching_material = None
        seen_material_ids = set()

        # Validate material IDs while resolving the requested material.
        for index, material in enumerate(materials):
            if not isinstance(material, dict):
                raise MaterialProcessingError(
                    "Manifest materials[{}] must be an object."
                    .format(index)
                )

            registered_id = material.get("materialId")

            if (
                not isinstance(registered_id, str)
                or not registered_id.strip()
            ):
                raise MaterialProcessingError(
                    "Manifest materials[{}].materialId "
                    "must be a non-empty string.".format(index)
                )

            if registered_id in seen_material_ids:
                raise MaterialProcessingError(
                    "Duplicate materialId '{}' in manifest."
                    .format(registered_id)
                )

            seen_material_ids.add(registered_id)

            if registered_id == material_id:
                matching_material = material

        if matching_material is None:
            raise MaterialProcessingError(
                "Material '{}' is not registered in the manifest."
                .format(material_id)
            )

        return matching_material

    def process(self, manifest, request):
        """Execute one registered material operation."""

        # Validate the request object before accessing its fields.
        if not isinstance(request, MaterialProcessingRequest):
            raise MaterialProcessingError(
                "request must be a MaterialProcessingRequest."
            )

        if (
            not isinstance(request.material_id, str)
            or not request.material_id.strip()
        ):
            raise MaterialProcessingError(
                "request.material_id must be a non-empty string."
            )

        if (
            not isinstance(request.operation, str)
            or not request.operation.strip()
        ):
            raise MaterialProcessingError(
                "request.operation must be a non-empty string."
            )

        if not isinstance(request.parameters, dict):
            raise MaterialProcessingError(
                "request.parameters must be an object."
            )

        # Validate the manifest container.
        if not isinstance(manifest, dict):
            raise MaterialProcessingError(
                "manifest must be an object."
            )

        # Resolve the target material without modifying the manifest.
        material = self._resolve_material(
            manifest,
            request.material_id,
        )

        # Find the handler registered for this operation.
        registration = self._handlers.get(request.operation)

        if registration is None:
            raise MaterialProcessingError(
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
                raise MaterialProcessingError(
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
                deepcopy(material),
            )
        except Exception as error:
            raise MaterialProcessingError(
                "Material operation '{}' failed: {}"
                .format(request.operation, error)
            ) from error

        # Validate the returned result before exposing it to the caller.
        output_errors = validate_material_processing_output(
            result,
            request,
        )

        if output_errors:
            raise MaterialProcessingError(
                "Invalid result from material operation '{}': {}"
                .format(
                    request.operation,
                    "; ".join(output_errors),
                )
            )

        return result