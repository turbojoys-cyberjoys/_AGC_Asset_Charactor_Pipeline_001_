
import unittest

from Pipeline.Processing.Geometry.GeometryProcessingRequest import (
    GeometryProcessingRequest,
)
from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)
from Pipeline.Processing.Geometry.GeometryProcessor import (
    GeometryProcessingError,
    GeometryProcessor,
)


def make_manifest():
    """Build a minimal manifest for geometry processing tests."""
    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "SourceModel",
                "path": "02_Source/character.fbx",
                "format": "FBX",
            }
        ],
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_001",
                    "sourceFileId": "SRC_001",
                    "name": "Body",
                }
            ]
        },
    }


def make_request():
    """Build a valid geometry processing request."""
    return GeometryProcessingRequest(
        mesh_id="MSH_001",
        operation="OptimizeMesh",
        parameters={
            "preserveMaterials": True,
        },
    )


class TestGeometryProcessor(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.request = make_request()
        self.processor = GeometryProcessor()

    def make_success_handler(self):
        """Create a handler that returns a successful processing result."""

        def handler(request, mesh_record, source_file_record):
            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation=request.operation,
                status="Completed",
                output_file_ids=["OUT_001"],
                messages=["Geometry optimization completed."],
            )

        return handler

    def test_register_and_execute_handler(self):
        # Register a handler for the requested operation.
        self.processor.register_handler(
            "OptimizeMesh",
            self.make_success_handler(),
        )

        # Dispatch the geometry processing request.
        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertIsInstance(result, GeometryProcessingResult)
        self.assertTrue(result.is_success)
        self.assertEqual(result.mesh_id, "MSH_001")
        self.assertEqual(result.operation, "OptimizeMesh")
        self.assertEqual(result.output_file_ids, ["OUT_001"])

    def test_handler_receives_resolved_mesh_and_source_file(self):
        received = {}

        def handler(request, mesh_record, source_file_record):
            received["request"] = request
            received["mesh"] = mesh_record
            received["source_file"] = source_file_record

            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation=request.operation,
                status="Completed",
            )

        # Register the handler and execute the operation.
        self.processor.register_handler("OptimizeMesh", handler)
        self.processor.process(self.manifest, self.request)

        self.assertEqual(
            received["mesh"]["meshId"],
            "MSH_001",
        )
        self.assertEqual(
            received["mesh"]["sourceFileId"],
            "SRC_001",
        )
        self.assertEqual(
            received["source_file"]["fileId"],
            "SRC_001",
        )
        self.assertIsInstance(
            received["request"],
            GeometryProcessingRequest,
        )

    def test_handler_receives_independent_record_copies(self):
        original_manifest = make_manifest()

        def handler(request, mesh_record, source_file_record):
            # Modify the handler inputs to verify they are independent copies.
            mesh_record["name"] = "Modified"
            source_file_record["path"] = "Modified.fbx"
            request.parameters["preserveMaterials"] = False

            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation=request.operation,
                status="Completed",
            )

        self.processor.register_handler("OptimizeMesh", handler)

        self.processor.process(
            original_manifest,
            make_request(),
        )

        # Confirm handler changes did not modify the original manifest.
        self.assertEqual(
            original_manifest["geometry"]["meshes"][0]["name"],
            "Body",
        )
        self.assertEqual(
            original_manifest["files"][0]["path"],
            "02_Source/character.fbx",
        )

    def test_failed_processing_result_is_returned(self):
        def handler(request, mesh_record, source_file_record):
            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation=request.operation,
                status="Failed",
                error="Optimization failed.",
            )

        # Register a handler that reports an operation failure.
        self.processor.register_handler("OptimizeMesh", handler)

        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertFalse(result.is_success)
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error, "Optimization failed.")

    def test_invalid_request_type_is_rejected(self):
        with self.assertRaises(GeometryProcessingError):
            self.processor.process(
                self.manifest,
                {},
            )

    def test_non_object_manifest_is_rejected(self):
        with self.assertRaises(GeometryProcessingError):
            self.processor.process(
                [],
                self.request,
            )

    def test_empty_mesh_id_is_rejected(self):
        request = GeometryProcessingRequest(
            mesh_id="",
            operation="OptimizeMesh",
        )

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(self.manifest, request)

    def test_empty_operation_is_rejected(self):
        request = GeometryProcessingRequest(
            mesh_id="MSH_001",
            operation="",
        )

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(self.manifest, request)

    def test_non_object_parameters_are_rejected(self):
        request = GeometryProcessingRequest(
            mesh_id="MSH_001",
            operation="OptimizeMesh",
            parameters=[],
        )

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(self.manifest, request)

    def test_missing_geometry_section_is_rejected(self):
        manifest = make_manifest()
        del manifest["geometry"]

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(manifest, self.request)

    def test_missing_mesh_is_rejected(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"] = []

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(manifest, self.request)

    def test_duplicate_mesh_id_is_rejected(self):
        manifest = make_manifest()

        # Introduce a duplicate logical mesh identifier.
        manifest["geometry"]["meshes"].append(
            {
                "meshId": "MSH_001",
                "sourceFileId": "SRC_001",
            }
        )

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(manifest, self.request)

    def test_missing_mesh_source_file_id_is_rejected(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"][0]["sourceFileId"] = ""

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(manifest, self.request)

    def test_missing_source_file_record_is_rejected(self):
        manifest = make_manifest()
        manifest["files"] = []

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(manifest, self.request)

    def test_duplicate_source_file_id_is_rejected(self):
        manifest = make_manifest()

        # Introduce a duplicate file identifier.
        manifest["files"].append(
            {
                "fileId": "SRC_001",
                "role": "SourceModel",
                "path": "02_Source/duplicate.fbx",
                "format": "FBX",
            }
        )

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(manifest, self.request)

    def test_unregistered_operation_is_rejected(self):
        with self.assertRaises(GeometryProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_duplicate_handler_registration_is_rejected(self):
        handler = self.make_success_handler()

        self.processor.register_handler("OptimizeMesh", handler)

        with self.assertRaises(GeometryProcessingError):
            self.processor.register_handler("OptimizeMesh", handler)

    def test_non_callable_handler_is_rejected(self):
        with self.assertRaises(GeometryProcessingError):
            self.processor.register_handler(
                "OptimizeMesh",
                "not a handler",
            )

    def test_empty_operation_registration_is_rejected(self):
        with self.assertRaises(GeometryProcessingError):
            self.processor.register_handler(
                "",
                self.make_success_handler(),
            )

    def test_handler_exception_is_wrapped(self):
        def handler(request, mesh_record, source_file_record):
            raise RuntimeError("Simulated DCC failure.")

        # Register a handler that simulates a DCC execution failure.
        self.processor.register_handler("OptimizeMesh", handler)

        with self.assertRaises(GeometryProcessingError) as context:
            self.processor.process(
                self.manifest,
                self.request,
            )

        self.assertIsInstance(
            context.exception.__cause__,
            RuntimeError,
        )

    def test_invalid_handler_result_type_is_rejected(self):
        def handler(request, mesh_record, source_file_record):
            return {}

        self.processor.register_handler("OptimizeMesh", handler)

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_result_for_different_mesh_is_rejected(self):
        def handler(request, mesh_record, source_file_record):
            return GeometryProcessingResult(
                mesh_id="MSH_UNKNOWN",
                operation=request.operation,
                status="Completed",
            )

        self.processor.register_handler("OptimizeMesh", handler)

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_result_for_different_operation_is_rejected(self):
        def handler(request, mesh_record, source_file_record):
            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation="DifferentOperation",
                status="Completed",
            )

        self.processor.register_handler("OptimizeMesh", handler)

        with self.assertRaises(GeometryProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )


if __name__ == "__main__":
    unittest.main()
