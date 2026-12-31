
"""Common callable stage contract for asset-production orchestration."""


class PipelineStage:
    """Represent one named, replaceable step in an asset pipeline."""

    def __init__(self, stage_id, handler):
        # Require a stable identifier so results can be retrieved by stage.
        if not isinstance(stage_id, str):
            raise TypeError("stage_id must be a string.")
        if not stage_id.strip():
            raise ValueError("stage_id must not be empty.")

        # Keep stage execution independent of specific processing services.
        if not callable(handler):
            raise TypeError("handler must be callable.")

        self._stage_id = stage_id
        self._handler = handler

    @property
    def stage_id(self):
        """Return this stage's stable identifier."""
        return self._stage_id

    def execute(self, context):
        """Execute the stage handler with the shared pipeline context."""

        # Require a shared dictionary so stages use one consistent interface.
        if not isinstance(context, dict):
            raise TypeError("context must be a dictionary.")

        return self._handler(context)
