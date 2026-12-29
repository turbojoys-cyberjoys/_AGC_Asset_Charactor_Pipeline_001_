
import copy
import unittest

from Pipeline.Processing.Export.ExportProcessingRequest import (
    ExportProcessingRequest
)

from Pipeline.Processing.Export.ExportProcessingResult import (
    ExportProcessingResult
)

from Pipeline.Processing.Export.ExportOperationContract import (
    ExportOperationContract
)

from Pipeline.Processing.Export.ExportProcessingOutputValidator import (
    validate_export_processing_output
)

from Pipeline.Processing.Export.ExportProcessor import (
    ExportProcessor,
    ExportProcessingError
)


class TestExportProcessor(unittest.TestCase):

    def setUp(self):
        # Create a manifest with one configured target and asset version.
        self.manifest = {
            "targets": {
                "Unity": {
                    "enabled": True,
                    "exportProfile": "Unity_Generic",
                    "exportPath": "06_Export/Unity"
                }
            },
            "assetVersioning": {
                "currentVersionId": "VER_001",
                "versions": [
                    {
                        "versionId": "VER_001",
                        "versionNumber": 1
                    }
                ]
            },
            "files": [],
            "exports": [],
            "production": {
                "processingHistory": []
            }
        }

        # Prepare a valid request and result for the registered operation.
        self.request = ExportProcessingRequest(
            engine="Unity",
            version_id="VER_001",
            operation="TestExport",
            parameters={"includeMaterials": True}
        )

        self.result = ExportProcessingResult(
            engine="Unity",
            version_id="VER_001",
            operation="TestExport",
            status="Completed",
            output_files=[
                {
                    "fileId": "FILE_EXPORT_001",
                    "path": "06_Export/Unity/Character.fbx"
                }
            ]
        )

        # Register a handler using a matching operation contract.
        self.processor = ExportProcessor()
        self.handler_calls = []

        def handler(request, manifest, target, version):
            self.handler_calls.append(
                (request, manifest, target, version)
            )
            return copy.deepcopy(self.result)

        self.processor.register_handler(
            "TestExport",
            handler,
            ExportOperationContract(
                "TestExport",
                required_parameters=["includeMaterials"]
            )
        )

    def test_process_returns_handler_result(self):
        # A valid request should return the handler's result.
        result = self.processor.process(
            self.manifest,
            self.request
        )

        self.assertEqual(result.status, "Completed")
        self.assertEqual(result.engine, "Unity")

    def test_handler_receives_resolved_target(self):
        # The handler should receive the configured engine target.
        self.processor.process(self.manifest, self.request)

        target = self.handler_calls[0][2]

        self.assertEqual(target["exportProfile"], "Unity_Generic")
        self.assertEqual(target["exportPath"], "06_Export/Unity")

    def test_handler_receives_resolved_version(self):
        # The handler should receive the requested version record.
        self.processor.process(self.manifest, self.request)

        version = self.handler_calls[0][3]

        self.assertEqual(version["versionId"], "VER_001")

    def test_handler_receives_copies(self):
        # The handler should not receive references to manifest data.
        self.processor.process(self.manifest, self.request)

        handler_request, handler_manifest, handler_target, handler_version = (
            self.handler_calls[0]
        )

        self.assertIsNot(handler_request, self.request)
        self.assertIsNot(handler_manifest, self.manifest)
        self.assertIsNot(
            handler_target,
            self.manifest["targets"]["Unity"]
        )
        self.assertIsNot(
            handler_version,
            self.manifest["assetVersioning"]["versions"][0]
        )

    def test_handler_mutation_does_not_change_manifest(self):
        # Changes made to handler inputs must remain isolated.
        original = copy.deepcopy(self.manifest)

        def mutating_handler(request, manifest, target, version):
            manifest["targets"]["Unity"]["enabled"] = False
            target["exportPath"] = "Changed"
            version["versionNumber"] = 999
            return copy.deepcopy(self.result)

        processor = ExportProcessor()
        processor.register_handler(
            "TestExport",
            mutating_handler,
            ExportOperationContract(
                "TestExport",
                required_parameters=["includeMaterials"]
            )
        )

        processor.process(self.manifest, self.request)

        self.assertEqual(self.manifest, original)

    def test_process_does_not_modify_manifest(self):
        # The common processor must not commit export data itself.
        original = copy.deepcopy(self.manifest)

        self.processor.process(self.manifest, self.request)

        self.assertEqual(self.manifest, original)

    def test_rejects_invalid_request_type(self):
        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, {})

    def test_rejects_invalid_manifest_type(self):
        with self.assertRaises(ExportProcessingError):
            self.processor.process([], self.request)

    def test_rejects_empty_engine(self):
        request = ExportProcessingRequest(
            "", "VER_001", "TestExport"
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_empty_version_id(self):
        request = ExportProcessingRequest(
            "Unity", "", "TestExport"
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_unregistered_operation(self):
        request = ExportProcessingRequest(
            "Unity", "VER_001", "UnknownOperation"
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_missing_target(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["targets"] = {}

        with self.assertRaises(ExportProcessingError):
            self.processor.process(manifest, self.request)

    def test_rejects_disabled_target(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["targets"]["Unity"]["enabled"] = False

        with self.assertRaises(ExportProcessingError):
            self.processor.process(manifest, self.request)

    def test_rejects_missing_asset_version(self):
        request = ExportProcessingRequest(
            "Unity", "VER_UNKNOWN", "TestExport",
            {"includeMaterials": True}
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_duplicate_asset_version(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["assetVersioning"]["versions"].append(
            {"versionId": "VER_001"}
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(manifest, self.request)

    def test_rejects_missing_required_parameter(self):
        request = ExportProcessingRequest(
            "Unity", "VER_001", "TestExport", {}
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_unknown_parameter(self):
        request = ExportProcessingRequest(
            "Unity",
            "VER_001",
            "TestExport",
            {
                "includeMaterials": True,
                "unknownParameter": True
            }
        )

        with self.assertRaises(ExportProcessingError):
            self.processor.process(self.manifest, request)

    def test_wraps_handler_exception(self):
        def failing_handler(request, manifest, target, version):
            raise RuntimeError("Handler failure")

        processor = ExportProcessor()
        processor.register_handler(
            "TestExport",
            failing_handler,
            ExportOperationContract("TestExport")
        )

        with self.assertRaises(ExportProcessingError):
            processor.process(self.manifest, self.request)

    def test_rejects_result_with_wrong_engine(self):
        def wrong_result_handler(request, manifest, target, version):
            return ExportProcessingResult(
                "Unreal",
                "VER_001",
                "TestExport",
                "Completed"
            )

        processor = ExportProcessor()
        processor.register_handler(
            "TestExport",
            wrong_result_handler,
            ExportOperationContract("TestExport")
        )

        with self.assertRaises(ExportProcessingError):
            processor.process(self.manifest, self.request)

    def test_rejects_result_with_wrong_version(self):
        def wrong_result_handler(request, manifest, target, version):
            return ExportProcessingResult(
                "Unity",
                "VER_OTHER",
                "TestExport",
                "Completed"
            )

        processor = ExportProcessor()
        processor.register_handler(
            "TestExport",
            wrong_result_handler,
            ExportOperationContract("TestExport")
        )

        with self.assertRaises(ExportProcessingError):
            processor.process(self.manifest, self.request)

    def test_rejects_result_with_wrong_operation(self):
        def wrong_result_handler(request, manifest, target, version):
            return ExportProcessingResult(
                "Unity",
                "VER_001",
                "OtherOperation",
                "Completed"
            )

        processor = ExportProcessor()
        processor.register_handler(
            "TestExport",
            wrong_result_handler,
            ExportOperationContract("TestExport")
        )

        with self.assertRaises(ExportProcessingError):
            processor.process(self.manifest, self.request)


class TestExportOperationContract(unittest.TestCase):

    def test_accepts_valid_parameters(self):
        contract = ExportOperationContract(
            "Test",
            required_parameters=["profile"],
            optional_parameters=["includeMaterials"]
        )

        self.assertTrue(
            contract.validate({
                "profile": "Unity_Generic",
                "includeMaterials": True
            })
        )

    def test_rejects_missing_required_parameter(self):
        contract = ExportOperationContract(
            "Test",
            required_parameters=["profile"]
        )

        with self.assertRaises(ValueError):
            contract.validate({})

    def test_rejects_unknown_parameter(self):
        contract = ExportOperationContract("Test")

        with self.assertRaises(ValueError):
            contract.validate({"unknown": True})

    def test_rejects_non_dictionary_parameters(self):
        contract = ExportOperationContract("Test")

        with self.assertRaises(ValueError):
            contract.validate([])

    def test_rejects_overlapping_parameter_definitions(self):
        with self.assertRaises(ValueError):
            ExportOperationContract(
                "Test",
                required_parameters=["profile"],
                optional_parameters=["profile"]
            )


class TestExportProcessingOutputValidator(unittest.TestCase):

    def _create_result(self, **overrides):
        # Build a valid result and apply requested test variations.
        values = {
            "engine": "Unity",
            "version_id": "VER_001",
            "operation": "TestExport",
            "status": "Completed",
            "output_files": [
                {
                    "fileId": "FILE_001",
                    "path": "06_Export/Unity/Character.fbx"
                }
            ],
            "messages": [],
            "error": None
        }

        values.update(overrides)

        return ExportProcessingResult(**values)

    def test_accepts_valid_result(self):
        result = self._create_result()

        self.assertTrue(
            validate_export_processing_output(
                result,
                "Unity",
                "VER_001",
                "TestExport"
            )
        )

    def test_rejects_invalid_result_type(self):
        with self.assertRaises(ValueError):
            validate_export_processing_output({})

    def test_rejects_invalid_status(self):
        result = self._create_result(status="Unknown")

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_non_list_output_files(self):
        result = self._create_result(output_files={})

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_missing_output_file_id(self):
        result = self._create_result(
            output_files=[{"path": "Character.fbx"}]
        )

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_missing_output_path(self):
        result = self._create_result(
            output_files=[{"fileId": "FILE_001"}]
        )

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_duplicate_output_file_ids(self):
        result = self._create_result(
            output_files=[
                {"fileId": "FILE_001", "path": "a.fbx"},
                {"fileId": "FILE_001", "path": "b.fbx"}
            ]
        )

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_non_list_messages(self):
        result = self._create_result(messages="invalid")

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_non_string_message(self):
        result = self._create_result(messages=[123])

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)

    def test_rejects_non_string_error(self):
        result = self._create_result(error=123)

        with self.assertRaises(ValueError):
            validate_export_processing_output(result)


if __name__ == "__main__":
    unittest.main()
