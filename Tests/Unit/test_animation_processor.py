
import unittest
from copy import deepcopy

from Pipeline.Processing.Animation.AnimationProcessingRequest import (
    AnimationProcessingRequest,
)
from Pipeline.Processing.Animation.AnimationProcessingResult import (
    AnimationProcessingResult,
)
from Pipeline.Processing.Animation.AnimationOperationContract import (
    AnimationOperationContract,
)
from Pipeline.Processing.Animation.AnimationProcessingOutputValidator import (
    validate_animation_processing_output,
)
from Pipeline.Processing.Animation.AnimationProcessor import (
    AnimationProcessor,
    AnimationProcessingError,
)


def create_manifest():
    """Create a manifest containing one animation and its skeleton."""

    return {
        "files": [
            {
                "fileId": "FILE_ANIMATION",
                "role": "Animation",
                "path": "05_Animation/idle.fbx",
                "format": "fbx",
            },
            {
                "fileId": "FILE_SKELETON",
                "role": "Skeleton",
                "path": "04_Rigging/skeleton.fbx",
                "format": "fbx",
            },
        ],
        "rig": {
            "skeletons": [
                {
                    "skeletonId": "SKL_HUMANOID",
                    "skeletonName": "Humanoid",
                    "skeletonType": "Humanoid_2",
                    "sourceFileId": "FILE_SKELETON",
                }
            ]
        },
        "animations": [
            {
                "animationId": "AN_IDLE",
                "assetName": "Idle",
                "skeletonId": "SKL_HUMANOID",
                "sourceFileId": "FILE_ANIMATION",
                "clipName": "Idle",
                "clip": {
                    "startFrame": 0,
                    "endFrame": 60,
                    "frameRate": 30,
                },
                "loop": True,
                "rootMotion": {
                    "mode": "InPlace",
                    "rootBone": "Root",
                    "extractTranslation": False,
                    "extractRotation": False,
                },
            }
        ],
    }


def create_request(parameters=None):
    """Create a standard animation processing request."""

    return AnimationProcessingRequest(
        animation_id="AN_IDLE",
        operation="ValidateAnimation",
        parameters={} if parameters is None else parameters,
    )


def create_result(
    status="Completed",
    animation_id="AN_IDLE",
    skeleton_id="SKL_HUMANOID",
    operation="ValidateAnimation",
    output_file_ids=None,
    messages=None,
    error="",
):
    """Create a standard animation processing result."""

    return AnimationProcessingResult(
        animation_id=animation_id,
        skeleton_id=skeleton_id,
        operation=operation,
        status=status,
        output_file_ids=(
            [] if output_file_ids is None else output_file_ids
        ),
        messages=[] if messages is None else messages,
        error=error,
    )


class TestAnimationOperationContract(unittest.TestCase):

    def test_accepts_required_and_optional_parameters(self):
        # Required and optional parameters should both be accepted.
        contract = AnimationOperationContract(
            required_parameters=["clipName"],
            optional_parameters=["loop"],
        )

        self.assertEqual(
            contract.validate({"clipName": "Idle", "loop": True}),
            [],
        )

    def test_rejects_non_dictionary_parameters(self):
        # Operation parameters must use the common dictionary representation.
        contract = AnimationOperationContract()

        self.assertEqual(
            contract.validate(None),
            ["Operation parameters must be an object."],
        )

    def test_reports_missing_required_parameter(self):
        # Every declared required parameter must be supplied.
        contract = AnimationOperationContract(
            required_parameters=["clipName"]
        )

        self.assertEqual(
            contract.validate({}),
            ["Required parameter 'clipName' is missing."],
        )

    def test_rejects_unknown_parameter(self):
        # Undeclared parameters should be rejected by default.
        contract = AnimationOperationContract()

        self.assertEqual(
            contract.validate({"unexpected": True}),
            ["Unknown operation parameter 'unexpected'."],
        )

    def test_can_allow_unknown_parameters(self):
        # Some future operations may intentionally accept extensible parameters.
        contract = AnimationOperationContract(
            allow_unknown_parameters=True
        )

        self.assertEqual(
            contract.validate({"futureParameter": True}),
            [],
        )

    def test_rejects_duplicate_required_parameters(self):
        # Duplicate declarations make a contract ambiguous.
        with self.assertRaises(ValueError):
            AnimationOperationContract(
                required_parameters=["clipName", "clipName"]
            )

    def test_rejects_overlapping_parameter_declarations(self):
        # A parameter cannot be both required and optional.
        with self.assertRaises(ValueError):
            AnimationOperationContract(
                required_parameters=["clipName"],
                optional_parameters=["clipName"],
            )

    def test_rejects_invalid_parameter_names(self):
        # Contract parameter names must be non-empty strings.
        with self.assertRaises(ValueError):
            AnimationOperationContract(
                required_parameters=[""]
            )

    def test_rejects_non_boolean_unknown_parameter_setting(self):
        # The unknown-parameter policy must be explicitly boolean.
        with self.assertRaises(ValueError):
            AnimationOperationContract(
                allow_unknown_parameters=1
            )


