
"""Tests for the standard UV operation catalogue."""

import unittest

from Pipeline.Processing.UV.UVOperationContract import (
    UVOperationContract,
)
from Pipeline.Processing.UV.UVOperations import (
    GENERATE_PLANAR_UVS,
    GENERATE_BOX_UVS,
    GENERATE_CYLINDRICAL_UVS,
    GENERATE_SPHERICAL_UVS,
    UNWRAP_UVS,
    PACK_UV_ISLANDS,
    NORMALIZE_UVS,
    TRANSFORM_UVS,
    create_generate_planar_uvs_contract,
    create_generate_box_uvs_contract,
    create_generate_cylindrical_uvs_contract,
    create_generate_spherical_uvs_contract,
    create_unwrap_uvs_contract,
    create_pack_uv_islands_contract,
    create_normalize_uvs_contract,
    create_transform_uvs_contract,
    create_standard_uv_operation_contracts,
)


class TestUVOperationFactories(unittest.TestCase):
    """Verify individual UV operation contract factories."""

    def setUp(self):
        # Keep the expected operation definitions together so the tests
        # can check every factory using the same validation procedure.
        self.operation_definitions = {
            GENERATE_PLANAR_UVS: (
                create_generate_planar_uvs_contract,
                ("uvSetId",),
                (
                    "projectionAxis",
                    "projectionOrigin",
                    "projectionScale",
                    "normalize",
                ),
            ),
            GENERATE_BOX_UVS: (
                create_generate_box_uvs_contract,
                ("uvSetId",),
                (
                    "projectionAxis",
                    "projectionScale",
                    "normalize",
                ),
            ),
            GENERATE_CYLINDRICAL_UVS: (
                create_generate_cylindrical_uvs_contract,
                ("uvSetId",),
                (
                    "projectionAxis",
                    "seamAngle",
                    "normalize",
                ),
            ),
            GENERATE_SPHERICAL_UVS: (
                create_generate_spherical_uvs_contract,
                ("uvSetId",),
                (
                    "projectionAxis",
                    "seamAngle",
                    "normalize",
                ),
            ),
            UNWRAP_UVS: (
                create_unwrap_uvs_contract,
                ("uvSetId",),
                (
                    "method",
                    "angleThreshold",
                    "islandMargin",
                ),
            ),
            PACK_UV_ISLANDS: (
                create_pack_uv_islands_contract,
                ("uvSetId",),
                (
                    "resolution",
                    "padding",
                    "allowRotation",
                    "normalize",
                ),
            ),
            NORMALIZE_UVS: (
                create_normalize_uvs_contract,
                ("uvSetId",),
                (
                    "targetMin",
                    "targetMax",
                    "preserveAspectRatio",
                ),
            ),
            TRANSFORM_UVS: (
                create_transform_uvs_contract,
                ("uvSetId", "transform"),
                ("pivot",),
            ),
        }

    def test_all_operation_identifiers_are_non_empty_strings(self):
        # Ensure every public operation identifier is usable for handler
        # registration and request dispatch.
        for operation in self.operation_definitions:
            with self.subTest(operation=operation):
                self.assertIsInstance(operation, str)
                self.assertTrue(operation.strip())

    def test_all_factories_return_uv_operation_contracts(self):
        # Ensure every factory produces the contract type expected by
        # UVProcessor.
        for operation, definition in self.operation_definitions.items():
            factory = definition[0]

            with self.subTest(operation=operation):
                self.assertIsInstance(
                    factory(),
                    UVOperationContract,
                )

    def test_factories_define_expected_required_parameters(self):
        # Verify required parameter names remain consistent across
        # the standard operation catalogue.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                contract = factory()
                self.assertEqual(
                    contract.required_parameters,
                    expected_required,
                )

    def test_factories_define_expected_optional_parameters(self):
        # Verify each operation exposes only its declared optional
        # parameter names.
        for operation, definition in self.operation_definitions.items():
            factory, _, expected_optional = definition

            with self.subTest(operation=operation):
                contract = factory()
                self.assertEqual(
                    contract.optional_parameters,
                    expected_optional,
                )

    def test_factories_create_independent_contract_instances(self):
        # Ensure modifying one contract instance cannot affect a later
        # instance created by the same factory.
        for operation, definition in self.operation_definitions.items():
            factory = definition[0]

            with self.subTest(operation=operation):
                first = factory()
                second = factory()

                self.assertIsNot(first, second)

    def test_contracts_reject_missing_required_parameters(self):
        # An empty parameter object must fail when an operation requires
        # one or more parameters.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                contract = factory()
                errors = contract.validate({})

                if expected_required:
                    self.assertTrue(errors)
                else:
                    self.assertEqual(errors, [])

    def test_contracts_accept_required_parameters(self):
        # Supplying the required parameter names should satisfy the
        # presence checks without requiring optional parameters.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                contract = factory()
                parameters = {
                    name: "test-value"
                    for name in expected_required
                }

                self.assertEqual(
                    contract.validate(parameters),
                    [],
                )

    def test_contracts_accept_required_and_optional_parameters(self):
        # Supplying all declared parameter names should pass the
        # contract validation.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, expected_optional = definition

            with self.subTest(operation=operation):
                contract = factory()
                parameters = {
                    name: "test-value"
                    for name in (
                        expected_required + expected_optional
                    )
                }

                self.assertEqual(
                    contract.validate(parameters),
                    [],
                )

    def test_contracts_reject_unknown_parameters(self):
        # Ensure the standard contracts reject undeclared parameter
        # names rather than silently accepting misspellings.
        for operation, definition in self.operation_definitions.items():
            factory, expected_required, _ = definition

            with self.subTest(operation=operation):
                contract = factory()
                parameters = {
                    name: "test-value"
                    for name in expected_required
                }
                parameters["unknownParameter"] = "test-value"

                errors = contract.validate(parameters)

                self.assertTrue(errors)
                self.assertTrue(
                    any(
                        "Unknown operation parameter" in error
                        for error in errors
                    )
                )

    def test_all_standard_contracts_reject_unknown_parameters(self):
        # Standard operation factories must not enable unrestricted
        # parameter names.
        for operation, definition in self.operation_definitions.items():
            factory = definition[0]

            with self.subTest(operation=operation):
                contract = factory()
                self.assertFalse(contract.allow_unknown_parameters)


