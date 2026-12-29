import unittest

from Pipeline.Processing.Materials.MaterialProcessingRequest import (
    MaterialProcessingRequest,
)
from Pipeline.Processing.Materials.MaterialProcessingResult import (
    MaterialProcessingResult,
)
from Pipeline.Processing.Materials.MaterialOperationContract import (
    MaterialOperationContract,
)
from Pipeline.Processing.Materials.MaterialProcessingOutputValidator import (
    validate_material_processing_output,
)
from Pipeline.Processing.Materials.MaterialProcessor import (
    MaterialProcessor,
    MaterialProcessingError,
)


def make_manifest():
    return {
        "materials": [
            {
                "materialId": "MAT_001",
                "name": "BodyMaterial",
                "shader": "PBR",
                "customData": {
                    "preserve": True,
                },
            },
            {
                "materialId": "MAT_002",
                "name": "EyeMaterial",
            },
        ],
        "textures": [],
    }


def make_request(
    material_id="MAT_001",
    operation="GenerateMaterial",
    parameters=None,
):
    return MaterialProcessingRequest(
        material_id,
        operation,
        parameters,
    )


def make_result(
    material_id="MAT_001",
    operation="GenerateMaterial",
    status="Completed",
    output_file_ids=None,
    messages=None,
    error=None,
):
    return MaterialProcessingResult(
        material_id,
        operation,
        status,
        output_file_ids,
        messages,
        error,
    )


class MaterialProcessingRequestTests(unittest.TestCase):

    def test_request_stores_material_id(self):
        request = make_request()

        self.assertEqual(request.material_id, "MAT_001")

    def test_request_stores_operation(self):
        request = make_request()

        self.assertEqual(request.operation, "GenerateMaterial")

    def test_request_defaults_parameters_to_empty_dictionary(self):
        request = make_request()

        self.assertEqual(request.parameters, {})

    def test_request_preserves_supplied_parameters(self):
        parameters = {"quality": "High"}
        request = make_request(parameters=parameters)

        self.assertIs(request.parameters, parameters)


class MaterialProcessingResultTests(unittest.TestCase):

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

    def test_skipped_result_is_not_successful(self):
        result = make_result(status="Skipped")

        self.assertFalse(result.is_success)


class MaterialOperationContractTests(unittest.TestCase):

    def test_required_parameter_is_accepted(self):
        contract = MaterialOperationContract(
            required_parameters=("sourceTextureId",),
        )

        self.assertEqual(
            contract.validate({"sourceTextureId": "TEX_001"}),
            [],
        )

    def test_missing_required_parameter_is_rejected(self):
        contract = MaterialOperationContract(
            required_parameters=("sourceTextureId",),
        )

        errors = contract.validate({})

        self.assertEqual(len(errors), 1)
        self.assertIn("sourceTextureId", errors[0])

    def test_optional_parameter_is_accepted(self):
        contract = MaterialOperationContract(
            optional_parameters=("quality",),
        )

        self.assertEqual(
            contract.validate({"quality": "High"}),
            [],
        )

    def test_unknown_parameter_is_rejected_by_default(self):
        contract = MaterialOperationContract()

        errors = contract.validate({"unknown": True})

        self.assertEqual(len(errors), 1)
        self.assertIn("unknown", errors[0])

    def test_unknown_parameter_can_be_allowed(self):
        contract = MaterialOperationContract(
            allow_unknown_parameters=True,
        )

        self.assertEqual(
            contract.validate({"custom": True}),
            [],
        )

    def test_non_dictionary_parameters_are_rejected(self):
        contract = MaterialOperationContract()

        self.assertTrue(contract.validate(None))

    def test_overlapping_parameter_declarations_are_rejected(self):
        with self.assertRaises(ValueError):
            MaterialOperationContract(
                required_parameters=("quality",),
                optional_parameters=("quality",),
            )

    def test_duplicate_parameter_names_are_rejected(self):
        with self.assertRaises(ValueError):
            MaterialOperationContract(
                required_parameters=("quality", "quality"),
            )


class MaterialProcessingOutputValidatorTests(unittest.TestCase):

    def setUp(self):
        self.request = make_request()

    def test_valid_result_has_no_errors(self):
        result = make_result(
            output_file_ids=["TEX_001"],
            messages=["Material generated."],
        )

        self.assertEqual(
            validate_material_processing_output(
                result,
                self.request,
            ),
            [],
        )

    def test_wrong_result_type_is_rejected(self):
        errors = validate_material_processing_output(
            {},
            self.request,
        )

        self.assertTrue(errors)

    def test_wrong_material_id_is_rejected(self):
        result = make_result(material_id="MAT_002")

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("material_id" in error for error in errors))

    def test_wrong_operation_is_rejected(self):
        result = make_result(operation="OtherOperation")

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("operation" in error for error in errors))

    def test_invalid_status_is_rejected(self):
        result = make_result(status="Unknown")

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("status" in error for error in errors))

    def test_non_list_output_ids_are_rejected(self):
        result = make_result()
        result.output_file_ids = "TEX_001"

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("output_file_ids" in error for error in errors))

    def test_empty_output_id_is_rejected(self):
        result = make_result(output_file_ids=[""])

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(errors)

    def test_duplicate_output_ids_are_rejected(self):
        result = make_result(
            output_file_ids=["TEX_001", "TEX_001"],
        )

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("duplicate" in error for error in errors))

    def test_non_string_message_is_rejected(self):
        result = make_result(messages=[123])

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("messages" in error for error in errors))

    def test_non_string_error_is_rejected(self):
        result = make_result(error=123)

        errors = validate_material_processing_output(
            result,
            self.request,
        )

        self.assertTrue(any("error" in error for error in errors))


