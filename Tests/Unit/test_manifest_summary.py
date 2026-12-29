
import copy
import unittest

from ManifestSummary import build_manifest_summary


class TestManifestSummary(unittest.TestCase):

    def setUp(self):
        # Create a representative manifest for summary tests.
        self.manifest = {
            "metadata": {
                "manifestSchemaVersion": "1.0",
                "pipelineVersion": "0.1.0",
            },
            "identity": {
                "assetId": "CHR_001",
                "displayName": "Warrior",
                "assetType": "Character",
                "characterType": "Humanoid",
                "artStyle": "Stylized",
            },
            "assetVersioning": {
                "currentVersionId": "VER_001",
            },
            "files": [
                {"fileId": "FILE_001"},
                {"fileId": "FILE_002"},
            ],
            "geometry": {
                "meshes": [
                    {"meshId": "MSH_001"},
                    {"meshId": "MSH_002"},
                ],
            },
            "rig": {
                "skeletons": [
                    {"skeletonId": "SKL_001"},
                ],
            },
            "animations": [
                {"animationId": "AN_001"},
                {"animationId": "AN_002"},
            ],
            "materials": [
                {"materialId": "MAT_001"},
            ],
            "textures": [
                {"textureId": "TEX_001"},
                {"textureId": "TEX_002"},
                {"textureId": "TEX_003"},
            ],
            "exports": [
                {"exportId": "EXP_001"},
            ],
            "production": {
                "status": "InProgress",
                "currentStage": "Rigging",
                "generationHistory": [
                    {"generationId": "GEN_001"},
                ],
                "processingHistory": [
                    {"processingId": "PROC_001"},
                    {"processingId": "PROC_002"},
                ],
                "validationHistory": [
                    {"validationId": "VAL_001"},
                ],
                "approvalHistory": [],
            },
        }

    def test_build_summary_returns_asset_identity(self):
        # Verify that identity information is included in the summary.
        summary = build_manifest_summary(self.manifest)

        self.assertEqual(summary["assetId"], "CHR_001")
        self.assertEqual(summary["displayName"], "Warrior")
        self.assertEqual(summary["assetType"], "Character")
        self.assertEqual(summary["characterType"], "Humanoid")
        self.assertEqual(summary["artStyle"], "Stylized")

    def test_build_summary_returns_manifest_metadata(self):
        # Verify that manifest and pipeline versions are included.
        summary = build_manifest_summary(self.manifest)

        self.assertEqual(summary["manifestSchemaVersion"], "1.0")
        self.assertEqual(summary["pipelineVersion"], "0.1.0")

    def test_build_summary_returns_current_version(self):
        # Verify that the current asset version is included.
        summary = build_manifest_summary(self.manifest)

        self.assertEqual(summary["currentVersionId"], "VER_001")

    def test_build_summary_returns_production_state(self):
        # Verify that the current production state is included.
        summary = build_manifest_summary(self.manifest)

        self.assertEqual(summary["productionStatus"], "InProgress")
        self.assertEqual(summary["currentStage"], "Rigging")

    def test_build_summary_counts_asset_records(self):
        # Verify that all supported asset collections are counted.
        summary = build_manifest_summary(self.manifest)

        expected_counts = {
            "files": 2,
            "meshes": 2,
            "skeletons": 1,
            "animations": 2,
            "materials": 1,
            "textures": 3,
            "exports": 1,
        }

        self.assertEqual(summary["counts"], expected_counts)

    def test_build_summary_counts_production_history(self):
        # Verify that each production history collection is counted.
        summary = build_manifest_summary(self.manifest)

        expected_counts = {
            "generation": 1,
            "processing": 2,
            "validation": 1,
            "approval": 0,
        }

        self.assertEqual(summary["historyCounts"], expected_counts)

    def test_build_summary_handles_missing_optional_sections(self):
        # Verify that missing sections produce zero counts and None values.
        summary = build_manifest_summary({})

        self.assertIsNone(summary["assetId"])
        self.assertIsNone(summary["currentVersionId"])
        self.assertIsNone(summary["productionStatus"])

        for count in summary["counts"].values():
            self.assertEqual(count, 0)

        for count in summary["historyCounts"].values():
            self.assertEqual(count, 0)

    def test_build_summary_does_not_modify_manifest(self):
        # Verify that summary generation does not change the input.
        original_manifest = copy.deepcopy(self.manifest)

        build_manifest_summary(self.manifest)

        self.assertEqual(self.manifest, original_manifest)

    def test_build_summary_rejects_non_dictionary_root(self):
        # Verify that unsupported root types are rejected.
        invalid_roots = [
            None,
            [],
            "invalid",
            123,
        ]

        for manifest in invalid_roots:
            with self.subTest(manifest=manifest):
                with self.assertRaises(TypeError):
                    build_manifest_summary(manifest)


if __name__ == "__main__":
    unittest.main()
