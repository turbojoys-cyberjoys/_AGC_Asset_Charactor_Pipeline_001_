
"""Tests for the common rigging processing foundation."""

import unittest
from copy import deepcopy

from Pipeline.Processing.Rigging.RiggingProcessingRequest import (
    RiggingProcessingRequest,
)
from Pipeline.Processing.Rigging.RiggingProcessingResult import (
    RiggingProcessingResult,
)
from Pipeline.Processing.Rigging.RiggingOperationContract import (
    RiggingOperationContract,
)
from Pipeline.Processing.Rigging.RiggingProcessingOutputValidator import (
    validate_rigging_processing_output,
)
from Pipeline.Processing.Rigging.RiggingProcessor import (
    RiggingProcessor,
    RiggingProcessingError,
)


class TestRiggingProcessingModels(unittest.TestCase):
    """Verify rigging processing request and result models."""

    def test_request_stores_skeleton_and_operation(self):
        # The request must identify the skeleton and requested operation.
        request = RiggingProcessingRequest(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.assertEqual(request.skeleton_id, "SKL_001")
        self.assertEqual(request.operation, "ValidateSkeleton")

    def test_request_defaults_mesh_to_none(self):
        # Skeleton-level operations do not require a mesh target.
        request = RiggingProcessingRequest(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.assertIsNone(request.mesh_id)

    def test_request_defaults_parameters_to_empty_dictionary(self):
        # Requests without parameters should expose an empty object.
        request = RiggingProcessingRequest(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.assertEqual(request.parameters, {})

    def test_request_preserves_supplied_parameters(self):
        # Supplied operation parameters should be retained.
        parameters = {"profileId": "Humanoid_2"}

        request = RiggingProcessingRequest(
            "SKL_001",
            "ValidateSkeleton",
            parameters=parameters,
        )

        self.assertIs(request.parameters, parameters)

    def test_request_stores_optional_mesh_id(self):
        # Mesh-specific rigging operations can identify a mesh target.
        request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )

        self.assertEqual(request.mesh_id, "MSH_001")

    def test_result_defaults_to_completed(self):
        # A result should default to a successful terminal status.
        result = RiggingProcessingResult(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.assertEqual(result.status, "Completed")
        self.assertTrue(result.is_success)

    def test_result_defaults_optional_collections(self):
        # Result collections should be initialized independently.
        result = RiggingProcessingResult(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.assertEqual(result.output_file_ids, [])
        self.assertEqual(result.messages, [])

    def test_result_stores_mesh_identity(self):
        # Mesh identity must be retained for mesh-specific operations.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )

        self.assertEqual(result.mesh_id, "MSH_001")

    def test_failed_result_is_not_successful(self):
        # Failed results must not report successful completion.
        result = RiggingProcessingResult(
            "SKL_001",
            "ValidateSkeleton",
            status="Failed",
        )

        self.assertFalse(result.is_success)


class TestRiggingOperationContract(unittest.TestCase):
    """Verify rigging operation parameter contract behavior."""

    def test_accepts_required_and_optional_parameters(self):
        # A valid parameter object should pass contract validation.
        contract = RiggingOperationContract(
            required_parameters=("profileId",),
            optional_parameters=("strict",),
        )

        self.assertEqual(
            contract.validate(
                {"profileId": "Humanoid_2", "strict": True}
            ),
            [],
        )

    def test_accepts_only_required_parameters(self):
        # Optional parameters should not be required.
        contract = RiggingOperationContract(
            required_parameters=("profileId",),
            optional_parameters=("strict",),
        )

        self.assertEqual(
            contract.validate({"profileId": "Humanoid_2"}),
            [],
        )

    def test_rejects_missing_required_parameter(self):
        # Required parameter names must be present.
        contract = RiggingOperationContract(
            required_parameters=("profileId",),
        )

        errors = contract.validate({})

        self.assertTrue(errors)
        self.assertIn("profileId", errors[0])

    def test_rejects_unknown_parameter(self):
        # Undeclared parameters should be rejected by default.
        contract = RiggingOperationContract(
            required_parameters=("profileId",),
        )

        errors = contract.validate(
            {
                "profileId": "Humanoid_2",
                "unexpected": True,
            }
        )

        self.assertTrue(
            any("Unknown operation parameter" in error for error in errors)
        )

    def test_rejects_non_dictionary_parameters(self):
        # Operation parameters must be supplied as an object.
        contract = RiggingOperationContract()

        self.assertTrue(contract.validate(None))

    def test_rejects_overlapping_parameter_declarations(self):
        # A parameter cannot be both required and optional.
        with self.assertRaises(ValueError):
            RiggingOperationContract(
                required_parameters=("profileId",),
                optional_parameters=("profileId",),
            )

    def test_rejects_duplicate_parameter_names(self):
        # Parameter declarations must not contain duplicate names.
        with self.assertRaises(ValueError):
            RiggingOperationContract(
                required_parameters=("profileId", "profileId"),
            )

    def test_rejects_invalid_parameter_names(self):
        # Parameter names must be non-empty strings.
        with self.assertRaises(ValueError):
            RiggingOperationContract(
                required_parameters=("",),
            )

    def test_rejects_non_boolean_unknown_parameter_setting(self):
        # The unknown-parameter policy must be explicitly boolean.
        with self.assertRaises(ValueError):
            RiggingOperationContract(
                allow_unknown_parameters="yes",
            )

    def test_can_allow_unknown_parameters_explicitly(self):
        # An operation may opt into accepting additional parameters.
        contract = RiggingOperationContract(
            required_parameters=("profileId",),
            allow_unknown_parameters=True,
        )

        self.assertEqual(
            contract.validate(
                {
                    "profileId": "Humanoid_2",
                    "additional": True,
                }
            ),
            [],
        )


class TestRiggingProcessingOutputValidator(unittest.TestCase):
    """Verify validation of rigging handler results."""

    def setUp(self):
        # Use a mesh-targeted request to verify both identities.
        self.request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )

    def test_accepts_valid_result(self):
        # A matching result with valid fields should pass validation.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
            output_file_ids=["RIG_001"],
            messages=["Binding completed."],
        )

        self.assertEqual(
            validate_rigging_processing_output(result, self.request),
            [],
        )

    def test_rejects_wrong_result_type(self):
        # Handlers must return the common rigging result model.
        errors = validate_rigging_processing_output(
            {},
            self.request,
        )

        self.assertTrue(errors)

    def test_rejects_skeleton_identity_mismatch(self):
        # A result must refer to the requested skeleton.
        result = RiggingProcessingResult(
            "SKL_OTHER",
            "BindMesh",
            mesh_id="MSH_001",
        )

        errors = validate_rigging_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("skeleton_id" in error for error in errors)
        )

    def test_rejects_mesh_identity_mismatch(self):
        # A result must refer to the requested mesh.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_OTHER",
        )

        errors = validate_rigging_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("mesh_id" in error for error in errors)
        )

    def test_rejects_operation_mismatch(self):
        # A result must identify the requested operation.
        result = RiggingProcessingResult(
            "SKL_001",
            "OtherOperation",
            mesh_id="MSH_001",
        )

        errors = validate_rigging_processing_output(
            result,
            self.request,
        )

        self.assertTrue(
            any("operation" in error for error in errors)
        )

    def test_rejects_invalid_status(self):
        # Only the standard terminal statuses are accepted.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
            status="Unknown",
        )

        self.assertTrue(
            validate_rigging_processing_output(result, self.request)
        )

    def test_rejects_non_list_output_file_ids(self):
        # Output file references must be supplied as a list.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )
        result.output_file_ids = "RIG_001"

        errors = validate_rigging_processing_output(
            result,
            self.request,
        )

        self.assertTrue(errors)

    def test_rejects_empty_output_file_id(self):
        # Each output file identifier must be a non-empty string.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
            output_file_ids=[""],
        )

        self.assertTrue(
            validate_rigging_processing_output(result, self.request)
        )

    def test_rejects_duplicate_output_file_ids(self):
        # Output file references must be unique.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
            output_file_ids=["RIG_001", "RIG_001"],
        )

        self.assertTrue(
            validate_rigging_processing_output(result, self.request)
        )

    def test_rejects_non_string_messages(self):
        # Informational messages must contain strings only.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
            messages=[123],
        )

        self.assertTrue(
            validate_rigging_processing_output(result, self.request)
        )

    def test_rejects_non_string_error(self):
        # Error descriptions must be strings or None.
        result = RiggingProcessingResult(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
            error=123,
        )

        self.assertTrue(
            validate_rigging_processing_output(result, self.request)
        )

    def test_accepts_skeleton_only_result(self):
        # A skeleton-level operation should preserve a None mesh identity.
        request = RiggingProcessingRequest(
            "SKL_001",
            "ValidateSkeleton",
        )
        result = RiggingProcessingResult(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.assertEqual(
            validate_rigging_processing_output(result, request),
            [],
        )


class TestRiggingProcessor(unittest.TestCase):
    """Verify rigging processor resolution and handler dispatch."""

    def setUp(self):
        # Build a manifest using the existing skeleton and file registries.
        self.manifest = {
            "files": [
                {
                    "fileId": "SKL_FILE_001",
                    "role": "SkeletonSource",
                    "path": "04_Rigging/skeleton.fbx",
                    "format": "FBX",
                },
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
                    },
                    {
                        "meshId": "MSH_002",
                        "sourceFileId": "SRC_001",
                    },
                ],
            },
            "rig": {
                "skeletons": [
                    {
                        "skeletonId": "SKL_001",
                        "skeletonName": "TestSkeleton",
                        "skeletonType": "Humanoid",
                        "sourceFileId": "SKL_FILE_001",
                        "profileId": "Humanoid_2",
                    },
                ],
                "meshBindings": [],
            },
        }

        self.request = RiggingProcessingRequest(
            "SKL_001",
            "ValidateSkeleton",
        )

        self.processor = RiggingProcessor()

        # Register a basic handler that returns the request identity.
        self.processor.register_handler(
            "ValidateSkeleton",
            self._skeleton_handler,
        )

    @staticmethod
    def _skeleton_handler(
        request,
        skeleton,
        skeleton_source_file,
        mesh,
        mesh_source_file,
    ):
        # Return a result without changing any supplied registry data.
        return RiggingProcessingResult(
            request.skeleton_id,
            request.operation,
            mesh_id=request.mesh_id,
            messages=["Skeleton resolved."],
        )

    def test_registers_valid_handler(self):
        # A callable handler should be accepted for a valid operation.
        processor = RiggingProcessor()
        processor.register_handler("TestOperation", lambda *args: None)

        self.assertIn("TestOperation", processor._handlers)

    def test_rejects_empty_operation_identifier(self):
        # Operation names must be non-empty strings.
        with self.assertRaises(ValueError):
            self.processor.register_handler("", lambda *args: None)

    def test_rejects_non_callable_handler(self):
        # Handler registration requires a callable object.
        with self.assertRaises(ValueError):
            self.processor.register_handler("Other", None)

    def test_rejects_invalid_contract(self):
        # Contracts must expose a callable validate method.
        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "Other",
                lambda *args: None,
                contract=object(),
            )

    def test_rejects_duplicate_handler_registration(self):
        # Existing registrations must not be silently replaced.
        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "ValidateSkeleton",
                lambda *args: None,
            )

    def test_processes_skeleton_only_request(self):
        # A skeleton-level operation must work without a mesh target.
        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(result.skeleton_id, "SKL_001")
        self.assertIsNone(result.mesh_id)

    def test_handler_receives_registered_skeleton(self):
        # The handler should receive the resolved skeleton record.
        captured = {}

        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            captured["skeleton"] = skeleton
            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
            )

        processor = RiggingProcessor()
        processor.register_handler("Inspect", handler)

        request = RiggingProcessingRequest("SKL_001", "Inspect")
        processor.process(self.manifest, request)

        self.assertEqual(
            captured["skeleton"]["skeletonId"],
            "SKL_001",
        )

    def test_handler_receives_skeleton_source_file(self):
        # The skeleton source file must be resolved from the central registry.
        captured = {}

        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            captured["file"] = skeleton_file
            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
            )

        processor = RiggingProcessor()
        processor.register_handler("Inspect", handler)

        processor.process(
            self.manifest,
            RiggingProcessingRequest("SKL_001", "Inspect"),
        )

        self.assertEqual(
            captured["file"]["fileId"],
            "SKL_FILE_001",
        )

    def test_processes_mesh_targeted_request(self):
        # A request may resolve both a skeleton and a mesh.
        request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )

        processor = RiggingProcessor()
        processor.register_handler(
            "BindMesh",
            self._skeleton_handler,
        )

        result = processor.process(self.manifest, request)

        self.assertEqual(result.mesh_id, "MSH_001")

    def test_handler_receives_mesh_and_source_file(self):
        # Mesh-specific handlers should receive both resolved mesh records.
        captured = {}

        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            captured["mesh"] = mesh
            captured["file"] = mesh_file
            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
                mesh_id=request.mesh_id,
            )

        processor = RiggingProcessor()
        processor.register_handler("BindMesh", handler)

        request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )
        processor.process(self.manifest, request)

        self.assertEqual(captured["mesh"]["meshId"], "MSH_001")
        self.assertEqual(captured["file"]["fileId"], "SRC_001")

    def test_handler_receives_none_for_absent_mesh(self):
        # Skeleton-only handlers should receive None mesh arguments.
        captured = {}

        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            captured["mesh"] = mesh
            captured["file"] = mesh_file
            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
            )

        processor = RiggingProcessor()
        processor.register_handler("Inspect", handler)

        processor.process(
            self.manifest,
            RiggingProcessingRequest("SKL_001", "Inspect"),
        )

        self.assertIsNone(captured["mesh"])
        self.assertIsNone(captured["file"])

    def test_rejects_invalid_request_type(self):
        # Only the common rigging request model is accepted.
        with self.assertRaises(RiggingProcessingError):
            self.processor.process(self.manifest, {})

    def test_rejects_empty_skeleton_id(self):
        # A skeleton identifier is mandatory.
        request = RiggingProcessingRequest("", "ValidateSkeleton")

        with self.assertRaises(RiggingProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_invalid_mesh_id(self):
        # An explicitly supplied mesh ID must be a non-empty string.
        request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="",
        )

        with self.assertRaises(RiggingProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_non_dictionary_parameters(self):
        # Operation parameters must be an object.
        request = RiggingProcessingRequest("SKL_001", "ValidateSkeleton")
        request.parameters = []

        with self.assertRaises(RiggingProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_non_dictionary_manifest(self):
        # Manifest resolution requires an object.
        with self.assertRaises(RiggingProcessingError):
            self.processor.process(
                None,
                self.request,
            )

    def test_rejects_unknown_skeleton(self):
        # Skeletons must be registered before processing.
        request = RiggingProcessingRequest(
            "SKL_UNKNOWN",
            "ValidateSkeleton",
        )

        with self.assertRaises(RiggingProcessingError):
            self.processor.process(self.manifest, request)

    def test_rejects_unknown_skeleton_source_file(self):
        # A skeleton source file must exist in the central file registry.
        manifest = deepcopy(self.manifest)
        manifest["rig"]["skeletons"][0]["sourceFileId"] = "UNKNOWN"

        with self.assertRaises(RiggingProcessingError):
            self.processor.process(manifest, self.request)

    def test_rejects_unknown_mesh(self):
        # Mesh-targeted operations require a registered mesh.
        request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_UNKNOWN",
        )

        processor = RiggingProcessor()
        processor.register_handler("BindMesh", self._skeleton_handler)

        with self.assertRaises(RiggingProcessingError):
            processor.process(self.manifest, request)

    def test_rejects_unknown_mesh_source_file(self):
        # A mesh source file must exist in the central file registry.
        manifest = deepcopy(self.manifest)
        manifest["geometry"]["meshes"][0]["sourceFileId"] = "UNKNOWN"

        request = RiggingProcessingRequest(
            "SKL_001",
            "BindMesh",
            mesh_id="MSH_001",
        )

        processor = RiggingProcessor()
        processor.register_handler("BindMesh", self._skeleton_handler)

        with self.assertRaises(RiggingProcessingError):
            processor.process(manifest, request)

    def test_rejects_unregistered_operation(self):
        # An operation without a registered handler cannot be executed.
        with self.assertRaises(RiggingProcessingError):
            self.processor.process(
                self.manifest,
                RiggingProcessingRequest("SKL_001", "UnknownOperation"),
            )

    def test_validates_operation_contract_before_handler(self):
        # Invalid parameters must prevent handler execution.
        called = []

        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            called.append(True)
            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
            )

        processor = RiggingProcessor()
        processor.register_handler(
            "Validate",
            handler,
            RiggingOperationContract(
                required_parameters=("profileId",),
            ),
        )

        with self.assertRaises(RiggingProcessingError):
            processor.process(
                self.manifest,
                RiggingProcessingRequest("SKL_001", "Validate"),
            )

        self.assertEqual(called, [])

    def test_passes_valid_parameters_to_handler(self):
        # Valid operation parameters should reach the handler unchanged.
        captured = {}

        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            captured["parameters"] = request.parameters
            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
            )

        processor = RiggingProcessor()
        processor.register_handler(
            "Validate",
            handler,
            RiggingOperationContract(
                required_parameters=("profileId",),
            ),
        )

        request = RiggingProcessingRequest(
            "SKL_001",
            "Validate",
            parameters={"profileId": "Humanoid_2"},
        )

        processor.process(self.manifest, request)

        self.assertEqual(
            captured["parameters"],
            {"profileId": "Humanoid_2"},
        )

    def test_handler_receives_deep_copied_data(self):
        # Handler mutations must not modify the original manifest or request.
        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            skeleton["skeletonName"] = "Changed"
            skeleton_file["path"] = "changed.fbx"
            request.parameters["changed"] = True

            return RiggingProcessingResult(
                request.skeleton_id,
                request.operation,
            )

        processor = RiggingProcessor()
        processor.register_handler("Mutate", handler)

        request = RiggingProcessingRequest(
            "SKL_001",
            "Mutate",
            parameters={"original": True},
        )

        processor.process(self.manifest, request)

        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["skeletonName"],
            "TestSkeleton",
        )
        self.assertEqual(
            self.manifest["files"][0]["path"],
            "04_Rigging/skeleton.fbx",
        )
        self.assertEqual(request.parameters, {"original": True})

    def test_wraps_handler_exception(self):
        # Handler exceptions should be exposed as rigging processing errors.
        def handler(request, skeleton, skeleton_file, mesh, mesh_file):
            raise RuntimeError("Simulated rigging failure.")

        processor = RiggingProcessor()
        processor.register_handler("Fail", handler)

        with self.assertRaises(RiggingProcessingError) as context:
            processor.process(
                self.manifest,
                RiggingProcessingRequest("SKL_001", "Fail"),
            )

        self.assertIn("Simulated rigging failure.", str(context.exception))

    def test_rejects_invalid_handler_result(self):
        # Invalid result objects must not escape the processor.
        processor = RiggingProcessor()
        processor.register_handler(
            "Invalid",
            lambda *args: {},
        )

        with self.assertRaises(RiggingProcessingError):
            processor.process(
                self.manifest,
                RiggingProcessingRequest("SKL_001", "Invalid"),
            )

    def test_rejects_result_for_different_skeleton(self):
        # Handler results must retain the requested skeleton identity.
        processor = RiggingProcessor()
        processor.register_handler(
            "Mismatch",
            lambda request, skeleton, skeleton_file, mesh, mesh_file:
                RiggingProcessingResult(
                    "SKL_OTHER",
                    request.operation,
                ),
        )

        with self.assertRaises(RiggingProcessingError):
            processor.process(
                self.manifest,
                RiggingProcessingRequest("SKL_001", "Mismatch"),
            )

    def test_does_not_modify_manifest(self):
        # The common processor must not commit handler changes to the manifest.
        original_manifest = deepcopy(self.manifest)

        self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(self.manifest, original_manifest)


if __name__ == "__main__":
    unittest.main()
