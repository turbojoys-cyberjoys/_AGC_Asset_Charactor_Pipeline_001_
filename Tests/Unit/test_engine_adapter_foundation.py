
"""Unit tests for the shared engine adapter foundation."""

import unittest

from EngineAdapters.EngineAdapter import (
    EngineAdapter,
    EngineAdapterError,
)
from EngineAdapters.EngineAdapterRegistry import (
    EngineAdapterRegistry,
    EngineAdapterRegistryError,
)
from EngineAdapters.EngineAdapterResult import (
    EngineAdapterResult,
    EngineAdapterResultError,
)


class DummyUnityAdapter(EngineAdapter):
    """Test implementation that simulates a Unity import."""

    def __init__(self, result_override=None):
        self.result_override = result_override
        self.received_project_root = None

    @property
    def engine_name(self):
        return "Unity"

    def _import_export(
        self,
        export_record,
        target_record,
        project_root,
    ):
        # Capture the normalized root to verify base-class delegation.
        self.received_project_root = project_root

        if self.result_override is not None:
            return self.result_override

        return EngineAdapterResult(
            engine="Unity",
            export_id=export_record["exportId"],
            status="Completed",
            imported_file_paths=(
                "Assets/Characters/CHR_Test/Character.fbx",
            ),
            messages=("Simulated Unity import completed.",),
        )


