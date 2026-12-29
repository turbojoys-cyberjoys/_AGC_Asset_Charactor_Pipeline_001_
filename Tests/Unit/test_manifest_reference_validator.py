
import unittest

from ManifestReferenceValidator import validate_manifest_references


def make_manifest():
    return {
        "files": [
            {"fileId": "SRC_001"},
            {"fileId": "SRC_002"},
        ],
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_Body",
                    "sourceFileId": "SRC_001",
                }
            ]
        },
        "rig": {
            "skeletons": [
                {
                    "skeletonId": "SKL_Humanoid_2",
                    "sourceFileId": "SRC_002",
                }
            ],
            "meshBindings": [
                {
                    "meshId": "MSH_Body",
                    "skeletonId": "SKL_Humanoid_2",
                }
            ],
        },
        "animations": [
            {
                "animationId": "AN_Idle",
                "skeletonId": "SKL_Humanoid_2",
                "sourceFileId": "SRC_002",
            }
        ],
    }


class ManifestReferenceValidatorTests(unittest.TestCase):

    def test_valid_references_have_no_errors(self):
        self.assertEqual(
            validate_manifest_references(make_manifest()),
            [],
        )

    def test_unknown_mesh_source_file_is_reported(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"][0]["sourceFileId"] = "SRC_MISSING"

        errors = validate_manifest_references(manifest)

        self.assertIn(
            "geometry.meshes[0].sourceFileId references unknown ID "
            "'SRC_MISSING'.",
            errors,
        )

    def test_unknown_skeleton_source_file_is_reported(self):
        manifest = make_manifest()
        manifest["rig"]["skeletons"][0]["sourceFileId"] = "SRC_MISSING"

        errors = validate_manifest_references(manifest)

        self.assertIn(
            "rig.skeletons[0].sourceFileId references unknown ID "
            "'SRC_MISSING'.",
            errors,
        )

    def test_unknown_mesh_binding_is_reported(self):
        manifest = make_manifest()
        manifest["rig"]["meshBindings"][0]["meshId"] = "MSH_MISSING"

        errors = validate_manifest_references(manifest)

        self.assertIn(
            "rig.meshBindings[0].meshId references unknown ID "
            "'MSH_MISSING'.",
            errors,
        )

    def test_unknown_skeleton_binding_is_reported(self):
        manifest = make_manifest()
        manifest["rig"]["meshBindings"][0]["skeletonId"] = "SKL_MISSING"

        errors = validate_manifest_references(manifest)

        self.assertIn(
            "rig.meshBindings[0].skeletonId references unknown ID "
            "'SKL_MISSING'.",
            errors,
        )

    def test_unknown_animation_references_are_reported(self):
        manifest = make_manifest()
        manifest["animations"][0]["sourceFileId"] = "SRC_MISSING"
        manifest["animations"][0]["skeletonId"] = "SKL_MISSING"

        errors = validate_manifest_references(manifest)

        self.assertEqual(len(errors), 2)

        self.assertTrue(
            any("animations[0].sourceFileId" in e for e in errors)
        )

        self.assertTrue(
            any("animations[0].skeletonId" in e for e in errors)
        )

    def test_duplicate_mesh_ids_are_reported(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"].append({
            "meshId": "MSH_Body",
            "sourceFileId": "SRC_001",
        })

        errors = validate_manifest_references(manifest)

        self.assertIn(
            "Duplicate meshId 'MSH_Body' in geometry.meshes.",
            errors,
        )

    def test_empty_reference_is_reported(self):
        manifest = make_manifest()
        manifest["geometry"]["meshes"][0]["sourceFileId"] = ""

        errors = validate_manifest_references(manifest)

        self.assertIn(
            "geometry.meshes[0].sourceFileId must be a non-empty string.",
            errors,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
