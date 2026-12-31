
"""Unity engine adapter for installing and importing character exports."""

import os
import shutil

from pathlib import Path, PurePosixPath, PureWindowsPath

from EngineAdapters.EngineAdapter import (
    EngineAdapter,
    EngineAdapterError,
)
from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from EngineAdapters.Unity.UnityEditorImportRunner import (
    UnityEditorImportError,
    UnityEditorImportRunner,
)


class UnityAdapter(EngineAdapter):
    """Install completed Unity exports and optionally run Unity Editor imports."""

    def __init__(
        self,
        source_root,
        destination_path="Assets/Characters",
        editor_executable=None,
        animation_type="Generic",
        unity_version="Auto",
        import_timeout_seconds=600,
    ):
        # Normalize the character asset root and reject empty input.
        try:
            raw_source_root = os.fspath(source_root)
        except TypeError:
            raise ValueError("source_root must be a valid path.")

        if not isinstance(raw_source_root, str) or not raw_source_root.strip():
            raise ValueError("source_root must be a non-empty path.")

        self._source_root = Path(raw_source_root)

        # Validate the configured destination as a project-relative Assets path.
        self._destination_path = self._validate_destination_path(
            destination_path
        )

        # Preserve the original staging-only behavior when no Editor is configured.
        self._editor_import_runner = None

        if editor_executable is not None:
            # Reject empty or invalid executable configuration before creating a runner.
            try:
                raw_editor_executable = os.fspath(editor_executable)
            except TypeError:
                raise ValueError(
                    "editor_executable must be a valid path."
                )

            if (
                not isinstance(raw_editor_executable, str)
                or not raw_editor_executable.strip()
            ):
                raise ValueError(
                    "editor_executable must be a non-empty path."
                )

            # Configure the existing runner using the adapter's public settings.
            self._editor_import_runner = UnityEditorImportRunner(
                editor_executable=raw_editor_executable,
                animation_type=animation_type,
                expected_unity_version=unity_version,
                timeout_seconds=import_timeout_seconds,
            )

    @property
    def engine_name(self):
        """Return the manifest engine identifier."""
        return "Unity"

    @staticmethod
    def _validate_destination_path(destination_path):
        # Accept path-like values while keeping the destination project-relative.
        try:
            raw_path = os.fspath(destination_path)
        except TypeError:
            raise ValueError("destination_path must be a valid path.")

        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ValueError(
                "destination_path must be a non-empty path."
            )

        # Normalize separators so Windows-style traversal is also rejected.
        normalized = raw_path.replace("\\", "/")
        posix_path = PurePosixPath(normalized)
        windows_path = PureWindowsPath(raw_path)

        if (
            posix_path.is_absolute()
            or windows_path.is_absolute()
            or windows_path.drive
            or ".." in posix_path.parts
        ):
            raise ValueError(
                "destination_path must be a safe project-relative path."
            )

        # Unity automatically imports assets only from its Assets directory.
        if (
            not posix_path.parts
            or posix_path.parts[0].lower() != "assets"
        ):
            raise ValueError(
                "destination_path must be inside the Unity Assets directory."
            )

        return Path(*posix_path.parts)

    @staticmethod
    def _validate_export_file_path(file_path):
        # Require every export reference to be a safe relative file path.
        if not isinstance(file_path, str) or not file_path.strip():
            raise EngineAdapterError(
                "Export file path must be a non-empty string."
            )

        normalized = file_path.replace("\\", "/")
        posix_path = PurePosixPath(normalized)
        windows_path = PureWindowsPath(file_path)

        if (
            posix_path.is_absolute()
            or windows_path.is_absolute()
            or windows_path.drive
            or ".." in posix_path.parts
        ):
            raise EngineAdapterError(
                "Export file path must not escape the character asset root."
            )

        if not posix_path.parts:
            raise EngineAdapterError(
                "Export file path must identify a file."
            )

        return Path(*posix_path.parts)

    @staticmethod
    def _resolve_inside_root(root, relative_path):
        # Resolve symlinks before checking containment to prevent path escape.
        resolved_root = root.resolve()
        resolved_path = (resolved_root / relative_path).resolve()

        try:
            resolved_path.relative_to(resolved_root)
        except ValueError:
            raise EngineAdapterError(
                "Resolved export file is outside the source root."
            )

        return resolved_path

    def _import_export(
        self,
        export_record,
        target_record,
        project_root,
    ):
        """Stage export files and optionally import FBX files through Unity."""

        # Resolve the character asset root and require an existing directory.
        source_root = self._source_root.resolve()

        if not source_root.is_dir():
            raise EngineAdapterError(
                "source_root must identify an existing directory."
            )

        # Resolve the Unity project and require its Assets directory.
        unity_project_root = Path(project_root).resolve()

        if not unity_project_root.is_dir():
            raise EngineAdapterError(
                "project_root must identify an existing Unity project directory."
            )

        assets_root = unity_project_root / "Assets"

        if not assets_root.is_dir():
            raise EngineAdapterError(
                "Unity project must contain an existing Assets directory."
            )

        # Build the configured destination and confirm it remains in the project.
        destination_root = (
            unity_project_root / self._destination_path
        ).resolve()

        try:
            destination_root.relative_to(assets_root.resolve())
        except ValueError:
            raise EngineAdapterError(
                "Unity destination must remain inside the Assets directory."
            )

        # Validate every source path before creating or copying destination files.
        files = export_record["files"]

        if not files:
            raise EngineAdapterError(
                "Unity export must contain at least one output file."
            )

        source_files = []
        source_parents = []
        seen_source_paths = set()

        for file_record in files:
            # Normalize the character-relative path from the export record.
            relative_path = self._validate_export_file_path(
                file_record["path"]
            )

            source_path = self._resolve_inside_root(
                source_root,
                relative_path,
            )

            if not source_path.is_file():
                raise EngineAdapterError(
                    "Export file does not exist: {}".format(
                        file_record["path"]
                    )
                )

            # Reject duplicate physical paths even if their file IDs differ.
            source_key = os.path.normcase(str(source_path))

            if source_key in seen_source_paths:
                raise EngineAdapterError(
                    "Unity export contains duplicate source file paths."
                )

            seen_source_paths.add(source_key)
            source_files.append((file_record, source_path))
            source_parents.append(source_path.parent)

        # The Unity profile declares FBX output, so require an FBX file.
        if not any(
            source_path.suffix.lower() == ".fbx"
            for _, source_path in source_files
        ):
            raise EngineAdapterError(
                "Unity export must contain at least one FBX file."
            )

        # Preserve subdirectories beneath the common export folder.
        common_source_root = Path(
            os.path.commonpath(
                [str(parent) for parent in source_parents]
            )
        )

        planned_copies = []
        seen_destination_paths = set()

        for file_record, source_path in source_files:
            # Derive a stable destination-relative path for each output file.
            relative_destination = source_path.relative_to(
                common_source_root
            )

            destination_file = (
                destination_root / relative_destination
            ).resolve()

            try:
                destination_file.relative_to(destination_root)
            except ValueError:
                raise EngineAdapterError(
                    "Unity destination file escapes the configured folder."
                )

            # Reject duplicate destination names before modifying the project.
            destination_key = os.path.normcase(str(destination_file))

            if destination_key in seen_destination_paths:
                raise EngineAdapterError(
                    "Unity export contains duplicate destination paths."
                )

            seen_destination_paths.add(destination_key)

            if destination_file.exists():
                raise EngineAdapterError(
                    "Unity destination file already exists: {}".format(
                        destination_file
                    )
                )

            planned_copies.append(
                (source_path, destination_file)
            )

        # Create the destination only after all export files pass preflight.
        try:
            destination_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise EngineAdapterError(
                "Could not create Unity destination: {}".format(exc)
            )

        imported_paths = []
        created_files = []

        try:
            # Copy each validated output while preserving its relative layout.
            for source_path, destination_file in planned_copies:
                destination_file.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                shutil.copy2(source_path, destination_file)
                created_files.append(destination_file)

                imported_paths.append(
                    destination_file.relative_to(
                        unity_project_root
                    ).as_posix()
                )

        except OSError as exc:
            # Remove files created by this operation if a later copy fails.
            for created_file in reversed(created_files):
                try:
                    created_file.unlink(missing_ok=True)
                except OSError:
                    pass

            raise EngineAdapterError(
                "Unity asset import failed: {}".format(exc)
            )

        # Keep staging-only operation backward compatible when Editor is absent.
        if self._editor_import_runner is None:
            return EngineAdapterResult(
                engine=self.engine_name,
                export_id=export_record["exportId"],
                status="Completed",
                imported_file_paths=tuple(imported_paths),
                messages=(
                    "Installed {} file(s) into Unity Assets.".format(
                        len(imported_paths)
                    ),
                    "Unity Editor import was not run because "
                    "editor_executable is not configured.",
                ),
            )

        # Send only staged FBX files to the Unity Editor runner.
        fbx_asset_paths = [
            path
            for path in imported_paths
            if PurePosixPath(path).suffix.lower() == ".fbx"
        ]

        try:
            editor_response = self._editor_import_runner.import_assets(
                unity_project_root,
                fbx_asset_paths,
            )

        except UnityEditorImportError as exc:
            # Preserve staged files so a failed Editor import can be diagnosed.
            return EngineAdapterResult(
                engine=self.engine_name,
                export_id=export_record["exportId"],
                status="Failed",
                imported_file_paths=tuple(imported_paths),
                messages=(
                    "Staged {} file(s) into Unity Assets.".format(
                        len(imported_paths)
                    ),
                    "Unity Editor import failed; staged files were retained.",
                ),
                error=str(exc),
            )

        # Report success only after the Editor runner confirms every FBX import.
        unity_version = editor_response["unityVersion"]

        return EngineAdapterResult(
            engine=self.engine_name,
            export_id=export_record["exportId"],
            status="Completed",
            imported_file_paths=tuple(imported_paths),
            messages=(
                "Installed {} file(s) into Unity Assets.".format(
                    len(imported_paths)
                ),
                "Unity Editor imported {} FBX asset(s) using version {}.".format(
                    len(fbx_asset_paths),
                    unity_version,
                ),
            ),
        )
