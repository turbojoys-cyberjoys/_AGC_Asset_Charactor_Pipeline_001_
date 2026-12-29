
import unittest

from Pipeline.Processing.Geometry.GeometryOperationContract import (
    GeometryOperationContract,
)
from Pipeline.Processing.Geometry.GeometryProcessingOutputValidator import (
    validate_geometry_processing_result,
)
from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)
from Pipeline.Processing.Geometry.GeometryProcessingRequest import (
    GeometryProcessingRequest,
)
from Pipeline.Processing.Geometry.GeometryProcessor import (
    GeometryProcessingError,
    GeometryProcessor,
)


def make_result():
    """Build a valid geometry processing result."""
    return GeometryProcessingResult(
        mesh_id="MSH_001",
        operation="OptimizeMesh",
        status="Completed",
        output_file_ids=["OUT_001"],
        messages=["Optimization completed."],
    )


def make_manifest():
    """Build a minimal manifest for contract integration tests."""
    return {
        "files": [
            {
                "fileId": "SRC_001",
                "path": "02_Source/character.fbx",
            }
        ],
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_001",
                    "sourceFileId": "SRC_001",
                }
            ]
        },
    }


def make_request(parameters=None):
    """Build a geometry processing request."""
    if parameters is None:
        parameters = {
            "preserveMaterials": True,
        }

    return GeometryProcessingRequest(
        mesh_id="MSH_001",
        operation="OptimizeMesh",
        parameters=parameters,
    )


class TestGeometryOperationContract(unittest.TestCase):

    def test_missing_required_parameter_is_reported(self):
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
        )

        errors = contract.validate_parameters({})

        self.assertTrue(errors)
        self.assertTrue(
            any("preserveMaterials" in error for error in errors)
        )

    def test_required_and_optional_parameters_are_accepted(self):
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
            optional_parameters=["mergeVertices"],
        )

        errors = contract.validate_parameters({
            "preserveMaterials": True,
            "mergeVertices": False,
        })

        self.assertEqual(errors, [])

    def test_unsupported_parameter_is_rejected(self):
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
        )

        errors = contract.validate_parameters({
            "preserveMaterials": True,
            "unknownOption": True,
        })

        self.assertTrue(
            any("unknownOption" in error for error in errors)
        )

    def test_unknown_parameters_can_be_allowed(self):
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
            allow_unknown_parameters=True,
        )

        errors = contract.validate_parameters({
            "preserveMaterials": True,
            "customOption": 10,
        })

        self.assertEqual(errors, [])

    def test_empty_parameter_name_is_rejected(self):
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
        )

        errors = contract.validate_parameters({
            "": True,
        })

        self.assertTrue(errors)

    def test_duplicate_required_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            GeometryOperationContract(
                operation="OptimizeMesh",
                required_parameters=[
                    "preserveMaterials",
                    "preserveMaterials",
                ],
            )

    def test_duplicate_optional_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            GeometryOperationContract(
                operation="OptimizeMesh",
                optional_parameters=[
                    "mergeVertices",
                    "mergeVertices",
                ],
            )

    def test_overlapping_required_and_optional_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            GeometryOperationContract(
                operation="OptimizeMesh",
                required_parameters=["preserveMaterials"],
                optional_parameters=["preserveMaterials"],
            )


