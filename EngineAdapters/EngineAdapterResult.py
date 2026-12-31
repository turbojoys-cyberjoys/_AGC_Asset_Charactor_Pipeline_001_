
"""Shared result contract for engine asset import operations."""

from dataclasses import dataclass


class EngineAdapterResultError(ValueError):
    """Raised when an engine adapter result is invalid."""


@dataclass(frozen=True)
class EngineAdapterResult:
    """Immutable summary of an engine-side asset import operation."""

    engine: str
    export_id: str
    status: str = "Completed"
    imported_file_paths: tuple = ()
    messages: tuple = ()
    error: str = ""

    def __post_init__(self):
        # Validate the engine and export identities first.
        if not isinstance(self.engine, str) or not self.engine.strip():
            raise EngineAdapterResultError(
                "engine must be a non-empty string."
            )

        if not isinstance(self.export_id, str) or not self.export_id.strip():
            raise EngineAdapterResultError(
                "export_id must be a non-empty string."
            )

        # Restrict result states to the shared pipeline convention.
        if self.status not in ("Completed", "Failed", "Skipped"):
            raise EngineAdapterResultError(
                "status must be Completed, Failed, or Skipped."
            )

        # Keep imported paths immutable and independently verifiable.
        if not isinstance(self.imported_file_paths, tuple):
            raise EngineAdapterResultError(
                "imported_file_paths must be a tuple."
            )

        for path in self.imported_file_paths:
            if not isinstance(path, str) or not path.strip():
                raise EngineAdapterResultError(
                    "Imported file paths must be non-empty strings."
                )

        # Validate messages without allowing mutable collections.
        if not isinstance(self.messages, tuple):
            raise EngineAdapterResultError(
                "messages must be a tuple."
            )

        for message in self.messages:
            if not isinstance(message, str):
                raise EngineAdapterResultError(
                    "Each message must be a string."
                )

        # Preserve the error as a string for consistent reporting.
        if not isinstance(self.error, str):
            raise EngineAdapterResultError(
                "error must be a string."
            )
