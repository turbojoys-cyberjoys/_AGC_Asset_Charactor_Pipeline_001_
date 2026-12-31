"""Unreal Engine adapter for installing and importing character exports."""

import os
import shutil
from pathlib import Path, PurePosixPath, PureWindowsPath

from EngineAdapters.EngineAdapter import (
    EngineAdapter,
    EngineAdapterError,
)
from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from EngineAdapters.Unreal.UnrealEditorImportRunner import (
    UnrealEditorImportError,
    UnrealEditorImportRunner,
)


class UnrealAdapter(EngineAdapter):
    """Install completed exports and optionally import them in Unreal Editor."""

    def __init__(
        self,
        source_root,
        destination_path="Content/Characters",
        editor_executable=None,
        engine_version="Auto",
        import_type="skeletal_mesh",
        import_timeout_seconds=1800,
    ):
        # Normalize the character asset root and reject empty input.
        try:
            raw_source_root = os.fspath(source_root)
        except TypeError:
            raise ValueError("source_root must be a valid path.")

        if not isinstance(raw_source_root, str) or not raw_source_root.strip():
            raise ValueError("source_root must be a non-empty path.")

        self._source_root = Path(raw_source_root)

        # Validate the configured destination as a project-relative Content path.
        self._destination_path = self._validate_destination_path(
            destination_path
        )

        # Preserve the original staging-only mode when no Editor is configured.
        self._editor_import_runner = None

        if editor_executable is not None:
            self._editor_import_runner = UnrealEditorImportRunner(
                editor_executable=editor_executable,
                engine_version=engine_version,
                import_type=import_type,
                timeout_seconds=import_timeout_seconds,
            )

    @property
    def engine_name(self):
        """Return the manifest engine identifier."""
        return "Unreal"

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

        # Unreal project assets must be installed beneath Content.
        if (
            not posix_path.parts
            or posix_path.parts[0].lower() != "content"
        ):
            raise ValueError(
                "destination_path must be inside the Unreal Content directory."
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

    @staticmethod
    def _find_unreal_project_file(project_root):
        # Require an unambiguous project file before launching Unreal Editor.
        project_files = sorted(project_root.glob("*.uproject"))

        if not project_files:
            raise EngineAdapterError(
                "Unreal Editor automation requires a .uproject file "
                "in the project root."
            )

        if len(project_files) > 1:
            raise EngineAdapterError(
                "Unreal Editor automation found multiple .uproject files. "
                "The project root must identify one project."
            )

        return project_files[0]

    @staticmethod
    def _build_editor_import_requests(
        planned_copies,
        content_root,
    ):
        # Build package destinations from the copied FBX locations.
        requests = []

        for source_path, destination_file in planned_copies:
            if source_path.suffix.lower() != ".fbx":
                continue

            relative_package_path = destination_file.parent.relative_to(
                content_root
            ).as_posix()

            package_path = "/Game"

            if relative_package_path and relative_package_path != ".":
                package_path += "/" + relative_package_path

            requests.append({
                "filename": str(destination_file.resolve()),
                "destination_path": package_path,
            })

        if not requests:
            raise EngineAdapterError(
                "Unreal Editor automation requires at least one FBX file."
            )

        return requests

    def _run_editor_import(
        self,
        planned_copies,
        content_root,
        project_root,
    ):
        """Run the configured Unreal Editor import after file staging."""

        project_file = self._find_unreal_project_file(project_root)

        import_requests = self._build_editor_import_requests(
            planned_copies,
            content_root,
        )

        try:
            return self._editor_import_runner.import_assets(
                project_file,
                import_requests,
            )

        except UnrealEditorImportError as exc:
            raise EngineAdapterError(
                "Unreal Editor import failed after file staging. "
                "The staged source files have been retained for inspection "
                "or retry. {}".format(exc)
            )

    def _import_export(
        self,
        export_record,
        target_record,
        project_root,
    ):
        """Install a completed export and optionally import it in Unreal."""

        # Resolve the character asset root and require an existing directory.
        source_root = self._source_root.resolve()

        if not source_root.is_dir():
            raise EngineAdapterError(
                "source_root must identify an existing directory."
            )

        # Resolve the Unreal project and require its Content directory.
        unreal_project_root = Path(project_root).resolve()

        if not unreal_project_root.is_dir():
            raise EngineAdapterError(
                "project_root must identify an existing Unreal project directory."
            )

        content_root = unreal_project_root / "Content"

        if not content_root.is_dir():
            raise EngineAdapterError(
                "Unreal project must contain an existing Content directory."
            )

        # Build the configured destination and confirm it remains in Content.
        destination_root = (
            unreal_project_root / self._destination_path
        ).resolve()

        try:
            destination_root.relative_to(content_root.resolve())
        except ValueError:
            raise EngineAdapterError(
                "Unreal destination must remain inside the Content directory."
            )

        # Validate every source path before creating or copying destination files.
        files = export_record["files"]

        if not files:
            raise EngineAdapterError(
                "Unreal export must contain at least one output file."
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
                    "Unreal export contains duplicate source file paths."
                )

            seen_source_paths.add(source_key)
            source_files.append((file_record, source_path))
            source_parents.append(source_path.parent)

        # The Unreal export profile declares FBX output, so require an FBX file.
        if not any(
            source_path.suffix.lower() == ".fbx"
            for _, source_path in source_files
        ):
            raise EngineAdapterError(
                "Unreal export must contain at least one FBX file."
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
                    "Unreal destination file escapes the configured folder."
                )

            # Reject duplicate destination names before modifying the project.
            destination_key = os.path.normcase(str(destination_file))

            if destination_key in seen_destination_paths:
                raise EngineAdapterError(
                    "Unreal export contains duplicate destination paths."
                )

            seen_destination_paths.add(destination_key)

            # Never overwrite files already installed in the Unreal project.
            if destination_file.exists():
                raise EngineAdapterError(
                    "Unreal destination file already exists: {}".format(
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
                "Could not create Unreal destination: {}".format(exc)
            )

        installed_paths = []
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

                installed_paths.append(
                    destination_file.relative_to(
                        unreal_project_root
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
                "Unreal asset installation failed: {}".format(exc)
            )

        # Keep the legacy staging-only behavior when no Editor is configured.
        if self._editor_import_runner is None:
            return EngineAdapterResult(
                engine=self.engine_name,
                export_id=export_record["exportId"],
                status="Completed",
                imported_file_paths=tuple(installed_paths),
                messages=(
                    "Installed {} file(s) into Unreal Content. "
                    "Unreal Editor asset import and .uasset creation "
                    "are not performed because Editor automation "
                    "is not configured.".format(len(installed_paths)),
                ),
            )

        # Run the actual Editor import and return Unreal object paths.
        response = self._run_editor_import(
            planned_copies,
            content_root.resolve(),
            unreal_project_root,
        )

        imported_object_paths = tuple(
            response["importedObjectPaths"]
        )

        return EngineAdapterResult(
            engine=self.engine_name,
            export_id=export_record["exportId"],
            status="Completed",
            imported_file_paths=imported_object_paths,
            messages=(
                "Installed {} source file(s) into Unreal Content.".format(
                    len(installed_paths)
                ),
                "Unreal Editor {} imported and saved {} asset(s).".format(
                    response["engineVersion"],
                    len(imported_object_paths),
                ),
            ),
        )
