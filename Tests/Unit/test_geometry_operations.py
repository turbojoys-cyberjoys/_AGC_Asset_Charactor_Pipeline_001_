import unittest

from Pipeline.Processing.Geometry.GeometryOperationContract import (
    GeometryOperationContract,
)

from Pipeline.Processing.Geometry.GeometryOperations import (
    TRIANGULATE_MESH_OPERATION,
    RECALCULATE_NORMALS_OPERATION,
    RECALCULATE_TANGENTS_OPERATION,
    APPLY_TRANSFORM_OPERATION,
    WELD_VERTICES_OPERATION,
    REMOVE_DEGENERATE_GEOMETRY_OPERATION,
    REVERSE_FACE_ORIENTATION_OPERATION,
    GENERATE_LOD_OPERATION,
    create_triangulate_mesh_contract,
    create_recalculate_normals_contract,
    create_recalculate_tangents_contract,
    create_apply_transform_contract,
    create_weld_vertices_contract,
    create_remove_degenerate_geometry_contract,
    create_reverse_face_orientation_contract,
    create_generate_lod_contract,
    create_standard_geometry_operation_contracts,
)


class TestTriangulateMeshOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            TRIANGULATE_MESH_OPERATION,
            "TriangulateMesh",
        )

    def test_contract_factory_returns_geometry_operation_contract(self):
        contract = create_triangulate_mesh_contract()

        self.assertIsInstance(
            contract,
            GeometryOperationContract,
        )

    def test_contract_uses_standard_operation_identifier(self):
        contract = create_triangulate_mesh_contract()

        self.assertEqual(
            contract.operation,
            TRIANGULATE_MESH_OPERATION,
        )

    def test_contract_has_no_required_parameters(self):
        contract = create_triangulate_mesh_contract()

        self.assertEqual(
            contract.required_parameters,
            (),
        )

    def test_contract_has_no_optional_parameters(self):
        contract = create_triangulate_mesh_contract()

        self.assertEqual(
            contract.optional_parameters,
            (),
        )

    def test_contract_rejects_unknown_parameters(self):
        contract = create_triangulate_mesh_contract()

        self.assertFalse(
            contract.allow_unknown_parameters,
        )

    def test_empty_parameters_pass_validation(self):
        contract = create_triangulate_mesh_contract()

        errors = contract.validate_parameters({})

        self.assertEqual(errors, [])

    def test_unrecognized_parameters_fail_validation(self):
        contract = create_triangulate_mesh_contract()

        errors = contract.validate_parameters(
            {
                "algorithm": "SomeDccSpecificAlgorithm",
            }
        )

        self.assertEqual(len(errors), 1)
        self.assertIn(
            "Unsupported parameter",
            errors[0],
        )

    def test_factory_returns_independent_contract_instances(self):
        first_contract = create_triangulate_mesh_contract()
        second_contract = create_triangulate_mesh_contract()

        self.assertIsNot(
            first_contract,
            second_contract,
        )

        self.assertEqual(
            first_contract.operation,
            second_contract.operation,
        )


class TestRecalculateNormalsOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            RECALCULATE_NORMALS_OPERATION,
            "RecalculateNormals",
        )

    def test_contract_factory_returns_geometry_operation_contract(self):
        contract = create_recalculate_normals_contract()

        self.assertIsInstance(
            contract,
            GeometryOperationContract,
        )

    def test_contract_uses_standard_operation_identifier(self):
        contract = create_recalculate_normals_contract()

        self.assertEqual(
            contract.operation,
            RECALCULATE_NORMALS_OPERATION,
        )

    def test_contract_has_no_required_parameters(self):
        contract = create_recalculate_normals_contract()

        self.assertEqual(
            contract.required_parameters,
            (),
        )

    def test_contract_has_no_optional_parameters(self):
        contract = create_recalculate_normals_contract()

        self.assertEqual(
            contract.optional_parameters,
            (),
        )

    def test_contract_rejects_unknown_parameters(self):
        contract = create_recalculate_normals_contract()

        self.assertFalse(
            contract.allow_unknown_parameters,
        )

    def test_empty_parameters_pass_validation(self):
        contract = create_recalculate_normals_contract()

        errors = contract.validate_parameters({})

        self.assertEqual(errors, [])

    def test_unrecognized_parameters_fail_validation(self):
        contract = create_recalculate_normals_contract()

        errors = contract.validate_parameters(
            {
                "normalMode": "DccSpecificMode",
            }
        )

        self.assertEqual(len(errors), 1)
        self.assertIn(
            "Unsupported parameter",
            errors[0],
        )

    def test_factory_returns_independent_contract_instances(self):
        first_contract = create_recalculate_normals_contract()
        second_contract = create_recalculate_normals_contract()

        self.assertIsNot(
            first_contract,
            second_contract,
        )

        self.assertEqual(
            first_contract.operation,
            second_contract.operation,
        )


