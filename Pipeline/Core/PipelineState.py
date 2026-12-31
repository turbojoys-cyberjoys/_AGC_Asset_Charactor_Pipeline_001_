
"""
PipelineState.py

Defines the runtime execution states and permitted transitions for an
individual asset-production job.

These states describe an in-memory job attempt. They do not replace or
modify the persistent production history stored in an asset manifest.
"""

from enum import Enum


# Keep the transition table outside the Enum so it is not treated as a state.
_ALLOWED_TRANSITIONS = {
    "Pending": ("Queued", "Cancelled"),
    "Queued": ("Running", "Cancelled"),
    "Running": ("Succeeded", "Failed", "Cancelled"),
    "Succeeded": (),
    "Failed": (),
    "Cancelled": (),
}


class PipelineState(Enum):
    """Runtime states supported by an asset-production job."""

    PENDING = "Pending"
    QUEUED = "Queued"
    RUNNING = "Running"
    SUCCEEDED = "Succeeded"
    FAILED = "Failed"
    CANCELLED = "Cancelled"

    @property
    def is_terminal(self):
        """Return whether this state represents a completed job attempt."""
        return self in (
            PipelineState.SUCCEEDED,
            PipelineState.FAILED,
            PipelineState.CANCELLED,
        )

    def can_transition_to(self, next_state):
        """Return whether the requested state transition is permitted."""

        # Reject unsupported state values rather than silently accepting them.
        if not isinstance(next_state, PipelineState):
            return False

        # Read the transition contract using the stable serialized values.
        allowed_values = _ALLOWED_TRANSITIONS[self.value]
        return next_state.value in allowed_values

    def validate_transition_to(self, next_state):
        """Raise an error when the requested transition is not permitted."""

        # Validate the target type before checking the transition contract.
        if not isinstance(next_state, PipelineState):
            raise TypeError("next_state must be a PipelineState value.")

        # Prevent terminal states from being reopened or reused for retries.
        if not self.can_transition_to(next_state):
            raise ValueError(
                "Pipeline state cannot transition from {} to {}.".format(
                    self.value,
                    next_state.value,
                )
            )
