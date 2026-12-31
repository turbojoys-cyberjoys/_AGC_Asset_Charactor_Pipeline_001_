
"""End-to-end tests for the common asset pipeline orchestration flow."""

import json
import tempfile
import unittest
from pathlib import Path

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.PipelineState import PipelineState
from Pipeline.Orchestration.PipelineOrchestrator import (
    PipelineOrchestrationError,
    PipelineOrchestrator,
)
from Pipeline.Orchestration.PipelineStageFactory import (
    create_initial_version_stage,
    create_validation_stage,
)


class TestPipelineOrchestrationIntegration(unittest.TestCase):
    """Verify orchestration with the real Core and Validation services."""

    def setUp(self):
        # Resolve the repository's actual built-in validation configuration.
        self.project_root = Path(__file__).resolve().parents[2]
        self.validation_config_directory = (
            self.project_root / "Config" / "ValidationRules"
        )

        # Ensure the integration test cannot silently use a missing config path.
        self.assertTrue(
            self.validation_config_directory.is_dir(),
            "Validation rule directory was not found: {}".format(
                self.validation_config_directory
            ),
        )

    def _create_job(self, asset_root):
        # Use the same immutable asset definition contract as production jobs.
        definition = AssetDefinition(
            display_name="Integration Test Character",
            art_style="Stylized",
            description="End-to-end orchestration integration test.",
        )

        return AssetJob(
            asset_definition=definition,
            asset_root=asset_root,
        )

    def _create_validation_stage(self):
        # Construct the real validation service through its production factory.
        return create_validation_stage(
            config_directory=self.validation_config_directory,
        )

    def test_orchestrator_runs_version_and_validation_stages(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create an isolated output location for the integration run.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            # Connect the real version manager and validation service.
            stages = [
                create_initial_version_stage(),
                self._create_validation_stage(),
            ]

            orchestrator = PipelineOrchestrator(stages)

            # Execute initialization, versioning, validation, and persistence.
            completed_job = orchestrator.run(job)

            self.assertIs(completed_job, job)
            self.assertIs(job.state, PipelineState.SUCCEEDED)

            # Confirm that both configured stages returned runtime results.
            self.assertIn("InitialVersion", job.result)
            self.assertIn("Validation", job.result)

            validation_result = job.result["Validation"]

            # Confirm that the real validation service executed all configured
            # built-in rules, rather than relying on a mocked service.
            self.assertEqual(len(validation_result.results), 8)

            # Read the manifest saved by the real orchestrator.
            manifest_path = asset_root / "CharacterManifest.json"
            self.assertTrue(manifest_path.is_file())

            with manifest_path.open("r", encoding="utf-8") as manifest_file:
                persisted_manifest = json.load(manifest_file)

            # Confirm that the initial version was created and persisted.
            versioning = persisted_manifest["assetVersioning"]
            current_version_id = versioning["currentVersionId"]

            self.assertIsInstance(current_version_id, str)
            self.assertTrue(current_version_id)
            self.assertEqual(len(versioning["versions"]), 1)
            self.assertEqual(
                versioning["versions"][0]["versionId"],
                current_version_id,
            )

            # Confirm that validation targeted the version created immediately
            # before the validation stage.
            validation_history = (
                persisted_manifest["production"]["validationHistory"]
            )

            self.assertEqual(len(validation_history), 1)
            self.assertEqual(
                validation_history[0]["targetVersionId"],
                current_version_id,
            )
            self.assertEqual(len(validation_history[0]["results"]), 8)

            # Confirm that the stage result and persisted history agree.
            self.assertEqual(
                validation_result.history_record["validationId"],
                validation_history[0]["validationId"],
            )

    def test_validation_stage_fails_without_an_initial_version(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create a fresh asset job with no versioning stage configured.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            # Validation must not run against a manifest without a current
            # version, even though the real validation service is available.
            orchestrator = PipelineOrchestrator([
                self._create_validation_stage(),
            ])

            with self.assertRaises(PipelineOrchestrationError) as error:
                orchestrator.run(job)

            # Confirm that the orchestrator records the failed job state.
            self.assertIs(job.state, PipelineState.FAILED)
            self.assertIn(
                "current version",
                str(error.exception).lower(),
            )

            # Confirm that the initialized manifest remains persisted.
            manifest_path = asset_root / "CharacterManifest.json"
            self.assertTrue(manifest_path.is_file())

            with manifest_path.open("r", encoding="utf-8") as manifest_file:
                persisted_manifest = json.load(manifest_file)

            # No version or validation history should be fabricated.
            self.assertIsNone(
                persisted_manifest["assetVersioning"]["currentVersionId"]
            )
            self.assertEqual(
                persisted_manifest["assetVersioning"]["versions"],
                [],
            )
            self.assertEqual(
                persisted_manifest["production"]["validationHistory"],
                [],
            )


if __name__ == "__main__":
    unittest.main()