class TestStandardGeometryOperationContracts(unittest.TestCase):

    def test_factory_returns_dictionary(self):
        contracts = create_standard_geometry_operation_contracts()

        self.assertIsInstance(contracts, dict)

    def test_factory_contains_all_standard_operations(self):
        contracts = create_standard_geometry_operation_contracts()

        expected_operations = {
            TRIANGULATE_MESH_OPERATION,
            RECALCULATE_NORMALS_OPERATION,
            RECALCULATE_TANGENTS_OPERATION,
            APPLY_TRANSFORM_OPERATION,
            WELD_VERTICES_OPERATION,
            REMOVE_DEGENERATE_GEOMETRY_OPERATION,
            REVERSE_FACE_ORIENTATION_OPERATION,
            GENERATE_LOD_OPERATION,
        }

        self.assertEqual(
            set(contracts.keys()),
            expected_operations,
        )

    def test_all_contracts_use_matching_operation_identifiers(self):
        contracts = create_standard_geometry_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                self.assertIsInstance(
                    contract,
                    GeometryOperationContract,
                )

                self.assertEqual(
                    contract.operation,
                    operation,
                )

    def test_factory_returns_independent_contract_collections(self):
        first_contracts = create_standard_geometry_operation_contracts()
        second_contracts = create_standard_geometry_operation_contracts()

        self.assertIsNot(
            first_contracts,
            second_contracts,
        )

        for operation in first_contracts:
            self.assertIsNot(
                first_contracts[operation],
                second_contracts[operation],
            )

    def test_all_standard_contracts_reject_unknown_parameters(self):
        contracts = create_standard_geometry_operation_contracts()

        for operation, contract in contracts.items():
            with self.subTest(operation=operation):
                errors = contract.validate_parameters(
                    {
                        "unsupportedParameter": True,
                    }
                )

                self.assertTrue(errors)


class TestRecalculateTangentsOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            RECALCULATE_TANGENTS_OPERATION,
            "RecalculateTangents",
        )

    def test_contract_has_no_required_parameters(self):
        contract = create_recalculate_tangents_contract()

        self.assertEqual(
            contract.required_parameters,
            (),
        )

    def test_contract_has_uv_set_as_optional_parameter(self):
        contract = create_recalculate_tangents_contract()

        self.assertEqual(
            contract.optional_parameters,
            ("uvSetId",),
        )

    def test_empty_parameters_pass_validation(self):
        contract = create_recalculate_tangents_contract()

        self.assertEqual(
            contract.validate_parameters({}),
            [],
        )

    def test_uv_set_parameter_passes_validation(self):
        contract = create_recalculate_tangents_contract()

        self.assertEqual(
            contract.validate_parameters(
                {
                    "uvSetId": "UV_001",
                }
            ),
            [],
        )

    def test_unknown_parameters_are_rejected(self):
        contract = create_recalculate_tangents_contract()

        errors = contract.validate_parameters(
            {
                "algorithm": "DccSpecific",
            }
        )

        self.assertTrue(errors)


class TestApplyTransformOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            APPLY_TRANSFORM_OPERATION,
            "ApplyTransform",
        )

    def test_contract_requires_transform_matrix(self):
        contract = create_apply_transform_contract()

        self.assertEqual(
            contract.required_parameters,
            ("transformMatrix",),
        )

    def test_contract_has_no_optional_parameters(self):
        contract = create_apply_transform_contract()

        self.assertEqual(
            contract.optional_parameters,
            (),
        )

    def test_missing_transform_matrix_fails_validation(self):
        contract = create_apply_transform_contract()

        errors = contract.validate_parameters({})

        self.assertEqual(len(errors), 1)
        self.assertIn(
            "transformMatrix",
            errors[0],
        )

    def test_transform_matrix_parameter_passes_validation(self):
        contract = create_apply_transform_contract()

        errors = contract.validate_parameters(
            {
                "transformMatrix": [
                    [1.0, 0.0, 0.0, 0.0],
                    [0.0, 1.0, 0.0, 0.0],
                    [0.0, 0.0, 1.0, 0.0],
                    [0.0, 0.0, 0.0, 1.0],
                ],
            }
        )

        self.assertEqual(errors, [])

    def test_unknown_parameters_are_rejected(self):
        contract = create_apply_transform_contract()

        errors = contract.validate_parameters(
            {
                "transformMatrix": [],
                "dccMode": "Local",
            }
        )

        self.assertTrue(errors)


class TestWeldVerticesOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            WELD_VERTICES_OPERATION,
            "WeldVertices",
        )

    def test_contract_requires_tolerance(self):
        contract = create_weld_vertices_contract()

        self.assertEqual(
            contract.required_parameters,
            ("tolerance",),
        )

    def test_contract_has_boundary_preservation_as_optional_parameter(self):
        contract = create_weld_vertices_contract()

        self.assertEqual(
            contract.optional_parameters,
            ("preserveBoundary",),
        )

    def test_missing_tolerance_fails_validation(self):
        contract = create_weld_vertices_contract()

        errors = contract.validate_parameters({})

        self.assertEqual(len(errors), 1)
        self.assertIn(
            "tolerance",
            errors[0],
        )

    def test_tolerance_and_optional_parameter_pass_validation(self):
        contract = create_weld_vertices_contract()

        errors = contract.validate_parameters(
            {
                "tolerance": 0.001,
                "preserveBoundary": True,
            }
        )

        self.assertEqual(errors, [])

    def test_unknown_parameters_are_rejected(self):
        contract = create_weld_vertices_contract()

        errors = contract.validate_parameters(
            {
                "tolerance": 0.001,
                "unknownOption": True,
            }
        )

        self.assertTrue(errors)


class TestRemoveDegenerateGeometryOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            REMOVE_DEGENERATE_GEOMETRY_OPERATION,
            "RemoveDegenerateGeometry",
        )

    def test_contract_has_no_required_parameters(self):
        contract = create_remove_degenerate_geometry_contract()

        self.assertEqual(
            contract.required_parameters,
            (),
        )

    def test_contract_has_expected_optional_parameters(self):
        contract = create_remove_degenerate_geometry_contract()

        self.assertEqual(
            contract.optional_parameters,
            (
                "areaTolerance",
                "edgeLengthTolerance",
            ),
        )

    def test_empty_parameters_pass_validation(self):
        contract = create_remove_degenerate_geometry_contract()

        self.assertEqual(
            contract.validate_parameters({}),
            [],
        )

    def test_tolerance_parameters_pass_validation(self):
        contract = create_remove_degenerate_geometry_contract()

        errors = contract.validate_parameters(
            {
                "areaTolerance": 0.000001,
                "edgeLengthTolerance": 0.0001,
            }
        )

        self.assertEqual(errors, [])

    def test_unknown_parameters_are_rejected(self):
        contract = create_remove_degenerate_geometry_contract()

        errors = contract.validate_parameters(
            {
                "unknownOption": True,
            }
        )

        self.assertTrue(errors)


class TestReverseFaceOrientationOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            REVERSE_FACE_ORIENTATION_OPERATION,
            "ReverseFaceOrientation",
        )

    def test_contract_has_no_required_parameters(self):
        contract = create_reverse_face_orientation_contract()

        self.assertEqual(
            contract.required_parameters,
            (),
        )

    def test_contract_has_no_optional_parameters(self):
        contract = create_reverse_face_orientation_contract()

        self.assertEqual(
            contract.optional_parameters,
            (),
        )

    def test_empty_parameters_pass_validation(self):
        contract = create_reverse_face_orientation_contract()

        self.assertEqual(
            contract.validate_parameters({}),
            [],
        )

    def test_unknown_parameters_are_rejected(self):
        contract = create_reverse_face_orientation_contract()

        errors = contract.validate_parameters(
            {
                "reverseNormalsOnly": True,
            }
        )

        self.assertTrue(errors)


class TestGenerateLODOperation(unittest.TestCase):

    def test_operation_identifier_is_standardized(self):
        self.assertEqual(
            GENERATE_LOD_OPERATION,
            "GenerateLOD",
        )

    def test_contract_requires_target_triangle_count(self):
        contract = create_generate_lod_contract()

        self.assertEqual(
            contract.required_parameters,
            ("targetTriangleCount",),
        )

    def test_contract_has_boundary_preservation_as_optional_parameter(self):
        contract = create_generate_lod_contract()

        self.assertEqual(
            contract.optional_parameters,
            ("preserveBoundary",),
        )

    def test_missing_target_triangle_count_fails_validation(self):
        contract = create_generate_lod_contract()

        errors = contract.validate_parameters({})

        self.assertEqual(len(errors), 1)
        self.assertIn(
            "targetTriangleCount",
            errors[0],
        )

    def test_target_triangle_count_passes_validation(self):
        contract = create_generate_lod_contract()

        errors = contract.validate_parameters(
            {
                "targetTriangleCount": 1000,
            }
        )

        self.assertEqual(errors, [])

    def test_optional_boundary_parameter_passes_validation(self):
        contract = create_generate_lod_contract()

        errors = contract.validate_parameters(
            {
                "targetTriangleCount": 1000,
                "preserveBoundary": True,
            }
        )

        self.assertEqual(errors, [])

    def test_unknown_parameters_are_rejected(self):
        contract = create_generate_lod_contract()

        errors = contract.validate_parameters(
            {
                "targetTriangleCount": 1000,
                "algorithm": "DccSpecific",
            }
        )

        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()