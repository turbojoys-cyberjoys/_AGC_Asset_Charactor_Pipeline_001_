import unittest

from Pipeline.Processing.Materials.MaterialOperations import (
    SET_MATERIAL_PROPERTIES,
    ASSIGN_TEXTURE,
    REMOVE_TEXTURE_ASSIGNMENT,
    SET_MATERIAL_PARAMETER,
    RENAME_MATERIAL,
    COPY_MATERIAL_PROPERTIES,
    STANDARD_MATERIAL_OPERATIONS,
    create_set_material_properties_contract,
    create_assign_texture_contract,
    create_remove_texture_assignment_contract,
    create_set_material_parameter_contract,
    create_rename_material_contract,
    create_copy_material_properties_contract,
    create_standard_material_operation_contracts,
)


class MaterialOperationCatalogueTests(unittest.TestCase):

    def test_standard_operation_count(self):
        self.assertEqual(len(STANDARD_MATERIAL_OPERATIONS), 6)

    def test_standard_operation_names_are_unique(self):
        self.assertEqual(
            len(STANDARD_MATERIAL_OPERATIONS),
            len(set(STANDARD_MATERIAL_OPERATIONS)),
        )

    def test_set_material_properties_operation_name(self):
        self.assertEqual(
            SET_MATERIAL_PROPERTIES,
            "SetMaterialProperties",
        )

    def test_assign_texture_operation_name(self):
        self.assertEqual(
            ASSIGN_TEXTURE,
            "AssignTexture",
        )

    def test_remove_texture_assignment_operation_name(self):
        self.assertEqual(
            REMOVE_TEXTURE_ASSIGNMENT,
            "RemoveTextureAssignment",
        )

    def test_set_material_parameter_operation_name(self):
        self.assertEqual(
            SET_MATERIAL_PARAMETER,
            "SetMaterialParameter",
        )

    def test_rename_material_operation_name(self):
        self.assertEqual(
            RENAME_MATERIAL,
            "RenameMaterial",
        )

    def test_copy_material_properties_operation_name(self):
        self.assertEqual(
            COPY_MATERIAL_PROPERTIES,
            "CopyMaterialProperties",
        )


class SetMaterialPropertiesContractTests(unittest.TestCase):

    def setUp(self):
        self.contract = create_set_material_properties_contract()

    def test_properties_are_required(self):
        self.assertTrue(self.contract.validate({}))

    def test_properties_are_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "properties": {"metallic": 0.5},
            }),
            [],
        )

    def test_replace_existing_is_optional(self):
        self.assertEqual(
            self.contract.validate({
                "properties": {"metallic": 0.5},
                "replaceExisting": True,
            }),
            [],
        )

    def test_unknown_parameter_is_rejected(self):
        self.assertTrue(
            self.contract.validate({
                "properties": {},
                "unknown": True,
            })
        )


class AssignTextureContractTests(unittest.TestCase):

    def setUp(self):
        self.contract = create_assign_texture_contract()

    def test_texture_id_is_required(self):
        self.assertTrue(
            self.contract.validate({
                "textureSlot": "BaseColor",
            })
        )

    def test_texture_slot_is_required(self):
        self.assertTrue(
            self.contract.validate({
                "textureId": "TEX_001",
            })
        )

    def test_required_parameters_are_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "textureId": "TEX_001",
                "textureSlot": "BaseColor",
            }),
            [],
        )

    def test_uv_set_id_is_optional(self):
        self.assertEqual(
            self.contract.validate({
                "textureId": "TEX_001",
                "textureSlot": "BaseColor",
                "uvSetId": "UV_001",
            }),
            [],
        )

    def test_unknown_parameter_is_rejected(self):
        self.assertTrue(
            self.contract.validate({
                "textureId": "TEX_001",
                "textureSlot": "BaseColor",
                "unknown": True,
            })
        )


