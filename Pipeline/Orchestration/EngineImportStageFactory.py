
"""Factories for connecting engine adapters to pipeline orchestration."""

import os

from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from Pipeline.Core.ManifestExportManager import get_manifest_export
from Pipeline.Core.ManifestTargetManager import get_manifest_target
from Pipeline.Orchestration.PipelineStage import PipelineStage


def create_engine_import_stage(
    engine,
    registry_factory,
    export_id_factory,
    project_root_factory,
    stage_id=None,
):
    """Create a stage that dispatches an export through an engine registry.

    Args:
        engine: Exact engine name stored in the manifest target registry.
        registry_factory: Callable receiving pipeline context and returning
            a configured engine adapter registry.
        export_id_factory: Callable receiving pipeline context and returning
            the export ID to import.
        project_root_factory: Callable receiving pipeline context and the
            selected target record, returning the engine project root.
        stage_id: Optional stable orchestration stage identifier.

    The factory does not construct engine adapters or manage export creation.
    Those responsibilities remain with their existing subsystems and callers.
    """

    # Validate the engine identity before constructing the stage.
    if not isinstance(engine, str):
        raise TypeError("engine must be a string.")

    if not engine.strip():
        raise ValueError("engine must not be empty.")

    # Generate a predictable stage identifier when one is not supplied.
    if stage_id is None:
        stage_id = "{}Import".format(engine)

    if not isinstance(stage_id, str):
        raise TypeError("stage_id must be a string.")

    if not stage_id.strip():
        raise ValueError("stage_id must not be empty.")

    # Require a registry provider for the current pipeline execution.
    if not callable(registry_factory):
        raise TypeError("registry_factory must be callable.")

    # Require an explicit export selector to avoid guessing between exports.
    if not callable(export_id_factory):
        raise TypeError("export_id_factory must be callable.")

    # Require a project resolver so each execution can select its own project.
    if not callable(project_root_factory):
        raise TypeError("project_root_factory must be callable.")

    def handle_engine_import(context):
        # Require the shared context supplied by PipelineOrchestrator.
        if not isinstance(context, dict):
            raise TypeError("Pipeline context must be a dictionary.")

        # Resolve the manifest before accessing its engine target.
        manifest = context.get("manifest")

        if not isinstance(manifest, dict):
            raise ValueError(
                "Pipeline context must contain a manifest dictionary."
            )

        # Retrieve the registered target through the Core manager.
        target_record = get_manifest_target(
            manifest,
            engine,
        )

        if target_record is None:
            raise ValueError(
                "No engine target is registered for '{}'.".format(engine)
            )

        # Resolve the export ID explicitly for this pipeline execution.
        export_id = export_id_factory(context)

        if not isinstance(export_id, str) or not export_id.strip():
            raise ValueError(
                "export_id_factory must return a non-empty string."
            )

        # Retrieve the historical export through the Core manager.
        export_record = get_manifest_export(
            manifest,
            export_id,
        )

        if export_record is None:
            raise ValueError(
                "Export '{}' was not found.".format(export_id)
            )

        # Prevent an export for another engine from reaching the registry.
        if export_record.get("engine") != engine:
            raise ValueError(
                "Export engine does not match the selected stage engine."
            )

        # Build or retrieve the registry for this pipeline execution.
        registry = registry_factory(context)

        if not callable(getattr(registry, "import_export", None)):
            raise TypeError(
                "registry_factory must return an object with import_export()."
            )

        # Resolve the destination project using the selected target.
        project_root = project_root_factory(
            context,
            target_record,
        )

        # Validate the project root before dispatching to the engine adapter.
        try:
            normalized_project_root = os.fspath(project_root)
        except TypeError:
            raise ValueError(
                "project_root_factory must return a valid path."
            )

        if (
            not isinstance(normalized_project_root, str)
            or not normalized_project_root.strip()
        ):
            raise ValueError(
                "project_root_factory must return a non-empty path."
            )

        # Delegate the actual engine import to the existing registry.
        result = registry.import_export(
            engine,
            export_record,
            target_record,
            normalized_project_root,
        )

        # Preserve the shared result contract for orchestration consumers.
        if not isinstance(result, EngineAdapterResult):
            raise TypeError(
                "Engine registry must return EngineAdapterResult."
            )

        return result

    return PipelineStage(
        stage_id,
        handle_engine_import,
    )
