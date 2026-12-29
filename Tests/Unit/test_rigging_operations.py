
"""Tests for the standard rigging operation catalogue."""

import unittest

from Pipeline.Processing.Rigging.RiggingOperationContract import (
    RiggingOperationContract,
)
from Pipeline.Processing.Rigging.RiggingOperations import (
    VALIDATE_SKELETON,
    MAP_SKELETON_TO_CANONICAL,
    BIND_MESH,
    UNBIND_MESH,
    CONFIGURE_SKINNING,
    NORMALIZE_SKIN_WEIGHTS,
    LIMIT_SKIN_INFLUENCES,
    TRANSFER_SKIN_WEIGHTS,
    create_validate_skeleton_contract,
    create_map_skeleton_to_canonical_contract,
    create_bind_mesh_contract,
    create_unbind_mesh_contract,
    create_configure_skinning_contract,
    create_normalize_skin_weights_contract,
    create_limit_skin_influences_contract,
    create_transfer_skin_weights_contract,
    create_standard_rigging_operation_contracts,
)


class TestRiggingOperationFactories(unittest.TestCase):
    """Verify individual rigging operation contract factories."""

    def setUp(self):
        # Keep all standard definitions together for consistent testing.
        self.operation_definitions = {
            VALIDATE_SKELETON: (
                create_validate_skeleton_contract,
                (),
                (
                    "strict",
                    "validateHierarchy",
                    "validateNaming",
                ),
            ),
            MAP_SKELETON_TO_CANONICAL: (
                create_map_skeleton_to_canonical_contract,
                ("targetProfileId",),
                (
                    "mappingRules",
                    "allowUnmappedBones",
                ),
            ),
            BIND_MESH: (
                create_bind_mesh_contract,
                (),
                (
                    "weightMode",
                    "maxInfluences",
                    "normalizeWeights",
                ),
            ),
            UNBIND_MESH: (
                create_unbind_mesh_contract,
                (),
                ("preserveWeights",),
            ),
            CONFIGURE_SKINNING: (
                create_configure_skinning_contract,
                ("weightMode",),
                (
                    "maxInfluences",
                    "normalizeWeights",
                ),
            ),
            NORMALIZE_SKIN_WEIGHTS: (
                create_normalize_skin_weights_contract,
                (),
                (
                    "tolerance",
                    "zeroWeightPolicy",
                ),
            ),
            LIMIT_SKIN_INFLUENCES: (
                create_limit_skin_influences_contract,
                ("maxInfluences",),
                (
                    "preserveTotalWeight",
                    "zeroWeightPolicy",
                ),
            ),
            TRANSFER_SKIN_WEIGHTS: (
                create_transfer_skin_weights_contract,
                ("sourceMeshId",),
                (
                    "method",
                    "maxDistance",
                    "normalizeWeights",
                ),
            ),
        }

    def test_all_operation_identifiers_are_non_empty_strings(self):
        # Operation identifiers must be suitable for handler registration.
        for operation in self.operation_definitions:
            with self.subTest(operation=operation):
                self.assertIsInstance(operation, str)
                self.assertTrue(operation.strip())

    def test_all_factories_return_contract_instances(self):
        # Every factory must produce the contract type expected by
        # RiggingProcessor.
        for operation, definition in self.operation_definitions.items():
            factory = definition[0]

            with self.subTest(operation=operation):
                self.assertIsInstance(
                    factory(),
                    RiggingOperationContract,
                )

    def test_factories_define_expected_required_parameters(self):
        # Required parameter declarations must remain consistent.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                self.assertEqual(
                    factory().required_parameters,
                    expected_required,
                )

    def test_factories_define_expected_optional_parameters(self):
        # Optional parameter declarations must remain consistent.
        for operation, definition in self.operation_definitions.items():
            factory, _, expected_optional = definition

            with self.subTest(operation=operation):
                self.assertEqual(
                    factory().optional_parameters,
                    expected_optional,
                )

    def test_factories_create_independent_instances(self):
        # Separate factory calls must not share mutable contract objects.
        for operation, definition in self.operation_definitions.items():
            factory = definition[0]

            with self.subTest(operation=operation):
                self.assertIsNot(factory(), factory())

    def test_factories_reject_unknown_parameters(self):
        # Standard contracts must reject undeclared parameter names.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                parameters = {
                    name: "test-value"
                    for name in expected_required
                }
                parameters["unknownParameter"] = "test-value"

                errors = factory().validate(parameters)

                self.assertTrue(errors)
                self.assertTrue(
                    any(
                        "Unknown operation parameter" in error
                        for error in errors
                    )
                )

    def test_factories_accept_required_parameters(self):
        # Supplying required names alone must satisfy presence checks.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                parameters = {
                    name: "test-value"
                    for name in expected_required
                }

                self.assertEqual(
                    factory().validate(parameters),
                    [],
                )

    def test_factories_accept_all_declared_parameters(self):
        # Supplying required and optional names must pass validation.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, expected_optional = definition

            with self.subTest(operation=operation):
                parameters = {
                    name: "test-value"
                    for name in (
                        expected_required + expected_optional
                    )
                }

                self.assertEqual(
                    factory().validate(parameters),
                    [],
                )

    def test_factories_report_missing_required_parameters(self):
        # Operations with required parameters must reject empty objects.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                errors = factory().validate({})

                if expected_required:
                    self.assertTrue(errors)
                    self.assertTrue(
                        any(
                            "Required parameter" in error
                            for error in errors
                        )
                    )
                else:
                    self.assertEqual(errors, [])

    def test_all_factories_disallow_unknown_parameters(self):
        # The standard catalogue must not silently accept undeclared names.
        for operation, definition in self.operation_definitions.items():
            factory = definition[0]

            with self.subTest(operation=operation):
                self.assertFalse(
                    factory().allow_unknown_parameters
                )


