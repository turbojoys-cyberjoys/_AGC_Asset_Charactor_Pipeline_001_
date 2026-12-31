
"""Unit tests for the engine import orchestration stage factory."""

import unittest

from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from Pipeline.Orchestration.EngineImportStageFactory import (
    create_engine_import_stage,
)


class FakeEngineRegistry:
    """Capture engine registry dispatch calls."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def import_export(
        self,
        engine,
        export_record,
        target_record,
        project_root,
    ):
        # Preserve the exact dispatch arguments for assertions.
        self.calls.append({
            "engine": engine,
            "export_record": export_record,
            "target_record": target_record,
            "project_root": project_root,
        })

        if self.error is not None:
            raise self.error

        return self.result


class TestEngineImportStageFactory(unittest.TestCase):
    """Verify orchestration delegates to the configured engine registry."""

    def setUp(self):
        # Prepare a representative manifest with one engine target and export.
        self.target_record = {
            "enabled": True,
            "exportProfile": "Unity",
            "exportPath": "07_Engine/Unity",
        }

        self.export_record = {
            "exportId": "EXP_UNITY_001",
            "engine": "Unity",
            "exportProfile": "Unity",
            "versionId": "VER_001",
            "status": "Completed",
            "files": [
                {
                    "fileId": "FILE_FBX",
                    "path": "06_Export/Unity/CHR_Test.fbx",
                },
            ],
        }

        self.manifest = {
            "targets": {
                "Unity": self.target_record,
            },
            "exports": [
                self.export_record,
            ],
        }

        # Build the shared context expected by the orchestrator.
        self.context = {
            "manifest": self.manifest,
            "asset_root": "CharacterAsset",
            "stage_results": {},
        }

        self.result = EngineAdapterResult(
            engine="Unity",
            export_id="EXP_UNITY_001",
            status="Completed",
            imported_file_paths=(
                "Assets/Characters/CHR_Test/CHR_Test.fbx",
            ),
        )

        self.registry = FakeEngineRegistry(
            result=self.result,
        )

        self.registry_calls = []
        self.export_id_calls = []
        self.project_root_calls = []

    def _registry_factory(self, context):
        # Capture the pipeline context used to construct the registry.
        self.registry_calls.append(context)
        return self.registry

    def _export_id_factory(self, context):
        # Capture the context used to select the export.
        self.export_id_calls.append(context)
        return "EXP_UNITY_001"

    def _project_root_factory(self, context, target_record):
        # Capture the selected target and return its engine project root.
        self.project_root_calls.append((context, target_record))
        return "C:/Projects/UnityCharacter"

    def _create_stage(self, **overrides):
        # Keep the default stage configuration consistent across tests.
        arguments = {
            "engine": "Unity",
            "registry_factory": self._registry_factory,
            "export_id_factory": self._export_id_factory,
            "project_root_factory": self._project_root_factory,
        }

        arguments.update(overrides)

        return create_engine_import_stage(**arguments)

    def test_creates_stage_with_default_identifier(self):
        # The default identifier must be deterministic.
        stage = self._create_stage()

        self.assertEqual(stage.stage_id, "UnityImport")

    def test_creates_stage_with_custom_identifier(self):
        # Callers may select a different orchestration stage identifier.
        stage = self._create_stage(stage_id="DeployUnity")

        self.assertEqual(stage.stage_id, "DeployUnity")

    def test_delegates_selected_export_to_registry(self):
        # Execute the stage with the real shared context shape.
        stage = self._create_stage()

        stage.execute(self.context)

        self.assertEqual(len(self.registry.calls), 1)
        self.assertEqual(
            self.registry.calls[0]["engine"],
            "Unity",
        )
        # The manifest manager returns a defensive copy of the export record.
        self.assertEqual(
            self.registry.calls[0]["export_record"],
            self.export_record,
        )
        self.assertEqual(
            self.registry.calls[0]["target_record"],
            self.target_record,
        )
        self.assertEqual(
            self.registry.calls[0]["project_root"],
            "C:/Projects/UnityCharacter",
        )

    def test_returns_engine_adapter_result(self):
        # The stage must preserve the adapter's shared result.
        stage = self._create_stage()

        result = stage.execute(self.context)

        self.assertIs(result, self.result)

    def test_registry_factory_receives_pipeline_context(self):
        # The registry provider must receive the current execution context.
        stage = self._create_stage()

        stage.execute(self.context)

        self.assertEqual(
            self.registry_calls,
            [self.context],
        )

    def test_export_id_factory_receives_pipeline_context(self):
        # Export selection must be based on the current pipeline context.
        stage = self._create_stage()

        stage.execute(self.context)

        self.assertEqual(
            self.export_id_calls,
            [self.context],
        )

    def test_project_root_factory_receives_context_and_target(self):
        # Project resolution must receive the selected target record.
        stage = self._create_stage()

        stage.execute(self.context)

        self.assertEqual(
            self.project_root_calls,
            [(self.context, self.target_record)],
        )

    def test_rejects_non_string_engine(self):
        # Engine names must follow the manifest string convention.
        with self.assertRaises(TypeError):
            self._create_stage(engine=123)

    def test_rejects_empty_engine(self):
        # Empty engine names cannot identify a target.
        with self.assertRaises(ValueError):
            self._create_stage(engine=" ")

    def test_rejects_non_string_stage_identifier(self):
        # Stage identifiers must be strings.
        with self.assertRaises(TypeError):
            self._create_stage(stage_id=123)

    def test_rejects_empty_stage_identifier(self):
        # Stage identifiers must not be blank.
        with self.assertRaises(ValueError):
            self._create_stage(stage_id=" ")

    def test_rejects_non_callable_registry_factory(self):
        # Registry creation must be delegated to a callable provider.
        with self.assertRaises(TypeError):
            self._create_stage(registry_factory=None)

    def test_rejects_non_callable_export_id_factory(self):
        # Export selection must be delegated to a callable provider.
        with self.assertRaises(TypeError):
            self._create_stage(export_id_factory="EXP_UNITY_001")

    def test_rejects_non_callable_project_root_factory(self):
        # Project resolution must be delegated to a callable provider.
        with self.assertRaises(TypeError):
            self._create_stage(project_root_factory=None)

    def test_rejects_non_dictionary_context(self):
        # Stages must receive the shared dictionary context.
        stage = self._create_stage()

        with self.assertRaises(TypeError):
            stage.execute(None)

    def test_rejects_missing_manifest(self):
        # Engine import cannot proceed without the manifest.
        stage = self._create_stage()

        with self.assertRaises(ValueError):
            stage.execute({})

    def test_rejects_missing_engine_target(self):
        # A target must be registered before engine deployment.
        manifest = {
            "targets": {},
            "exports": [self.export_record],
        }

        context = dict(self.context)
        context["manifest"] = manifest

        stage = self._create_stage()

        with self.assertRaises(ValueError):
            stage.execute(context)

        self.assertEqual(self.registry.calls, [])

    def test_rejects_missing_export(self):
        # The explicitly selected export must exist.
        stage = self._create_stage(
            export_id_factory=lambda context: "EXP_MISSING",
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.registry.calls, [])

    def test_rejects_export_for_another_engine(self):
        # A Unity stage must not dispatch an Unreal export.
        unreal_export = dict(self.export_record)
        unreal_export["engine"] = "Unreal"

        manifest = {
            "targets": {
                "Unity": self.target_record,
            },
            "exports": [unreal_export],
        }

        context = dict(self.context)
        context["manifest"] = manifest

        stage = self._create_stage()

        with self.assertRaises(ValueError):
            stage.execute(context)

        self.assertEqual(self.registry.calls, [])

    def test_rejects_empty_export_id(self):
        # The export selector must identify a specific record.
        stage = self._create_stage(
            export_id_factory=lambda context: " ",
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.registry.calls, [])

    def test_rejects_registry_without_import_export(self):
        # The registry provider must return a compatible dispatch object.
        stage = self._create_stage(
            registry_factory=lambda context: object(),
        )

        with self.assertRaises(TypeError):
            stage.execute(self.context)

    def test_rejects_empty_project_root(self):
        # A project root is required before dispatch.
        stage = self._create_stage(
            project_root_factory=lambda context, target: "",
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.registry.calls, [])

    def test_rejects_invalid_project_root(self):
        # A non-path-like project root must not reach the registry.
        stage = self._create_stage(
            project_root_factory=lambda context, target: None,
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.registry.calls, [])

    def test_rejects_invalid_registry_result(self):
        # The registry must return the shared engine result contract.
        registry = FakeEngineRegistry(result={"status": "Completed"})

        stage = self._create_stage(
            registry_factory=lambda context: registry,
        )

        with self.assertRaises(TypeError):
            stage.execute(self.context)

    def test_propagates_registry_exception(self):
        # Engine adapter failures must reach the orchestrator unchanged.
        expected_error = RuntimeError("Engine deployment failed.")

        registry = FakeEngineRegistry(error=expected_error)

        stage = self._create_stage(
            registry_factory=lambda context: registry,
        )

        with self.assertRaises(RuntimeError) as error:
            stage.execute(self.context)

        self.assertIs(error.exception, expected_error)


if __name__ == "__main__":
    unittest.main()
