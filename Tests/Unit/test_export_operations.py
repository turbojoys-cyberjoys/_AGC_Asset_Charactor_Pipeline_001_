
import unittest

from Pipeline.Processing.Export import ExportOperations
from Pipeline.Processing.Export.ExportOperations import (
    create_validate_export_contract,
    create_prepare_export_contract,
    create_export_geometry_contract,
    create_export_rig_contract,
    create_export_animations_contract,
    create_export_materials_contract,
    create_export_textures_contract,
    create_validate_export_output_contract,
    create_package_export_contract,
    create_standard_export_operation_contracts
)


class TestExportOperations(unittest.TestCase):

    def setUp(self):
        # Define the expected parameter interface for every standard operation.
        self.expected_contracts = {
            ExportOperations.VALIDATE_EXPORT: (
                set(),
                {
                    "strict",
                    "validateSourceFiles",
                    "validateTarget"
                }
            ),
            ExportOperations.PREPARE_EXPORT: (
                set(),
                {
                    "includeMeshes",
                    "includeSkeleton",
                    "includeAnimations",
                    "includeMaterials",
                    "includeTextures"
                }
            ),
            ExportOperations.EXPORT_GEOMETRY: (
                set(),
                {
                    "meshIds",
                    "includeLODs"
                }
            ),
            ExportOperations.EXPORT_RIG: (
                set(),
                {
                    "includeSkinning",
                    "includeBlendShapes"
                }
            ),
            ExportOperations.EXPORT_ANIMATIONS: (
                set(),
                {
                    "animationIds",
                    "bakeAnimation",
                    "sampleRate"
                }
            ),
            ExportOperations.EXPORT_MATERIALS: (
                set(),
                {
                    "materialIds",
                    "includeTextures"
                }
            ),
            ExportOperations.EXPORT_TEXTURES: (
                set(),
                {
                    "textureIds",
                    "preserveColorSpace",
                    "maxTextureSize"
                }
            ),
            ExportOperations.VALIDATE_EXPORT_OUTPUT: (
                set(),
                {
                    "verifyFiles",
                    "verifyPaths",
                    "verifyFormats"
                }
            ),
            ExportOperations.PACKAGE_EXPORT: (
                {"packageName"},
                {
                    "includeDependencies",
                    "overwriteExisting"
                }
            )
        }

    def test_standard_operation_identifiers(self):
        # Ensure the standard catalogue exposes exactly the expected operations.
        contracts = create_standard_export_operation_contracts()

        self.assertEqual(
            set(contracts.keys()),
            set(self.expected_contracts.keys())
        )

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                self.assertEqual(contract.operation, operation)

    def test_standard_contract_parameter_definitions(self):
        # Ensure each operation declares its exact required and optional parameters.
        contracts = create_standard_export_operation_contracts()

        for operation, expected in self.expected_contracts.items():
            with self.subTest(operation=operation):
                required, optional = expected
                contract = contracts[operation]

                self.assertEqual(contract.required_parameters, required)
                self.assertEqual(contract.optional_parameters, optional)

    def test_standard_contracts_accept_valid_parameters(self):
        # Supply every declared parameter to verify each contract accepts its interface.
        contracts = create_standard_export_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                parameters = {
                    parameter: None
                    for parameter in (
                        contract.required_parameters |
                        contract.optional_parameters
                    )
                }

                self.assertTrue(contract.validate(parameters))

    def test_standard_contracts_reject_unknown_parameters(self):
        # Ensure every operation rejects parameters outside its declared interface.
        contracts = create_standard_export_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                parameters = {
                    parameter: None
                    for parameter in (
                        contract.required_parameters |
                        contract.optional_parameters
                    )
                }
                parameters["unknownParameter"] = True

                with self.assertRaises(ValueError):
                    contract.validate(parameters)

    def test_package_export_requires_package_name(self):
        # Ensure package creation cannot proceed without its required package name.
        contract = create_package_export_contract()

        with self.assertRaises(ValueError):
            contract.validate({})

        self.assertTrue(
            contract.validate({"packageName": "CharacterExport"})
        )

    def test_standard_contract_factory_returns_fresh_contracts(self):
        # Ensure separate catalogue requests do not share mutable contract objects.
        first = create_standard_export_operation_contracts()
        second = create_standard_export_operation_contracts()

        self.assertIsNot(first, second)

        for operation in first:
            with self.subTest(operation=operation):
                self.assertIsNot(first[operation], second[operation])

                self.assertEqual(
                    first[operation].required_parameters,
                    second[operation].required_parameters
                )
                self.assertEqual(
                    first[operation].optional_parameters,
                    second[operation].optional_parameters
                )

    def test_individual_contract_factories(self):
        # Ensure every individual factory returns its corresponding operation contract.
        factories = (
            (create_validate_export_contract,
             ExportOperations.VALIDATE_EXPORT),
            (create_prepare_export_contract,
             ExportOperations.PREPARE_EXPORT),
            (create_export_geometry_contract,
             ExportOperations.EXPORT_GEOMETRY),
            (create_export_rig_contract,
             ExportOperations.EXPORT_RIG),
            (create_export_animations_contract,
             ExportOperations.EXPORT_ANIMATIONS),
            (create_export_materials_contract,
             ExportOperations.EXPORT_MATERIALS),
            (create_export_textures_contract,
             ExportOperations.EXPORT_TEXTURES),
            (create_validate_export_output_contract,
             ExportOperations.VALIDATE_EXPORT_OUTPUT),
            (create_package_export_contract,
             ExportOperations.PACKAGE_EXPORT)
        )

        for factory, expected_operation in factories:
            with self.subTest(operation=expected_operation):
                contract = factory()

                self.assertEqual(
                    contract.operation,
                    expected_operation
                )

    def test_individual_contract_factories_return_independent_objects(self):
        # Ensure repeated calls to an individual factory return separate objects.
        first = create_export_geometry_contract()
        second = create_export_geometry_contract()

        self.assertIsNot(first, second)

        first.optional_parameters.add("temporaryParameter")

        self.assertNotIn(
            "temporaryParameter",
            second.optional_parameters
        )


if __name__ == "__main__":
    unittest.main()
