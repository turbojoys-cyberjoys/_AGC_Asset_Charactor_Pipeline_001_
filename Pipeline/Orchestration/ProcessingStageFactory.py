
"""Factories for connecting processing executors to pipeline orchestration."""

from Pipeline.Orchestration.PipelineStage import PipelineStage


def create_processing_stage(
    stage_id,
    executor,
    request_factory,
    executor_kwargs_factory=None,
):
    """Create a pipeline stage backed by an existing processing executor.

    Args:
        stage_id: Stable identifier for the orchestration stage.
        executor: Existing processing executor exposing process().
        request_factory: Callable receiving pipeline context and returning
            the processing request for this execution.
        executor_kwargs_factory: Optional callable receiving pipeline context
            and the request, returning keyword arguments for executor.process().

    The adapter does not construct processors or executors. Those remain
    responsibilities of the existing processing subsystem and its caller.
    """

    # Validate the stage identifier before constructing the stage.
    if not isinstance(stage_id, str):
        raise TypeError("stage_id must be a string.")
    if not stage_id.strip():
        raise ValueError("stage_id must not be empty.")

    # Require an existing executor with the common processing entry point.
    if not callable(getattr(executor, "process", None)):
        raise TypeError(
            "executor must provide a callable process method."
        )

    # Require a request provider so each run can use its own runtime inputs.
    if not callable(request_factory):
        raise TypeError("request_factory must be callable.")

    # Validate the optional adapter for executor-specific arguments.
    if (
        executor_kwargs_factory is not None
        and not callable(executor_kwargs_factory)
    ):
        raise TypeError(
            "executor_kwargs_factory must be callable when supplied."
        )

    def handle_processing(context):
        # Require the shared context supplied by PipelineOrchestrator.
        if not isinstance(context, dict):
            raise TypeError("Pipeline context must be a dictionary.")

        # Resolve the manifest without taking ownership of persistence.
        manifest = context.get("manifest")
        if not isinstance(manifest, dict):
            raise ValueError(
                "Pipeline context must contain a manifest dictionary."
            )

        # Build the request from the current runtime context.
        request = request_factory(context)
        if request is None:
            raise ValueError(
                "request_factory must return a processing request."
            )

        # Allow each processing subsystem to supply its own optional inputs.
        executor_kwargs = {}
        if executor_kwargs_factory is not None:
            executor_kwargs = executor_kwargs_factory(
                context,
                request,
            )

        if not isinstance(executor_kwargs, dict):
            raise TypeError(
                "executor_kwargs_factory must return a dictionary."
            )

        # Copy caller arguments and protect the executor's required inputs.
        executor_kwargs = dict(executor_kwargs)

        reserved_keys = {"manifest", "request"}
        conflicting_keys = reserved_keys.intersection(executor_kwargs)

        if conflicting_keys:
            raise ValueError(
                "Executor keyword arguments cannot override: {}".format(
                    ", ".join(sorted(conflicting_keys))
                )
            )

        # Ensure keyword argument names are valid strings.
        for key in executor_kwargs:
            if not isinstance(key, str):
                raise TypeError(
                    "Executor keyword argument names must be strings."
                )

        # Delegate processing, output registration, and history to the
        # existing executor without duplicating its integration logic.
        return executor.process(
            manifest,
            request,
            **executor_kwargs
        )

    return PipelineStage(stage_id, handle_processing)