class TestGeometryProcessorContracts(unittest.TestCase):

    def setUp(self):
        self.processor = GeometryProcessor()
        self.manifest = make_manifest()

    def make_handler(self):
        """Create a handler returning a successful result."""

        def handler(request, mesh_record, source_file_record):
            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation=request.operation,
                status="Completed",
            )

        return handler

    def test_missing_required_parameter_prevents_handler_execution(self):
        handler_calls = []

        def handler(request, mesh_record, source_file_record):
            handler_calls.append(True)
            return make_result()

        # Register a handler with a required parameter contract.
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
        )

        self.processor.register_handler(
            "OptimizeMesh",
            handler,
            contract=contract,
        )

        # Submit a request that does not provide the required parameter.
        request = make_request(parameters={})

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(self.manifest, request)

        self.assertEqual(handler_calls, [])

    def test_unsupported_parameter_prevents_handler_execution(self):
        handler_calls = []

        def handler(request, mesh_record, source_file_record):
            handler_calls.append(True)
            return make_result()

        # Register a strict operation contract.
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
        )

        self.processor.register_handler(
            "OptimizeMesh",
            handler,
            contract=contract,
        )

        # Submit a request containing an undeclared parameter.
        request = make_request({
            "preserveMaterials": True,
            "unknownOption": True,
        })

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(self.manifest, request)

        self.assertEqual(handler_calls, [])

    def test_valid_parameters_are_dispatched(self):
        # Register a handler with a valid operation contract.
        contract = GeometryOperationContract(
            operation="OptimizeMesh",
            required_parameters=["preserveMaterials"],
            optional_parameters=["mergeVertices"],
        )

        self.processor.register_handler(
            "OptimizeMesh",
            self.make_handler(),
            contract=contract,
        )

        # Submit all required and optional parameters.
        result = self.processor.process(
            self.manifest,
            make_request({
                "preserveMaterials": True,
                "mergeVertices": False,
            }),
        )

        self.assertTrue(result.is_success)

    def test_contract_operation_mismatch_is_rejected(self):
        contract = GeometryOperationContract(
            operation="DifferentOperation",
        )

        with self.assertRaises(GeometryProcessingError):
            self.processor.register_handler(
                "OptimizeMesh",
                self.make_handler(),
                contract=contract,
            )

    def test_invalid_contract_type_is_rejected(self):
        with self.assertRaises(GeometryProcessingError):
            self.processor.register_handler(
                "OptimizeMesh",
                self.make_handler(),
                contract={},
            )


class TestGeometryProcessingOutputValidator(unittest.TestCase):

    def test_valid_completed_result_passes(self):
        errors = validate_geometry_processing_result(
            make_result(),
            expected_mesh_id="MSH_001",
            expected_operation="OptimizeMesh",
        )

        self.assertEqual(errors, [])

    def test_valid_failed_result_passes(self):
        result = GeometryProcessingResult(
            mesh_id="MSH_001",
            operation="OptimizeMesh",
            status="Failed",
            error="Optimization failed.",
        )

        errors = validate_geometry_processing_result(result)

        self.assertEqual(errors, [])

    def test_invalid_result_type_is_reported(self):
        errors = validate_geometry_processing_result({})

        self.assertTrue(errors)

    def test_invalid_status_is_reported(self):
        result = make_result()
        result.status = []

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("status" in error for error in errors)
        )

    def test_non_list_output_file_ids_are_rejected(self):
        result = make_result()
        result.output_file_ids = "OUT_001"

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("output_file_ids must be a list" in error for error in errors)
        )

    def test_empty_output_file_id_is_rejected(self):
        result = make_result()
        result.output_file_ids = [""]

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("output_file_ids[0]" in error for error in errors)
        )

    def test_duplicate_output_file_ids_are_rejected(self):
        result = make_result()
        result.output_file_ids = ["OUT_001", "OUT_001"]

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("Duplicate" in error for error in errors)
        )

    def test_non_list_messages_are_rejected(self):
        result = make_result()
        result.messages = "completed"

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("messages must be a list" in error for error in errors)
        )

    def test_non_string_message_is_rejected(self):
        result = make_result()
        result.messages = ["completed", 123]

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("messages[1]" in error for error in errors)
        )

    def test_non_string_error_field_is_rejected(self):
        result = make_result()
        result.error = 123

        errors = validate_geometry_processing_result(result)

        self.assertTrue(
            any("error must be a string" in error for error in errors)
        )

    def test_different_mesh_id_is_rejected(self):
        errors = validate_geometry_processing_result(
            make_result(),
            expected_mesh_id="MSH_UNKNOWN",
        )

        self.assertTrue(
            any("different mesh" in error for error in errors)
        )

    def test_different_operation_is_rejected(self):
        errors = validate_geometry_processing_result(
            make_result(),
            expected_operation="DifferentOperation",
        )

        self.assertTrue(
            any("different operation" in error for error in errors)
        )


if __name__ == "__main__":
    unittest.main()
