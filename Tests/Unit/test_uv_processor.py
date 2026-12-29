import copy
import unittest

from Pipeline.Processing.UV.UVProcessingRequest import (
    UVProcessingRequest,
)
from Pipeline.Processing.UV.UVProcessingResult import (
    UVProcessingResult,
)
from Pipeline.Processing.UV.UVOperationContract import (
    UVOperationContract,
)
from Pipeline.Processing.UV.UVProcessingOutputValidator import (
    validate_uv_processing_output,
)
from Pipeline.Processing.UV.UVProcessor import (
    UVProcessor,
    UVProcessingError,
)


def make_manifest():
    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "GeometrySource",
                "path": "02_Source/body.fbx",
                "format": "FBX",
            },
        ],
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_001",
                    "sourceFileId": "SRC_001",
                    "vertexCount": 100,
                },
                {
                    "meshId": "MSH_002",
                    "sourceFileId": "SRC_001",
                    "vertexCount": 50,
                },
            ],
        },
    }


def make_request(
    mesh_id="MSH_001",
    operation="GenerateUVs",
    parameters=None,
):
    return UVProcessingRequest(
        mesh_id,
        operation,
        parameters,
    )


def make_result(
    mesh_id="MSH_001",
    operation="GenerateUVs",
    status="Completed",
    output_file_ids=None,
    messages=None,
    error=None,
):
    return UVProcessingResult(
        mesh_id,
        operation,
        status,
        output_file_ids,
        messages,
        error,
    )


class UVProcessingRequestTests(unittest.TestCase):

    def test_request_stores_mesh_id(self):
        request = make_request()

        self.assertEqual(request.mesh_id, "MSH_001")

    def test_request_stores_operation(self):
        request = make_request()

        self.assertEqual(request.operation, "GenerateUVs")

    def test_request_defaults_parameters_to_empty_dictionary(self):
        request = make_request()

        self.assertEqual(request.parameters, {})

    def test_request_preserves_supplied_parameters(self):
        parameters = {"uvSetId": "UV_001"}
        request = make_request(parameters=parameters)

        self.assertIs(request.parameters, parameters)


class UVProcessingResultTests(unittest.TestCase):

    def test_result_defaults_to_completed(self):
        result = make_result()

        self.assertEqual(result.status, "Completed")

    def test_result_defaults_output_ids_to_empty_list(self):
        result = make_result()

        self.assertEqual(result.output_file_ids, [])

    def test_result_defaults_messages_to_empty_list(self):
        result = make_result()

        self.assertEqual(result.messages, [])

    def test_completed_result_is_successful(self):
        result = make_result(status="Completed")

        self.assertTrue(result.is_success)

    def test_failed_result_is_not_successful(self):
        result = make_result(status="Failed")

        self.assertFalse(result.is_success)


class UVOperationContractTests(unittest.TestCase):

    def test_required_parameter_is_accepted(self):
        contract = UVOperationContract(
            required_parameters=("uvSetId",),
        )

        self.assertEqual(
            contract.validate({"uvSetId": "UV_001"}),
            [],
        )

    def test_missing_required_parameter_is_rejected(self):
        contract = UVOperationContract(
            required_parameters=("uvSetId",),
        )

        self.assertTrue(contract.validate({}))

    def test_optional_parameter_is_accepted(self):
        contract = UVOperationContract(
            optional_parameters=("padding",),
        )

        self.assertEqual(
            contract.validate({"padding": 0.02}),
            [],
        )

    def test_unknown_parameter_is_rejected_by_default(self):
        contract = UVOperationContract()

        self.assertTrue(
            contract.validate({"unknown": True})
        )

    def test_unknown_parameter_can_be_allowed(self):
        contract = UVOperationContract(
            allow_unknown_parameters=True,
        )

        self.assertEqual(
            contract.validate({"custom": True}),
            [],
        )

    def test_non_dictionary_parameters_are_rejected(self):
        contract = UVOperationContract()

        self.assertTrue(contract.validate(None))

    def test_overlapping_parameter_declarations_are_rejected(self):
        with self.assertRaises(ValueError):
            UVOperationContract(
                required_parameters=("uvSetId",),
                optional_parameters=("uvSetId",),
            )

    def test_duplicate_parameter_names_are_rejected(self):
        with self.assertRaises(ValueError):
            UVOperationContract(
                required_parameters=("uvSetId", "uvSetId"),
            )

    def test_invalid_unknown_parameter_policy_is_rejected(self):
        with self.assertRaises(ValueError):
            UVOperationContract(
                allow_unknown_parameters="yes",
            )