class TestStandardRiggingOperationCatalogue(unittest.TestCase):
    """Verify the combined standard rigging operation catalogue."""

    def test_catalogue_contains_all_standard_operations(self):
        # The combined factory must expose all eight standard operations.
        contracts = create_standard_rigging_operation_contracts()

        expected_operations = {
            VALIDATE_SKELETON,
            MAP_SKELETON_TO_CANONICAL,
            BIND_MESH,
            UNBIND_MESH,
            CONFIGURE_SKINNING,
            NORMALIZE_SKIN_WEIGHTS,
            LIMIT_SKIN_INFLUENCES,
            TRANSFER_SKIN_WEIGHTS,
        }

        self.assertEqual(set(contracts), expected_operations)

    def test_catalogue_values_are_contract_instances(self):
        # Every catalogue entry must be directly usable by the processor.
        contracts = create_standard_rigging_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                self.assertIsInstance(
                    contract,
                    RiggingOperationContract,
                )

    def test_catalogue_calls_create_independent_instances(self):
        # Separate catalogue requests must not share contract objects.
        first = create_standard_rigging_operation_contracts()
        second = create_standard_rigging_operation_contracts()

        self.assertIsNot(first, second)

        for operation in first:
            with self.subTest(operation=operation):
                self.assertIsNot(
                    first[operation],
                    second[operation],
                )

    def test_catalogue_contracts_accept_minimal_parameters(self):
        # Every operation must accept an object containing its required names.
        contracts = create_standard_rigging_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                parameters = {
                    name: "test-value"
                    for name in contract.required_parameters
                }

                self.assertEqual(
                    contract.validate(parameters),
                    [],
                )

    def test_catalogue_contracts_reject_unknown_parameters(self):
        # Every standard operation must reject undeclared names.
        contracts = create_standard_rigging_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                parameters = {
                    name: "test-value"
                    for name in contract.required_parameters
                }
                parameters["unknownParameter"] = "test-value"

                self.assertTrue(contract.validate(parameters))


if __name__ == "__main__":
    unittest.main()
