
"""
AssetJob.py

Defines one runtime attempt to produce an asset.

An AssetJob owns its execution state and runtime outcome only. Asset
initialization, manifest persistence, and production-history recording
remain responsibilities of their existing pipeline services.
"""

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.PipelineState import PipelineState


class AssetJob:
    """Represent one independently tracked asset-production attempt."""

    def __init__(self, asset_definition, asset_root, job_id=None):
        """Create a pending job for a validated asset definition."""

        # Require the immutable asset specification used by initialization.
        if not isinstance(asset_definition, AssetDefinition):
            raise TypeError(
                "asset_definition must be an AssetDefinition instance."
            )

        # Validate and normalize the asset root without creating directories.
        if isinstance(asset_root, str):
            if not asset_root.strip():
                raise ValueError("asset_root must not be empty.")
        elif not isinstance(asset_root, Path):
            raise TypeError("asset_root must be a string or Path.")

        normalized_asset_root = Path(asset_root)
        if not str(normalized_asset_root).strip():
            raise ValueError("asset_root must not be empty.")

        # Generate a unique identifier unless the caller supplies one.
        if job_id is None:
            job_id = str(uuid4())
        elif not isinstance(job_id, str):
            raise TypeError("job_id must be a string when supplied.")
        elif not job_id.strip():
            raise ValueError("job_id must not be empty.")

        # Store the job inputs and initialize its independent runtime state.
        self._job_id = job_id
        self._asset_definition = asset_definition
        self._asset_root = normalized_asset_root
        self._state = PipelineState.PENDING
        self._created_at = datetime.now(timezone.utc)
        self._started_at = None
        self._completed_at = None
        self._result = None
        self._error = None
        self._cancellation_reason = None

    @property
    def job_id(self):
        """Return this job attempt's unique identifier."""
        return self._job_id

    @property
    def asset_definition(self):
        """Return the immutable asset specification for this job."""
        return self._asset_definition

    @property
    def asset_root(self):
        """Return the normalized asset-root path."""
        return self._asset_root

    @property
    def state(self):
        """Return the current runtime execution state."""
        return self._state

    @property
    def created_at(self):
        """Return the UTC time at which this job was created."""
        return self._created_at

    @property
    def started_at(self):
        """Return the UTC time at which execution started, if started."""
        return self._started_at

    @property
    def completed_at(self):
        """Return the UTC completion time for a terminal job, if completed."""
        return self._completed_at

    @property
    def result(self):
        """Return the successful runtime result, if one was recorded."""
        return self._result

    @property
    def error(self):
        """Return the failure description, if the job failed."""
        return self._error

    @property
    def cancellation_reason(self):
        """Return the cancellation reason, if one was supplied."""
        return self._cancellation_reason

    @property
    def is_terminal(self):
        """Return whether this job attempt has reached a terminal state."""
        return self._state.is_terminal

    def queue(self):
        """Move a pending job into the queue."""

        # Apply the state contract before changing the job state.
        self._transition_to(PipelineState.QUEUED)
        return self

    def start(self):
        """Mark a queued job as running and record its start time."""

        # Validate the transition before recording execution metadata.
        self._validate_transition(PipelineState.RUNNING)
        self._started_at = datetime.now(timezone.utc)
        self._state = PipelineState.RUNNING
        return self

    def succeed(self, result=None):
        """Complete a running job successfully with an optional result."""

        # Only a running job can produce a successful runtime outcome.
        self._validate_transition(PipelineState.SUCCEEDED)
        self._result = result
        self._completed_at = datetime.now(timezone.utc)
        self._state = PipelineState.SUCCEEDED
        return self

    def fail(self, error):
        """Complete a running job as failed with a non-empty description."""

        # Validate the failure description before changing the job state.
        if not isinstance(error, str):
            raise TypeError("error must be a string.")
        if not error.strip():
            raise ValueError("error must not be empty.")

        # Only a running job can be marked as failed.
        self._validate_transition(PipelineState.FAILED)
        self._error = error
        self._completed_at = datetime.now(timezone.utc)
        self._state = PipelineState.FAILED
        return self

    def cancel(self, reason=None):
        """Cancel a pending, queued, or running job."""

        # Validate an optional cancellation description before state changes.
        if reason is not None:
            if not isinstance(reason, str):
                raise TypeError("reason must be a string when supplied.")
            if not reason.strip():
                raise ValueError("reason must not be empty when supplied.")

        # Cancellation is allowed before or during execution, but not after it.
        self._validate_transition(PipelineState.CANCELLED)
        self._cancellation_reason = reason
        self._completed_at = datetime.now(timezone.utc)
        self._state = PipelineState.CANCELLED
        return self

    def _validate_transition(self, next_state):
        """Validate a requested transition without changing job data."""

        # Delegate all state-transition rules to the shared state model.
        self._state.validate_transition_to(next_state)

    def _transition_to(self, next_state):
        """Apply a validated state transition without outcome metadata."""

        # Keep the state update centralized for simple transitions such as queue.
        self._validate_transition(next_state)
        self._state = next_state