class UVProcessingOutputValidatorTests(unittest.TestCase):

    def setUp(self):
        self.request = make_request()

    def test_valid_result_has_no_errors(self):
        result = make_result(
            output_file_ids=["UV_OUT_001"],
            messages=["UV processing completed."],
        )

        self.assertEqual(
            validate_uv_processing_output(
                result,
                self.request,
            ),
            [],
        )

    def test_wrong_result_type_is_rejected(self):
        errors = validate_uv_processing_output(
            {},
            self.request,
        )

        self.assertTrue(errors)

    def test_wrong_mesh_id_is_rejected(self):
        result = make_result(mesh_id="MSH_002")

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("mesh_id" in error for error in errors)
        )

    def test_wrong_operation_is_rejected(self):
        result = make_result(operation="OtherOperation")

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("operation" in error for error in errors)
        )

    def test_invalid_status_is_rejected(self):
        result = make_result(status="Unknown")

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("status" in error for error in errors)
        )

    def test_non_list_output_ids_are_rejected(self):
        result = make_result()
        result.output_file_ids = "UV_OUT_001"

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("output_file_ids" in error for error in errors)
        )

    def test_empty_output_id_is_rejected(self):
        result = make_result(output_file_ids=[""])

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(errors)

    def test_duplicate_output_ids_are_rejected(self):
        result = make_result(
            output_file_ids=["UV_OUT_001", "UV_OUT_001"],
        )

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("duplicate" in error for error in errors)
        )

    def test_non_string_message_is_rejected(self):
        result = make_result(messages=[123])

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("messages" in error for error in errors)
        )

    def test_non_string_error_is_rejected(self):
        result = make_result(error=123)

        errors = validate_uv_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("error" in error for error in errors)
        )


