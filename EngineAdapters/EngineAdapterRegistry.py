
"""Registry for selecting engine adapters by manifest engine name."""

from EngineAdapters.EngineAdapter import (
    EngineAdapter,
    EngineAdapterError,
)


class EngineAdapterRegistryError(Exception):
    """Raised when engine adapter registration or lookup fails."""


class EngineAdapterRegistry:
    """Stores and dispatches registered engine adapter implementations."""

    def __init__(self):
        # Keep adapter instances indexed by their exact engine name.
        self._adapters = {}

    def register(self, adapter):
        """Register one engine adapter implementation."""

        # Require implementations to follow the shared adapter contract.
        if not isinstance(adapter, EngineAdapter):
            raise EngineAdapterRegistryError(
                "Adapter must inherit from EngineAdapter."
            )

        # Validate the engine key before modifying the registry.
        engine = adapter.engine_name

        if not isinstance(engine, str) or not engine.strip():
            raise EngineAdapterRegistryError(
                "Adapter engine_name must be a non-empty string."
            )

        # Prevent accidental replacement of an existing engine adapter.
        if engine in self._adapters:
            raise EngineAdapterRegistryError(
                "An adapter is already registered for '{}'.".format(engine)
            )

        self._adapters[engine] = adapter

        return adapter

    def get_adapter(self, engine):
        """Return the adapter for an engine, or None when not registered."""

        # Validate the requested engine key.
        if not isinstance(engine, str) or not engine.strip():
            raise EngineAdapterRegistryError(
                "engine must be a non-empty string."
            )

        return self._adapters.get(engine)

    def list_engines(self):
        """Return registered engine names in deterministic order."""

        return tuple(sorted(self._adapters.keys()))

    def import_export(
        self,
        engine,
        export_record,
        target_record,
        project_root,
    ):
        """Dispatch an export import to the registered engine adapter."""

        # Resolve the requested engine without silently selecting a fallback.
        adapter = self.get_adapter(engine)

        if adapter is None:
            raise EngineAdapterRegistryError(
                "No engine adapter is registered for '{}'.".format(engine)
            )

        # Let the selected adapter validate and execute the import.
        try:
            return adapter.import_export(
                export_record,
                target_record,
                project_root,
            )
        except EngineAdapterError:
            raise