class TestEngineAdapterFoundation(unittest.TestCase):
    """Verify adapter contracts, results, and registry dispatch."""

    def setUp(self):
        # Prepare one valid completed export record.
        self.export_record = {
            "exportId": "EXP_ENGINE_TEST",
            "engine": "Unity",
            "exportProfile": "Unity_Generic",
            "versionId": "VER_001",
            "status": "Completed",
            "files": [
                {
                    "fileId": "FILE_ENGINE_TEST",
                    "path": "06_Export/Unity/Character.fbx",
                },
            ],
        }

        # Prepare the matching enabled manifest target.
        self.target_record = {
            "enabled": True,
            "exportProfile": "Unity_Generic",
            "exportPath": "07_Engine/Unity",
        }

        self.project_root = "C:/TestProjects/UnityCharacter"

        self.adapter = DummyUnityAdapter()

    def test_adapter_imports_valid_export(self):
        # Confirm the shared contract delegates valid data to the adapter.
        result = self.adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertIsInstance(result, EngineAdapterResult)
        self.assertEqual(result.engine, "Unity")
        self.assertEqual(result.export_id, "EXP_ENGINE_TEST")
        self.assertEqual(result.status, "Completed")
        self.assertEqual(
            self.adapter.received_project_root,
            self.project_root,
        )

    def test_adapter_rejects_disabled_target(self):
        # Disabled targets must never reach engine-specific import code.
        target = dict(self.target_record)
        target["enabled"] = False

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                self.export_record,
                target,
                self.project_root,
            )

        self.assertIsNone(self.adapter.received_project_root)

    def test_adapter_rejects_export_for_another_engine(self):
        # Prevent a Unity adapter from importing an Unreal export.
        export_record = dict(self.export_record)
        export_record["engine"] = "Unreal"

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_adapter_rejects_non_completed_export(self):
        # Only completed exports may enter an engine project.
        export_record = dict(self.export_record)
        export_record["status"] = "Failed"

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_adapter_rejects_mismatched_export_profile(self):
        # The export and enabled target must use the same profile.
        target = dict(self.target_record)
        target["exportProfile"] = "Unity_Custom"

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                self.export_record,
                target,
                self.project_root,
            )

    def test_adapter_rejects_duplicate_output_file_ids(self):
        # Duplicate output references make import results ambiguous.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_DUPLICATE",
                "path": "Character.fbx",
            },
            {
                "fileId": "FILE_DUPLICATE",
                "path": "Character_LOD.fbx",
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_adapter_rejects_invalid_output_file_path(self):
        # Every exported file must have a usable relative path.
        export_record = dict(self.export_record)
        export_record["files"] = [
            {
                "fileId": "FILE_INVALID_PATH",
                "path": " ",
            },
        ]

        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                export_record,
                self.target_record,
                self.project_root,
            )

    def test_adapter_rejects_empty_project_root(self):
        # An engine adapter must receive a non-empty project location.
        with self.assertRaises(EngineAdapterError):
            self.adapter.import_export(
                self.export_record,
                self.target_record,
                "",
            )

    def test_adapter_rejects_invalid_result_type(self):
        # Engine implementations must return the shared result object.
        adapter = DummyUnityAdapter(result_override={"status": "Completed"})

        with self.assertRaises(EngineAdapterError):
            adapter.import_export(
                self.export_record,
                self.target_record,
                self.project_root,
            )

    def test_adapter_rejects_result_for_another_engine(self):
        # Prevent a Unity adapter from reporting another engine's result.
        result = EngineAdapterResult(
            engine="Unreal",
            export_id="EXP_ENGINE_TEST",
        )
        adapter = DummyUnityAdapter(result_override=result)

        with self.assertRaises(EngineAdapterError):
            adapter.import_export(
                self.export_record,
                self.target_record,
                self.project_root,
            )

    def test_adapter_rejects_result_for_another_export(self):
        # Ensure the returned result refers to the requested export.
        result = EngineAdapterResult(
            engine="Unity",
            export_id="EXP_DIFFERENT",
        )
        adapter = DummyUnityAdapter(result_override=result)

        with self.assertRaises(EngineAdapterError):
            adapter.import_export(
                self.export_record,
                self.target_record,
                self.project_root,
            )

    def test_result_rejects_unsupported_status(self):
        # Keep status values aligned with the pipeline convention.
        with self.assertRaises(EngineAdapterResultError):
            EngineAdapterResult(
                engine="Unity",
                export_id="EXP_ENGINE_TEST",
                status="Imported",
            )

    def test_result_rejects_empty_engine(self):
        # Every result must identify its destination engine.
        with self.assertRaises(EngineAdapterResultError):
            EngineAdapterResult(
                engine=" ",
                export_id="EXP_ENGINE_TEST",
            )

    def test_result_rejects_mutable_imported_paths(self):
        # Require tuples so result collections cannot be changed later.
        with self.assertRaises(EngineAdapterResultError):
            EngineAdapterResult(
                engine="Unity",
                export_id="EXP_ENGINE_TEST",
                imported_file_paths=["Assets/Character.fbx"],
            )

    def test_registry_rejects_non_adapter(self):
        # Registry entries must implement the shared adapter contract.
        registry = EngineAdapterRegistry()

        with self.assertRaises(EngineAdapterRegistryError):
            registry.register(object())

    def test_registry_rejects_duplicate_engine_registration(self):
        # A second registration must not silently replace the first.
        registry = EngineAdapterRegistry()
        registry.register(self.adapter)

        with self.assertRaises(EngineAdapterRegistryError):
            registry.register(DummyUnityAdapter())

    def test_registry_returns_registered_adapter(self):
        # Lookups should return the exact registered implementation.
        registry = EngineAdapterRegistry()
        registry.register(self.adapter)

        self.assertIs(
            registry.get_adapter("Unity"),
            self.adapter,
        )

    def test_registry_returns_none_for_unregistered_engine(self):
        # A lookup may check availability without triggering an import.
        registry = EngineAdapterRegistry()

        self.assertIsNone(registry.get_adapter("Unreal"))

    def test_registry_lists_engine_names_in_sorted_order(self):
        # Engine listings must be deterministic regardless of registration.
        class DummyUnrealAdapter(DummyUnityAdapter):
            @property
            def engine_name(self):
                return "Unreal"

        registry = EngineAdapterRegistry()
        registry.register(DummyUnrealAdapter())
        registry.register(self.adapter)

        self.assertEqual(
            registry.list_engines(),
            ("Unity", "Unreal"),
        )

    def test_registry_dispatches_to_matching_adapter(self):
        # Dispatch must reach the adapter selected by the engine key.
        registry = EngineAdapterRegistry()
        registry.register(self.adapter)

        result = registry.import_export(
            "Unity",
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertIsInstance(result, EngineAdapterResult)
        self.assertEqual(result.engine, "Unity")
        self.assertEqual(result.export_id, "EXP_ENGINE_TEST")

    def test_registry_rejects_unknown_engine_dispatch(self):
        # Never silently fall back to a different engine implementation.
        registry = EngineAdapterRegistry()

        with self.assertRaises(EngineAdapterRegistryError):
            registry.import_export(
                "Unreal",
                self.export_record,
                self.target_record,
                self.project_root,
            )

    def test_registry_rejects_empty_engine_lookup(self):
        # Reject invalid lookup keys rather than returning misleading results.
        registry = EngineAdapterRegistry()

        with self.assertRaises(EngineAdapterRegistryError):
            registry.get_adapter(" ")


if __name__ == "__main__":
    unittest.main()