class UVProcessorTests(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.processor = UVProcessor()
        self.request = make_request()

        # Register a basic handler for the common test operation.
        self.processor.register_handler(
            "GenerateUVs",
            lambda request, mesh, source_file: make_result(
                mesh_id=request.mesh_id,
                operation=request.operation,
                output_file_ids=["UV_OUT_001"],
            ),
        )

    def test_successful_processing_returns_result(self):
        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertIsInstance(result, UVProcessingResult)
        self.assertTrue(result.is_success)

    def test_handler_receives_resolved_mesh(self):
        received = {}

        def handler(request, mesh, source_file):
            received["mesh"] = mesh

            return make_result(
                mesh_id=request.mesh_id,
                operation=request.operation,
            )

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        processor.process(self.manifest, self.request)

        self.assertEqual(
            received["mesh"]["meshId"],
            "MSH_001",
        )

    def test_handler_receives_resolved_source_file(self):
        received = {}

        def handler(request, mesh, source_file):
            received["source_file"] = source_file

            return make_result(
                mesh_id=request.mesh_id,
                operation=request.operation,
            )

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        processor.process(self.manifest, self.request)

        self.assertEqual(
            received["source_file"]["fileId"],
            "SRC_001",
        )

    def test_handler_receives_requested_mesh(self):
        received = {}

        def handler(request, mesh, source_file):
            received["mesh_id"] = mesh["meshId"]

            return make_result(
                mesh_id=request.mesh_id,
                operation=request.operation,
            )

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        request = make_request(mesh_id="MSH_002")

        processor.process(self.manifest, request)

        self.assertEqual(received["mesh_id"], "MSH_002")

    def test_handler_receives_isolated_mesh_copy(self):
        original = copy.deepcopy(self.manifest)

        def handler(request, mesh, source_file):
            mesh["vertexCount"] = 999

            return make_result(
                mesh_id=request.mesh_id,
                operation=request.operation,
            )

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        processor.process(self.manifest, self.request)

        self.assertEqual(
            self.manifest,
            original,
        )

    def test_handler_receives_isolated_source_file_copy(self):
        original = copy.deepcopy(self.manifest)

        def handler(request, mesh, source_file):
            source_file["path"] = "changed.fbx"

            return make_result(
                mesh_id=request.mesh_id,
                operation=request.operation,
            )

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        processor.process(self.manifest, self.request)

        self.assertEqual(
            self.manifest,
            original,
        )

    def test_handler_receives_isolated_request_copy(self):
        parameters = {"uvSetId": "UV_001"}
        request = make_request(parameters=parameters)

        def handler(handler_request, mesh, source_file):
            handler_request.parameters["uvSetId"] = "Changed"

            return make_result(
                mesh_id=handler_request.mesh_id,
                operation=handler_request.operation,
            )

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        processor.process(self.manifest, request)

        self.assertEqual(parameters["uvSetId"], "UV_001")

    def test_missing_geometry_registry_is_rejected(self):
        with self.assertRaises(UVProcessingError):
            self.processor.process({}, self.request)

    def test_non_object_geometry_registry_is_rejected(self):
        manifest = {"geometry": []}

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_non_list_mesh_registry_is_rejected(self):
        manifest = {"geometry": {"meshes": {}}}

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_unregistered_mesh_is_rejected(self):
        request = make_request(mesh_id="MSH_MISSING")

        with self.assertRaises(UVProcessingError):
            self.processor.process(self.manifest, request)

    def test_non_object_mesh_record_is_rejected(self):
        manifest = {
            "geometry": {
                "meshes": ["MSH_001"],
            },
        }

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_missing_mesh_id_is_rejected(self):
        manifest = {
            "geometry": {
                "meshes": [
                    {"sourceFileId": "SRC_001"},
                ],
            },
            "files": [
                {"fileId": "SRC_001"},
            ],
        }

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_duplicate_mesh_ids_are_rejected(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"].append(
            {
                "meshId": "MSH_001",
                "sourceFileId": "SRC_001",
            }
        )

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_missing_source_file_id_is_rejected(self):
        manifest = {
            "geometry": {
                "meshes": [
                    {"meshId": "MSH_001"},
                ],
            },
            "files": [],
        }

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_unregistered_source_file_is_rejected(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"][0]["sourceFileId"] = "MISSING"

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_duplicate_file_ids_are_rejected(self):
        manifest = make_manifest()
        manifest["files"].append(
            copy.deepcopy(manifest["files"][0])
        )

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_non_object_file_record_is_rejected(self):
        manifest = make_manifest()
        manifest["files"].append("INVALID")

        with self.assertRaises(UVProcessingError):
            self.processor.process(manifest, self.request)

    def test_unregistered_operation_is_rejected(self):
        request = make_request(operation="UnknownOperation")

        with self.assertRaises(UVProcessingError):
            self.processor.process(self.manifest, request)

    def test_invalid_request_type_is_rejected(self):
        with self.assertRaises(UVProcessingError):
            self.processor.process(self.manifest, {})

    def test_invalid_request_mesh_id_is_rejected(self):
        request = make_request(mesh_id=" ")

        with self.assertRaises(UVProcessingError):
            self.processor.process(self.manifest, request)

    def test_invalid_request_operation_is_rejected(self):
        request = make_request(operation=" ")

        with self.assertRaises(UVProcessingError):
            self.processor.process(self.manifest, request)

    def test_invalid_request_parameters_are_rejected(self):
        request = make_request(parameters=[])

        with self.assertRaises(UVProcessingError):
            self.processor.process(self.manifest, request)

    def test_contract_is_checked_before_handler_execution(self):
        called = []

        processor = UVProcessor()
        processor.register_handler(
            "GenerateUVs",
            lambda request, mesh, source_file: called.append(True),
            UVOperationContract(
                required_parameters=("uvSetId",),
            ),
        )

        with self.assertRaises(UVProcessingError):
            processor.process(self.manifest, self.request)

        self.assertEqual(called, [])

    def test_handler_exception_is_wrapped(self):
        def handler(request, mesh, source_file):
            raise RuntimeError("Handler failure")

        processor = UVProcessor()
        processor.register_handler("GenerateUVs", handler)

        with self.assertRaises(UVProcessingError):
            processor.process(self.manifest, self.request)

    def test_handler_result_is_validated(self):
        processor = UVProcessor()
        processor.register_handler(
            "GenerateUVs",
            lambda request, mesh, source_file: {},
        )

        with self.assertRaises(UVProcessingError):
            processor.process(self.manifest, self.request)

    def test_processor_does_not_modify_manifest(self):
        original = copy.deepcopy(self.manifest)

        self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(self.manifest, original)

    def test_handler_registration_rejects_invalid_operation(self):
        with self.assertRaises(ValueError):
            UVProcessor().register_handler(
                "",
                lambda request, mesh, source_file: None,
            )

    def test_handler_registration_rejects_non_callable_handler(self):
        with self.assertRaises(ValueError):
            UVProcessor().register_handler(
                "GenerateUVs",
                None,
            )

    def test_duplicate_handler_registration_is_rejected(self):
        processor = UVProcessor()
        handler = lambda request, mesh, source_file: make_result()

        processor.register_handler("GenerateUVs", handler)

        with self.assertRaises(ValueError):
            processor.register_handler("GenerateUVs", handler)

    def test_invalid_contract_is_rejected(self):
        with self.assertRaises(ValueError):
            UVProcessor().register_handler(
                "GenerateUVs",
                lambda request, mesh, source_file: make_result(),
                contract=object(),
            )


if __name__ == "__main__":
    unittest.main()