class TestAnimationProcessingOutputValidator(unittest.TestCase):

    def test_accepts_valid_result(self):
        # A result matching the request should pass validation.
        request = create_request()
        result = create_result()

        self.assertEqual(
            validate_animation_processing_output(result, request),
            [],
        )

    def test_rejects_wrong_result_type(self):
        # The validator requires the dedicated result model.
        self.assertTrue(
            validate_animation_processing_output(
                {},
                create_request(),
            )
        )

    def test_rejects_animation_id_mismatch(self):
        # The result must identify the requested animation.
        result = create_result(animation_id="AN_OTHER")

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result animation_id does not match the request.",
            errors,
        )

    def test_rejects_empty_skeleton_id(self):
        # Every animation result must identify its associated skeleton.
        result = create_result(skeleton_id="")

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result skeleton_id must be a non-empty string.",
            errors,
        )

    def test_rejects_operation_mismatch(self):
        # The result operation must match the requested operation.
        result = create_result(operation="OtherOperation")

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result operation does not match the request.",
            errors,
        )

    def test_rejects_invalid_status(self):
        # Only the three common processing statuses are supported.
        result = create_result(status="Unknown")

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result status must be Completed, Failed, or Skipped.",
            errors,
        )

    def test_rejects_non_list_output_file_ids(self):
        # Output references must be supplied as a list.
        result = create_result(output_file_ids="FILE_OUTPUT")

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result output_file_ids must be a list.",
            errors,
        )

    def test_rejects_empty_output_file_id(self):
        # Every output reference must be a non-empty string.
        result = create_result(output_file_ids=[""])

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result output_file_ids must contain non-empty strings.",
            errors,
        )

    def test_rejects_duplicate_output_file_ids(self):
        # Duplicate output references are not permitted.
        result = create_result(
            output_file_ids=["FILE_A", "FILE_A"]
        )

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result output_file_ids must not contain duplicates.",
            errors,
        )

    def test_rejects_invalid_messages(self):
        # Messages must be a list containing only strings.
        result = create_result(messages=["valid", 123])

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result messages must contain only strings.",
            errors,
        )

    def test_rejects_non_string_error(self):
        # Error details must remain representable as text.
        result = create_result(error=None)

        errors = validate_animation_processing_output(
            result,
            create_request(),
        )

        self.assertIn(
            "Result error must be a string.",
            errors,
        )