class RemoveTextureAssignmentContractTests(unittest.TestCase):

    def setUp(self):
        self.contract = create_remove_texture_assignment_contract()

    def test_texture_slot_is_required(self):
        self.assertTrue(self.contract.validate({}))

    def test_texture_slot_is_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "textureSlot": "Normal",
            }),
            [],
        )

    def test_unknown_parameter_is_rejected(self):
        self.assertTrue(
            self.contract.validate({
                "textureSlot": "Normal",
                "unknown": True,
            })
        )


class SetMaterialParameterContractTests(unittest.TestCase):

    def setUp(self):
        self.contract = create_set_material_parameter_contract()

    def test_parameter_name_is_required(self):
        self.assertTrue(
            self.contract.validate({
                "value": 0.5,
            })
        )

    def test_value_is_required(self):
        self.assertTrue(
            self.contract.validate({
                "parameterName": "Metallic",
            })
        )

    def test_scalar_value_is_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "parameterName": "Metallic",
                "value": 0.5,
            }),
            [],
        )

    def test_compound_value_is_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "parameterName": "BaseColor",
                "value": [1.0, 0.5, 0.25, 1.0],
            }),
            [],
        )

    def test_unknown_parameter_is_rejected(self):
        self.assertTrue(
            self.contract.validate({
                "parameterName": "Metallic",
                "value": 0.5,
                "unknown": True,
            })
        )


class RenameMaterialContractTests(unittest.TestCase):

    def setUp(self):
        self.contract = create_rename_material_contract()

    def test_name_is_required(self):
        self.assertTrue(self.contract.validate({}))

    def test_name_is_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "name": "BodyMaterial_New",
            }),
            [],
        )

    def test_unknown_parameter_is_rejected(self):
        self.assertTrue(
            self.contract.validate({
                "name": "BodyMaterial_New",
                "unknown": True,
            })
        )


class CopyMaterialPropertiesContractTests(unittest.TestCase):

    def setUp(self):
        self.contract = create_copy_material_properties_contract()

    def test_source_material_id_is_required(self):
        self.assertTrue(
            self.contract.validate({
                "propertyNames": ["metallic"],
            })
        )

    def test_property_names_are_required(self):
        self.assertTrue(
            self.contract.validate({
                "sourceMaterialId": "MAT_002",
            })
        )

    def test_required_parameters_are_accepted(self):
        self.assertEqual(
            self.contract.validate({
                "sourceMaterialId": "MAT_002",
                "propertyNames": ["metallic", "roughness"],
            }),
            [],
        )

    def test_overwrite_existing_is_optional(self):
        self.assertEqual(
            self.contract.validate({
                "sourceMaterialId": "MAT_002",
                "propertyNames": ["metallic"],
                "overwriteExisting": True,
            }),
            [],
        )

    def test_unknown_parameter_is_rejected(self):
        self.assertTrue(
            self.contract.validate({
                "sourceMaterialId": "MAT_002",
                "propertyNames": ["metallic"],
                "unknown": True,
            })
        )


class StandardMaterialContractFactoryTests(unittest.TestCase):

    def test_factory_returns_all_standard_operations(self):
        contracts = create_standard_material_operation_contracts()

        self.assertEqual(
            set(contracts.keys()),
            set(STANDARD_MATERIAL_OPERATIONS),
        )

    def test_factory_returns_independent_contract_instances(self):
        first = create_standard_material_operation_contracts()
        second = create_standard_material_operation_contracts()

        for operation in STANDARD_MATERIAL_OPERATIONS:
            self.assertIsNot(
                first[operation],
                second[operation],
            )

    def test_every_standard_operation_has_a_contract(self):
        contracts = create_standard_material_operation_contracts()

        for operation in STANDARD_MATERIAL_OPERATIONS:
            with self.subTest(operation=operation):
                self.assertTrue(
                    callable(contracts[operation].validate)
                )


if __name__ == "__main__":
    unittest.main()