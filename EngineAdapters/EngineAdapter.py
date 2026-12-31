
"""Engine-independent contract for importing completed asset exports."""

import os
from abc import ABC, abstractmethod

from EngineAdapters.EngineAdapterResult import EngineAdapterResult


class EngineAdapterError(Exception):
    """Raised when an engine adapter cannot complete an import operation."""


class EngineAdapter(ABC):
    """Base contract implemented by each supported engine adapter."""

    @property
    @abstractmethod
    def engine_name(self):
        """Return the exact engine key used by manifest targets."""
        raise NotImplementedError

    @abstractmethod
    def _import_export(
        self,
        export_record,
        target_record,
        project_root,
    ):
        """Perform the engine-specific import operation."""
        raise NotImplementedError

    def import_export(
        self,
        export_record,
        target_record,
        project_root,
    ):
        """Validate shared inputs, then delegate to the engine adapter."""

        # Validate the adapter identity before using it for dispatch.
        engine = self.engine_name

        if not isinstance(engine, str) or not engine.strip():
            raise EngineAdapterError(
                "Engine adapter must provide a non-empty engine_name."
            )

        # Validate the selected target configuration.
        self._validate_target_record(target_record)

        # Ensure the target belongs to this adapter's engine.
        if target_record["enabled"] is not True:
            raise EngineAdapterError(
                "The engine target is disabled."
            )

        # Validate the completed export and its output references.
        self._validate_export_record(export_record)

        if export_record["engine"] != engine:
            raise EngineAdapterError(
                "Export engine '{}' does not match adapter '{}'.".format(
                    export_record["engine"],
                    engine,
                )
            )

        # Require the export profile to agree with the configured target.
        if export_record["exportProfile"] != target_record["exportProfile"]:
            raise EngineAdapterError(
                "Export profile does not match the engine target."
            )

        # Accept path-like objects without imposing a project layout.
        try:
            normalized_project_root = os.fspath(project_root)
        except TypeError:
            raise EngineAdapterError(
                "project_root must be a valid path."
            )

        if (
            not isinstance(normalized_project_root, str)
            or not normalized_project_root.strip()
        ):
            raise EngineAdapterError(
                "project_root must be a non-empty path."
            )

        # Delegate actual import behavior to the engine-specific adapter.
        result = self._import_export(
            export_record,
            target_record,
            normalized_project_root,
        )

        # Require the common result type from every engine implementation.
        if not isinstance(result, EngineAdapterResult):
            raise EngineAdapterError(
                "Engine adapter must return EngineAdapterResult."
            )

        # Prevent an adapter from reporting another engine's import result.
        if result.engine != engine:
            raise EngineAdapterError(
                "Adapter result engine does not match the adapter."
            )

        if result.export_id != export_record["exportId"]:
            raise EngineAdapterError(
                "Adapter result export_id does not match the export."
            )

        return result

    @staticmethod
    def _validate_target_record(target_record):
        """Validate the shared manifest target fields."""

        # Require a complete target object before engine-specific handling.
        if not isinstance(target_record, dict):
            raise EngineAdapterError(
                "Target record must be a dictionary."
            )

        if not isinstance(target_record.get("enabled"), bool):
            raise EngineAdapterError(
                "Target record requires a boolean enabled field."
            )

        for field in ("exportProfile", "exportPath"):
            value = target_record.get(field)

            if not isinstance(value, str) or not value.strip():
                raise EngineAdapterError(
                    "Target record requires a non-empty '{}'.".format(field)
                )

    @staticmethod
    def _validate_export_record(export_record):
        """Validate the shared manifest export fields."""

        # Require a completed export registered by the common pipeline.
        if not isinstance(export_record, dict):
            raise EngineAdapterError(
                "Export record must be a dictionary."
            )

        required_fields = (
            "exportId",
            "engine",
            "exportProfile",
            "versionId",
            "status",
        )

        for field in required_fields:
            value = export_record.get(field)

            if not isinstance(value, str) or not value.strip():
                raise EngineAdapterError(
                    "Export record requires a non-empty '{}'.".format(field)
                )

        if export_record["status"] != "Completed":
            raise EngineAdapterError(
                "Only completed exports can be imported into an engine."
            )

        # Validate output references before handing them to an adapter.
        files = export_record.get("files")

        if not isinstance(files, list):
            raise EngineAdapterError(
                "Export record files must be a list."
            )

        seen_file_ids = set()

        for index, file_record in enumerate(files):
            if not isinstance(file_record, dict):
                raise EngineAdapterError(
                    "Export file at index {} must be a dictionary.".format(
                        index
                    )
                )

            file_id = file_record.get("fileId")
            path = file_record.get("path")

            if not isinstance(file_id, str) or not file_id.strip():
                raise EngineAdapterError(
                    "Export file at index {} requires a valid fileId.".format(
                        index
                    )
                )

            if not isinstance(path, str) or not path.strip():
                raise EngineAdapterError(
                    "Export file at index {} requires a valid path.".format(
                        index
                    )
                )

            if file_id in seen_file_ids:
                raise EngineAdapterError(
                    "Duplicate export file ID: {}".format(file_id)
                )

            seen_file_ids.add(file_id)
