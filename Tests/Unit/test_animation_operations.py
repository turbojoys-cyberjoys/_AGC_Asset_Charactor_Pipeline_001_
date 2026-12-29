
import unittest

from Pipeline.Processing.Animation.AnimationOperations import (
    VALIDATE_ANIMATION,
    RETARGET_ANIMATION,
    SET_ANIMATION_FRAME_RANGE,
    SET_ANIMATION_FRAME_RATE,
    CONFIGURE_ANIMATION_LOOP,
    CONFIGURE_ROOT_MOTION,
    RENAME_ANIMATION,
    DUPLICATE_ANIMATION,
    create_validate_animation_contract,
    create_retarget_animation_contract,
    create_set_animation_frame_range_contract,
    create_set_animation_frame_rate_contract,
    create_configure_animation_loop_contract,
    create_configure_root_motion_contract,
    create_rename_animation_contract,
    create_duplicate_animation_contract,
    create_standard_animation_operation_contracts,
)


class TestAnimationOperationFactories(unittest.TestCase):

    def test_validate_animation_contract(self):
        # Validation accepts optional validation policy switches.
        contract = create_validate_animation_contract()

        self.assertEqual(contract.required_parameters, ())
        self.assertEqual(
            contract.optional_parameters,
            (
                "strict",
                "validateFrameRange",
                "validateSkeletonReference",
                "validateRootMotion",
            ),
        )

    def test_retarget_animation_contract(self):
        # Retargeting requires a destination skeleton.
        contract = create_retarget_animation_contract()

        self.assertEqual(
            contract.required_parameters,
            ("targetSkeletonId",),
        )
        self.assertEqual(
            contract.optional_parameters,
            ("mappingRules", "allowUnmappedBones"),
        )

    def test_set_animation_frame_range_contract(self):
        # Frame-range changes require both boundary values.
        contract = create_set_animation_frame_range_contract()

        self.assertEqual(
            contract.required_parameters,
            ("startFrame", "endFrame"),
        )
        self.assertEqual(
            contract.optional_parameters,
            ("preserveDuration",),
        )

    def test_set_animation_frame_rate_contract(self):
        # Frame-rate changes require the target frame rate.
        contract = create_set_animation_frame_rate_contract()

        self.assertEqual(
            contract.required_parameters,
            ("frameRate",),
        )
        self.assertEqual(
            contract.optional_parameters,
            ("resample",),
        )

    def test_configure_animation_loop_contract(self):
        # Loop configuration requires an explicit loop setting.
        contract = create_configure_animation_loop_contract()

        self.assertEqual(
            contract.required_parameters,
            ("loop",),
        )
        self.assertEqual(
            contract.optional_parameters,
            ("loopStartFrame", "loopEndFrame"),
        )

    def test_configure_root_motion_contract(self):
        # Root-motion configuration requires an explicit mode.
        contract = create_configure_root_motion_contract()

        self.assertEqual(
            contract.required_parameters,
            ("mode",),
        )
        self.assertEqual(
            contract.optional_parameters,
            (
                "rootBone",
                "extractTranslation",
                "extractRotation",
            ),
        )

    def test_rename_animation_contract(self):
        # Renaming requires the replacement name.
        contract = create_rename_animation_contract()

        self.assertEqual(
            contract.required_parameters,
            ("name",),
        )
        self.assertEqual(contract.optional_parameters, ())

    def test_duplicate_animation_contract(self):
        # Duplication requires a new animation identity.
        contract = create_duplicate_animation_contract()

        self.assertEqual(
            contract.required_parameters,
            ("newAnimationId",),
        )
        self.assertEqual(
            contract.optional_parameters,
            ("name",),
        )


class TestStandardAnimationOperationContracts(unittest.TestCase):

    def test_catalogue_contains_all_standard_operations(self):
        # The standard catalogue should expose all eight operation names.
        contracts = create_standard_animation_operation_contracts()

        self.assertEqual(
            set(contracts.keys()),
            {
                VALIDATE_ANIMATION,
                RETARGET_ANIMATION,
                SET_ANIMATION_FRAME_RANGE,
                SET_ANIMATION_FRAME_RATE,
                CONFIGURE_ANIMATION_LOOP,
                CONFIGURE_ROOT_MOTION,
                RENAME_ANIMATION,
                DUPLICATE_ANIMATION,
            },
        )

    def test_catalogue_contains_eight_contracts(self):
        # Every standard operation should have exactly one contract.
        contracts = create_standard_animation_operation_contracts()

        self.assertEqual(len(contracts), 8)

    def test_catalogue_values_are_contract_instances(self):
        # Every catalogue entry must use the common contract type.
        from Pipeline.Processing.Animation.AnimationOperationContract import (
            AnimationOperationContract,
        )

        contracts = create_standard_animation_operation_contracts()

        for contract in contracts.values():
            self.assertIsInstance(
                contract,
                AnimationOperationContract,
            )

    def test_catalogue_creates_fresh_instances(self):
        # Separate catalogue requests must not share contract objects.
        first = create_standard_animation_operation_contracts()
        second = create_standard_animation_operation_contracts()

        for operation in first:
            self.assertIsNot(
                first[operation],
                second[operation],
            )

    def test_catalogue_contract_instances_are_independent(self):
        # Mutating one contract's optional policy must not affect another.
        contracts = create_standard_animation_operation_contracts()

        contracts[VALIDATE_ANIMATION].optional_parameters = ()

        self.assertEqual(
            contracts[RETARGET_ANIMATION].required_parameters,
            ("targetSkeletonId",),
        )


class TestAnimationOperationContractValidation(unittest.TestCase):

    def test_retarget_rejects_missing_target_skeleton(self):
        # A retarget request must identify its destination skeleton.
        contract = create_retarget_animation_contract()

        self.assertEqual(
            contract.validate({}),
            [
                "Required parameter 'targetSkeletonId' is missing."
            ],
        )

    def test_frame_range_rejects_missing_end_frame(self):
        # Both frame boundaries must be supplied.
        contract = create_set_animation_frame_range_contract()

        self.assertEqual(
            contract.validate({"startFrame": 0}),
            [
                "Required parameter 'endFrame' is missing."
            ],
        )

    def test_frame_rate_rejects_unknown_parameter(self):
        # Undeclared frame-rate parameters are rejected.
        contract = create_set_animation_frame_rate_contract()

        self.assertEqual(
            contract.validate(
                {
                    "frameRate": 30,
                    "unknown": True,
                }
            ),
            [
                "Unknown operation parameter 'unknown'."
            ],
        )

    def test_root_motion_accepts_minimal_parameters(self):
        # A root-motion request needs only its mode at contract level.
        contract = create_configure_root_motion_contract()

        self.assertEqual(
            contract.validate({"mode": "InPlace"}),
            [],
        )

    def test_duplicate_animation_accepts_minimal_parameters(self):
        # A duplication request needs only the new animation ID.
        contract = create_duplicate_animation_contract()

        self.assertEqual(
            contract.validate(
                {"newAnimationId": "AN_IDLE_COPY"}
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