class MaterialProcessorTests(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.processor = MaterialProcessor()
        self.request = make_request()

        # Register a basic handler for the common test operation.
        self.processor.register_handler(
            "GenerateMaterial",
            lambda request, material: make_result(
                material_id=request.material_id,
                operation=request.operation,
                output_file_ids=["TEX_001"],
            ),
        )

    def test_successful_processing_returns_result(self):
        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertIsInstance(result, MaterialProcessingResult)
        self.assertTrue(result.is_success)

    def test_handler_receives_resolved_material(self):
        received = {}

        def handler(request, material):
            received["material"] = material

            return make_result(
                material_id=request.material_id,
                operation=request.operation,
            )

        processor = MaterialProcessor()
        processor.register_handler("GenerateMaterial", handler)

        processor.process(self.manifest, self.request)

        self.assertEqual(
            received["material"]["materialId"],
            "MAT_001",
        )

    def test_unregistered_material_is_rejected(self):
        request = make_request(material_id="MAT_MISSING")

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(self.manifest, request)

    def test_missing_material_registry_is_rejected(self):
        with self.assertRaises(MaterialProcessingError):
            self.processor.process({}, self.request)

    def test_non_list_material_registry_is_rejected(self):
        manifest = {"materials": {}}

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(manifest, self.request)

    def test_non_object_material_record_is_rejected(self):
        manifest = {"materials": ["MAT_001"]}

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(manifest, self.request)

    def test_missing_material_id_is_rejected(self):
        manifest = {"materials": [{"name": "Invalid"}]}

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(manifest, self.request)

    def test_duplicate_material_ids_are_rejected(self):
        manifest = {
            "materials": [
                {"materialId": "MAT_001"},
                {"materialId": "MAT_001"},
            ]
        }

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(manifest, self.request)

    def test_unregistered_operation_is_rejected(self):
        request = make_request(operation="UnknownOperation")

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(self.manifest, request)

    def test_invalid_request_type_is_rejected(self):
        with self.assertRaises(MaterialProcessingError):
            self.processor.process(self.manifest, {})

    def test_invalid_request_material_id_is_rejected(self):
        request = make_request(material_id=" ")

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(self.manifest, request)

    def test_invalid_request_parameters_are_rejected(self):
        request = make_request(parameters=[])

        with self.assertRaises(MaterialProcessingError):
            self.processor.process(self.manifest, request)

    def test_contract_is_checked_before_handler_execution(self):
        called = []

        processor = MaterialProcessor()
        processor.register_handler(
            "GenerateMaterial",
            lambda request, material: called.append(True),
            MaterialOperationContract(
                required_parameters=("sourceTextureId",),
            ),
        )

        with self.assertRaises(MaterialProcessingError):
            processor.process(self.manifest, self.request)

        self.assertEqual(called, [])

    def test_handler_exception_is_wrapped(self):
        def handler(request, material):
            raise RuntimeError("Handler failure")

        processor = MaterialProcessor()
        processor.register_handler("GenerateMaterial", handler)

        with self.assertRaises(MaterialProcessingError):
            processor.process(self.manifest, self.request)

    def test_handler_result_is_validated(self):
        processor = MaterialProcessor()
        processor.register_handler(
            "GenerateMaterial",
            lambda request, material: {},
        )

        with self.assertRaises(MaterialProcessingError):
            processor.process(self.manifest, self.request)

    def test_handler_cannot_mutate_manifest_material(self):
        original = make_manifest()

        def handler(request, material):
            material["name"] = "Changed"

            return make_result(
                material_id=request.material_id,
                operation=request.operation,
            )

        processor = MaterialProcessor()
        processor.register_handler("GenerateMaterial", handler)

        processor.process(original, self.request)

        self.assertEqual(
            original["materials"][0]["name"],
            "BodyMaterial",
        )

    def test_handler_cannot_mutate_request_parameters(self):
        parameters = {"quality": "High"}
        request = make_request(parameters=parameters)

        def handler(handler_request, material):
            handler_request.parameters["quality"] = "Changed"

            return make_result(
                material_id=handler_request.material_id,
                operation=handler_request.operation,
            )

        processor = MaterialProcessor()
        processor.register_handler("GenerateMaterial", handler)

        processor.process(self.manifest, request)

        self.assertEqual(parameters["quality"], "High")

    def test_processor_does_not_modify_manifest(self):
        original = make_manifest()

        self.processor.process(original, self.request)

        self.assertEqual(original, make_manifest())

    def test_handler_registration_rejects_invalid_operation(self):
        with self.assertRaises(ValueError):
            MaterialProcessor().register_handler(
                "",
                lambda request, material: None,
            )

    def test_handler_registration_rejects_non_callable_handler(self):
        with self.assertRaises(ValueError):
            MaterialProcessor().register_handler(
                "GenerateMaterial",
                None,
            )

    def test_duplicate_handler_registration_is_rejected(self):
        processor = MaterialProcessor()
        handler = lambda request, material: make_result()

        processor.register_handler("GenerateMaterial", handler)

        with self.assertRaises(ValueError):
            processor.register_handler("GenerateMaterial", handler)

    def test_invalid_contract_is_rejected(self):
        with self.assertRaises(ValueError):
            MaterialProcessor().register_handler(
                "GenerateMaterial",
                lambda request, material: make_result(),
                contract=object(),
            )


if __name__ == "__main__":
    unittest.main()