class TestAnimationProcessor(unittest.TestCase):

    def setUp(self):
        self.manifest = create_manifest()
        self.request = create_request()
        self.processor = AnimationProcessor()

    def test_registers_and_executes_handler(self):
        # A registered handler should receive the resolved animation context.
        captured = {}

        def handler(
            request,
            animation,
            animation_source_file,
            skeleton,
            skeleton_source_file,
        ):
            captured["animation"] = animation
            captured["animation_source_file"] = animation_source_file
            captured["skeleton"] = skeleton
            captured["skeleton_source_file"] = skeleton_source_file

            return create_result()

        self.processor.register_handler(
            "ValidateAnimation",
            handler,
        )

        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertIsInstance(result, AnimationProcessingResult)
        self.assertEqual(
            captured["animation"]["animationId"],
            "AN_IDLE",
        )
        self.assertEqual(
            captured["animation_source_file"]["fileId"],
            "FILE_ANIMATION",
        )
        self.assertEqual(
            captured["skeleton"]["skeletonId"],
            "SKL_HUMANOID",
        )
        self.assertEqual(
            captured["skeleton_source_file"]["fileId"],
            "FILE_SKELETON",
        )

    def test_handler_receives_deep_copies(self):
        # Handler mutations must not alter the original manifest.
        def handler(
            request,
            animation,
            animation_source_file,
            skeleton,
            skeleton_source_file,
        ):
            animation["clipName"] = "Modified"
            animation_source_file["path"] = "modified.fbx"
            skeleton["skeletonName"] = "Modified"
            skeleton_source_file["path"] = "modified.fbx"

            return create_result()

        self.processor.register_handler(
            "ValidateAnimation",
            handler,
        )

        self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(
            self.manifest["animations"][0]["clipName"],
            "Idle",
        )
        self.assertEqual(
            self.manifest["files"][0]["path"],
            "05_Animation/idle.fbx",
        )
        self.assertEqual(
            self.manifest["rig"]["skeletons"][0]["skeletonName"],
            "Humanoid",
        )
        self.assertEqual(
            self.manifest["files"][1]["path"],
            "04_Rigging/skeleton.fbx",
        )

    def test_passes_request_copy_to_handler(self):
        # The handler must not be able to mutate the caller's request.
        def handler(
            request,
            animation,
            animation_source_file,
            skeleton,
            skeleton_source_file,
        ):
            request.parameters["changed"] = True
            return create_result()

        self.processor.register_handler(
            "ValidateAnimation",
            handler,
        )

        self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertNotIn("changed", self.request.parameters)

    def test_uses_operation_contract(self):
        # The processor should reject parameters outside the contract.
        contract = AnimationOperationContract(
            required_parameters=["clipName"]
        )

        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
            contract=contract,
        )

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_accepts_parameters_matching_contract(self):
        # A request satisfying its operation contract should execute.
        self.request.parameters = {"clipName": "Idle"}

        contract = AnimationOperationContract(
            required_parameters=["clipName"]
        )

        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
            contract=contract,
        )

        result = self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertTrue(result.is_success)

    def test_rejects_duplicate_handler_registration(self):
        # An operation can have only one registered handler.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "ValidateAnimation",
                lambda *args: create_result(),
            )

    def test_rejects_non_callable_handler(self):
        # A handler must be callable before it can be registered.
        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "ValidateAnimation",
                None,
            )

    def test_rejects_invalid_contract_type(self):
        # Only animation operation contracts are accepted.
        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "ValidateAnimation",
                lambda *args: create_result(),
                contract={},
            )

    def test_rejects_unregistered_operation(self):
        # Processing must not proceed without a registered handler.
        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_rejects_invalid_request_type(self):
        # The processor requires its dedicated request model.
        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                {},
            )

    def test_rejects_invalid_manifest_type(self):
        # Manifest resolution requires a dictionary.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                [],
                self.request,
            )

    def test_rejects_missing_animation(self):
        # The requested animation must exist in the manifest registry.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        self.request.animation_id = "AN_MISSING"

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_rejects_missing_animation_source_file(self):
        # An animation must reference a registered source file.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        self.manifest["animations"][0]["sourceFileId"] = "FILE_MISSING"

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_rejects_missing_animation_skeleton(self):
        # The animation's skeleton reference must resolve.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        self.manifest["animations"][0]["skeletonId"] = "SKL_MISSING"

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_rejects_missing_skeleton_source_file(self):
        # The associated skeleton must have a registered source file.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        self.manifest["rig"]["skeletons"][0]["sourceFileId"] = (
            "FILE_MISSING"
        )

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_wraps_handler_exception(self):
        # Handler exceptions should be exposed through the processor error.
        def handler(*args):
            raise RuntimeError("Animation handler failed")

        self.processor.register_handler(
            "ValidateAnimation",
            handler,
        )

        with self.assertRaisesRegex(
            AnimationProcessingError,
            "Animation handler failed",
        ):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_rejects_invalid_handler_result(self):
        # Invalid handler output must not be returned to the caller.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: {},
        )

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_rejects_result_with_wrong_skeleton(self):
        # The result skeleton must match the resolved animation skeleton.
        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(
                skeleton_id="SKL_OTHER"
            ),
        )

        with self.assertRaises(AnimationProcessingError):
            self.processor.process(
                self.manifest,
                self.request,
            )

    def test_does_not_mutate_manifest(self):
        # The processor itself must remain read-only.
        original_manifest = deepcopy(self.manifest)

        self.processor.register_handler(
            "ValidateAnimation",
            lambda *args: create_result(),
        )

        self.processor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(self.manifest, original_manifest)


if __name__ == "__main__":
    unittest.main()
