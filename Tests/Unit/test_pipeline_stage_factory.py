import unittest
from unittest.mock import Mock

from Pipeline.Orchestration.PipelineStageFactory import (
    create_initial_version_stage,
    create_validation_stage,
)
from Pipeline.Orchestration.PipelineStage import PipelineStage
from Pipeline.Validation.ValidationRequest import ValidationRequest


class TestInitialVersionStageFactory(unittest.TestCase):

    def test_returns_pipeline_stage_with_stable_id(self):
        stage = create_initial_version_stage(
            version_creator=Mock(return_value={"versionId": "VER_001"})
        )
        self.assertIsInstance(stage, PipelineStage)
        self.assertEqual(stage.stage_id, "InitialVersion")

    def test_delegates_version_creation_with_configured_description(self):
        creator = Mock(return_value={"versionId": "VER_001"})
        manifest = {"assetVersioning": {"versions": []}}
        stage = create_initial_version_stage(
            "Initial",
            "Initial version created.",
            version_creator=creator,
        )
        result = stage.execute({"manifest": manifest})
        creator.assert_called_once_with(
            manifest,
            "Initial",
            "Initial version created.",
        )
        self.assertEqual(result, {"versionId": "VER_001"})

    def test_rejects_non_string_change_type(self):
        with self.assertRaises(TypeError):
            create_initial_version_stage(change_type=1)

    def test_rejects_empty_change_type(self):
        with self.assertRaises(ValueError):
            create_initial_version_stage(change_type=" ")

    def test_rejects_non_string_description(self):
        with self.assertRaises(TypeError):
            create_initial_version_stage(description=None)

    def test_rejects_empty_description(self):
        with self.assertRaises(ValueError):
            create_initial_version_stage(description=" ")

    def test_rejects_non_callable_version_creator(self):
        with self.assertRaises(TypeError):
            create_initial_version_stage(version_creator=object())

    def test_rejects_missing_manifest(self):
        stage = create_initial_version_stage(version_creator=Mock())
        with self.assertRaises(ValueError):
            stage.execute({})

    def test_propagates_version_manager_errors(self):
        creator = Mock(side_effect=RuntimeError("version failed"))
        stage = create_initial_version_stage(version_creator=creator)
        with self.assertRaisesRegex(RuntimeError, "version failed"):
            stage.execute({"manifest": {}})


class FakeValidationService:

    def __init__(self, result=None):
        self.result = result
        self.calls = []

    def execute(self, manifest, request, context=None):
        self.calls.append((manifest, request, context))
        return self.result


class TestValidationStageFactory(unittest.TestCase):

    def setUp(self):
        self.manifest = {
            "assetVersioning": {"currentVersionId": "VER_001"},
            "production": {"validationHistory": []},
        }
        self.service = FakeValidationService(result="validation-result")

    def test_returns_pipeline_stage_with_stable_id(self):
        stage = create_validation_stage(
            config_directory="Config/ValidationRules",
            service=self.service,
        )
        self.assertIsInstance(stage, PipelineStage)
        self.assertEqual(stage.stage_id, "Validation")

    def test_creates_service_once_with_config_directory(self):
        factory = Mock(return_value=self.service)
        stage = create_validation_stage(
            config_directory="Config/ValidationRules",
            service_factory=factory,
        )
        self.assertIsInstance(stage, PipelineStage)
        factory.assert_called_once_with(
            config_directory="Config/ValidationRules"
        )

    def test_requires_config_directory_without_injected_service(self):
        with self.assertRaises(ValueError):
            create_validation_stage(config_directory=None)

    def test_rejects_non_callable_service_factory(self):
        with self.assertRaises(TypeError):
            create_validation_stage(
                config_directory="rules",
                service_factory=object(),
            )

    def test_rejects_service_without_execute(self):
        with self.assertRaises(TypeError):
            create_validation_stage(
                config_directory=None,
                service=object(),
            )

    def test_rejects_non_callable_context_factory(self):
        with self.assertRaises(TypeError):
            create_validation_stage(
                config_directory=None,
                service=self.service,
                validation_context_factory=object(),
            )

    def test_builds_request_from_current_manifest_version(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
            rule_ids=("GEO_001",),
            categories=("geometry",),
            target_file_ids=("FILE_001",),
        )
        context = {
            "manifest": self.manifest,
            "geometry": {"meshStatistics": []},
        }
        result = stage.execute(context)
        self.assertEqual(result, "validation-result")

        manifest, request, passed_context = self.service.calls[0]
        self.assertIs(manifest, self.manifest)
        self.assertIsInstance(request, ValidationRequest)
        self.assertEqual(request.target_version_id, "VER_001")
        self.assertEqual(request.rule_ids, ("GEO_001",))
        self.assertEqual(request.categories, ("geometry",))
        self.assertEqual(request.target_file_ids, ("FILE_001",))
        self.assertIs(passed_context, context)

    def test_passes_full_pipeline_context_by_default(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
        )
        context = {
            "manifest": self.manifest,
            "geometry": {"meshStatistics": []},
        }
        stage.execute(context)
        self.assertIs(self.service.calls[0][2], context)

    def test_uses_custom_validation_context_factory(self):
        custom_context = {
            "manifest": self.manifest,
            "geometry": {"meshStatistics": []},
        }
        context_factory = Mock(return_value=custom_context)
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
            validation_context_factory=context_factory,
        )
        pipeline_context = {"manifest": self.manifest}
        stage.execute(pipeline_context)
        context_factory.assert_called_once_with(pipeline_context)
        self.assertIs(self.service.calls[0][2], custom_context)

    def test_accepts_none_from_custom_context_factory(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
            validation_context_factory=lambda context: None,
        )
        stage.execute({"manifest": self.manifest})
        self.assertIsNone(self.service.calls[0][2])

    def test_rejects_invalid_custom_context_result(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
            validation_context_factory=lambda context: [],
        )
        with self.assertRaises(TypeError):
            stage.execute({"manifest": self.manifest})

    def test_rejects_missing_manifest(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
        )
        with self.assertRaises(ValueError):
            stage.execute({})

    def test_rejects_invalid_manifest_root(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
        )
        with self.assertRaises(ValueError):
            stage.execute({"manifest": []})

    def test_rejects_missing_versioning_section(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
        )
        with self.assertRaises(ValueError):
            stage.execute({"manifest": {}})

    def test_rejects_missing_current_version(self):
        stage = create_validation_stage(
            config_directory=None,
            service=self.service,
        )
        manifest = {"assetVersioning": {"currentVersionId": None}}
        with self.assertRaises(ValueError):
            stage.execute({"manifest": manifest})

    def test_propagates_validation_service_errors(self):
        service = FakeValidationService()
        service.execute = Mock(
            side_effect=RuntimeError("validation failed")
        )
        stage = create_validation_stage(
            config_directory=None,
            service=service,
        )
        with self.assertRaisesRegex(RuntimeError, "validation failed"):
            stage.execute({"manifest": self.manifest})


if __name__ == "__main__":
    unittest.main()