class TestStandardUVOperationCatalogue(unittest.TestCase):
    """Verify the combined standard UV operation catalogue."""

    def test_catalogue_contains_all_standard_operations(self):
        # Ensure every supported standard operation is available
        # through the combined catalogue factory.
        contracts = create_standard_uv_operation_contracts()

        expected_operations = {
            GENERATE_PLANAR_UVS,
            GENERATE_BOX_UVS,
            GENERATE_CYLINDRICAL_UVS,
            GENERATE_SPHERICAL_UVS,
            UNWRAP_UVS,
            PACK_UV_ISLANDS,
            NORMALIZE_UVS,
            TRANSFORM_UVS,
        }

        self.assertEqual(set(contracts.keys()), expected_operations)

    def test_catalogue_values_are_contract_instances(self):
        # Ensure the catalogue can be passed directly to code that
        # registers operation contracts with UVProcessor.
        contracts = create_standard_uv_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                self.assertIsInstance(
                    contract,
                    UVOperationContract,
                )

    def test_catalogue_instances_are_independent(self):
        # Separate catalogue requests must not share mutable contract
        # instances.
        first = create_standard_uv_operation_contracts()
        second = create_standard_uv_operation_contracts()

        self.assertIsNot(first, second)

        for operation in first:
            with self.subTest(operation=operation):
                self.assertIsNot(
                    first[operation],
                    second[operation],
                )

    def test_catalogue_contracts_reject_unknown_parameters(self):
        # Ensure every standard catalogue entry enforces its declared
        # parameter names.
        contracts = create_standard_uv_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                required_parameters = {
                    name: "test-value"
                    for name in contract.required_parameters
                }
                required_parameters["unknownParameter"] = "test-value"

                errors = contract.validate(required_parameters)

                self.assertTrue(errors)

    def test_catalogue_contracts_accept_their_required_parameters(self):
        # Verify each catalogue entry can accept a minimal valid
        # parameter object.
        contracts = create_standard_uv_operation_contracts()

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


if __name__ == "__main__":
    unittest.main()
