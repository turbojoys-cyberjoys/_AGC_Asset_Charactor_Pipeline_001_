
"""Coordinate initialization and ordered execution of asset pipeline stages."""

from pathlib import Path

from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.PipelineState import PipelineState
from Pipeline.Core.CharacterAssetInitializer import initialize_character_asset
from Pipeline.Core.CharacterAssetLoader import open_character_asset
from Pipeline.Core.ManifestIO import save_manifest
from Pipeline.Orchestration.PipelineStage import PipelineStage


class PipelineOrchestrationError(Exception):
    """Raised when an asset pipeline job cannot complete orchestration."""


class PipelineOrchestrator:
    """Initialize an asset and execute its configured stages in order."""

    _RESERVED_CONTEXT_KEYS = {
        "job",
        "asset_root",
        "manifest",
        "stage_results",
    }

    def __init__(
        self,
        stages,
        asset_initializer=None,
        asset_loader=None,
        manifest_saver=None,
    ):
        """Create an orchestrator with replaceable lifecycle dependencies."""

        # Validate the ordered stage collection before accepting dependencies.
        if not isinstance(stages, (list, tuple)):
            raise TypeError("stages must be a list or tuple.")

        stage_ids = set()
        normalized_stages = []

        for index, stage in enumerate(stages):
            if not isinstance(stage, PipelineStage):
                raise TypeError(
                    "stages[{}] must be a PipelineStage.".format(index)
                )
            if stage.stage_id in stage_ids:
                raise ValueError(
                    "Duplicate pipeline stage ID: {}".format(stage.stage_id)
                )
            stage_ids.add(stage.stage_id)
            normalized_stages.append(stage)

        # Default to the existing Core initialization and loading services.
        if asset_initializer is None:
            asset_initializer = initialize_character_asset
        if not callable(asset_initializer):
            raise TypeError("asset_initializer must be callable.")

        if asset_loader is None:
            asset_loader = open_character_asset
        if not callable(asset_loader):
            raise TypeError("asset_loader must be callable.")

        # Use the existing atomic manifest writer unless a test adapter is given.
        if manifest_saver is None:
            manifest_saver = save_manifest
        if not callable(manifest_saver):
            raise TypeError("manifest_saver must be callable.")

        self._stages = tuple(normalized_stages)
        self._asset_initializer = asset_initializer
        self._asset_loader = asset_loader
        self._manifest_saver = manifest_saver

    @property
    def stages(self):
        """Return the configured stages in execution order."""
        return self._stages

    def run(self, job, context=None):
        """Initialize an asset, execute stages, and return the completed job.

        Stage handlers receive a shared dictionary containing ``job``,
        ``asset_root``, ``manifest``, ``stage_results``, and caller context.
        A stage may cooperatively cancel the job; cancellation is observed
        between stages and cannot interrupt a handler already executing.
        """

        # Require a fresh job so each orchestration run represents one attempt.
        if not isinstance(job, AssetJob):
            raise TypeError("job must be an AssetJob instance.")
        if job.state is not PipelineState.PENDING:
            raise ValueError("Pipeline orchestration requires a pending job.")

        # Validate caller context and protect the orchestrator-owned entries.
        if context is None:
            context = {}
        elif not isinstance(context, dict):
            raise TypeError("context must be a dictionary when supplied.")
        else:
            context = dict(context)

        conflicting_keys = self._RESERVED_CONTEXT_KEYS.intersection(context)
        if conflicting_keys:
            raise ValueError(
                "Caller context contains reserved keys: {}".format(
                    ", ".join(sorted(conflicting_keys))
                )
            )

        # Transition the job before performing initialization or stage work.
        job.queue()
        job.start()

        try:
            # Initialize the asset through the existing Core initializer.
            self._asset_initializer(
                job.asset_root,
                asset_definition=job.asset_definition,
            )

            # Load and validate the persisted manifest before running stages.
            manifest = self._asset_loader(job.asset_root)
            if not isinstance(manifest, dict):
                raise PipelineOrchestrationError(
                    "Asset loader must return a manifest dictionary."
                )

            # Build one shared context for all configured stage handlers.
            pipeline_context = dict(context)
            pipeline_context.update({
                "job": job,
                "asset_root": job.asset_root,
                "manifest": manifest,
                "stage_results": {},
            })
            manifest_path = job.asset_root / "CharacterManifest.json"

            # Execute each stage in its declared order and persist its changes.
            for stage in self._stages:
                if job.state is PipelineState.CANCELLED:
                    break

                stage_error = None
                stage_result = None

                try:
                    stage_result = stage.execute(pipeline_context)
                except Exception as exc:
                    stage_error = exc

                # Persist manifest history even when a stage reports failure.
                try:
                    self._manifest_saver(manifest_path, manifest)
                except Exception as save_error:
                    if stage_error is not None:
                        raise PipelineOrchestrationError(
                            "Stage '{}' failed and its manifest changes "
                            "could not be saved: {}".format(
                                stage.stage_id, save_error
                            )
                        ) from stage_error
                    raise PipelineOrchestrationError(
                        "Stage '{}' completed but its manifest could not "
                        "be saved: {}".format(stage.stage_id, save_error)
                    ) from save_error

                if stage_error is not None:
                    raise stage_error

                # Prevent stage handlers from completing the job themselves.
                if job.state not in (
                    PipelineState.RUNNING,
                    PipelineState.CANCELLED,
                ):
                    raise PipelineOrchestrationError(
                        "Stage '{}' changed the orchestrator-owned job state.".format(
                            stage.stage_id
                        )
                    )

                # Store each stage result under its stable stage identifier.
                pipeline_context["stage_results"][stage.stage_id] = stage_result

                if job.state is PipelineState.CANCELLED:
                    break

            # Preserve cancellation as a terminal outcome without succeeding.
            if job.state is PipelineState.CANCELLED:
                return job

            # Complete the job with the collected runtime stage results.
            job.succeed(dict(pipeline_context["stage_results"]))
            return job

        except Exception as exc:
            # Record the orchestration failure without reopening terminal jobs.
            if job.state is PipelineState.RUNNING:
                message = str(exc).strip() or exc.__class__.__name__
                job.fail(message)

            raise PipelineOrchestrationError(
                "Asset pipeline job '{}' failed: {}".format(
                    job.job_id,
                    str(exc) or exc.__class__.__name__,
                )
            ) from exc
