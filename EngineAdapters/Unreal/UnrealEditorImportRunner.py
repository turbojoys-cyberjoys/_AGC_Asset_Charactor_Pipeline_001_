"""Launch Unreal Editor and coordinate automated FBX asset imports."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


class UnrealEditorImportError(Exception):
    """Raised when Unreal Editor automation cannot complete."""


class UnrealEditorImportRunner:
    """Coordinate an Unreal Editor import through a JSON request/response."""

    SUPPORTED_VERSIONS = {
        (4, 27),
    }

    # The AssetImportTask and FBX import APIs are available across UE5.
    SUPPORTED_UE5_MINOR_RANGE = range(0, 10)

    def __init__(
        self,
        editor_executable,
        engine_version="Auto",
        import_type="skeletal_mesh",
        timeout_seconds=1800,
    ):
        # Validate the configured Editor executable path.
        try:
            executable_value = os.fspath(editor_executable)
        except TypeError:
            raise ValueError(
                "editor_executable must be a valid path."
            )

        if (
            not isinstance(executable_value, str)
            or not executable_value.strip()
        ):
            raise ValueError(
                "editor_executable must be a non-empty path."
            )

        self._editor_executable = Path(executable_value)

        # Validate the requested engine version.
        if (
            not isinstance(engine_version, str)
            or not engine_version.strip()
        ):
            raise ValueError(
                "engine_version must be 'Auto' or a version such as '5.4'."
            )

        if engine_version.lower() == "auto":
            self._engine_version = "Auto"
        else:
            if not re.match(r"^\d+\.\d+$", engine_version):
                raise ValueError(
                    "engine_version must be 'Auto' or use major.minor format."
                )

            self._engine_version = engine_version

        # Validate the supported FBX import type.
        if import_type not in ("skeletal_mesh", "static_mesh"):
            raise ValueError(
                "import_type must be 'skeletal_mesh' or 'static_mesh'."
            )

        self._import_type = import_type

        # Require a positive timeout to prevent an indefinitely running Editor.
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or timeout_seconds <= 0
        ):
            raise ValueError(
                "timeout_seconds must be a positive number."
            )

        self._timeout_seconds = timeout_seconds

        # Resolve the Editor-side script relative to this module.
        self._script_path = (
            Path(__file__).resolve().parent
            / "UnrealEditorImportScript.py"
        )

    @classmethod
    def parse_engine_version(cls, version_string):
        """Extract the major and minor version from an Unreal version string."""

        if not isinstance(version_string, str):
            raise UnrealEditorImportError(
                "Unreal Editor returned an invalid engine version."
            )

        match = re.match(
            r"^\s*(\d+)\.(\d+)",
            version_string,
        )

        if not match:
            raise UnrealEditorImportError(
                "Could not parse Unreal Engine version: {}".format(
                    version_string
                )
            )

        return int(match.group(1)), int(match.group(2))

    @classmethod
    def validate_supported_version(cls, version_string):
        """Reject engine versions outside the declared compatibility range."""

        version = cls.parse_engine_version(version_string)

        if version in cls.SUPPORTED_VERSIONS:
            return version

        if (
            version[0] == 5
            and version[1] in cls.SUPPORTED_UE5_MINOR_RANGE
        ):
            return version

        raise UnrealEditorImportError(
            "Unreal Engine version {} is not in the supported "
            "compatibility range. Supported versions are UE 4.27 "
            "and UE 5.0 through UE 5.9.".format(version_string)
        )

    @staticmethod
    def _validate_import_requests(imports):
        """Validate every FBX path and Unreal package destination."""

        if not isinstance(imports, list) or not imports:
            raise UnrealEditorImportError(
                "At least one FBX import request is required."
            )

        validated = []

        for index, item in enumerate(imports):
            if not isinstance(item, dict):
                raise UnrealEditorImportError(
                    "Import request {} must be a dictionary.".format(index)
                )

            filename = item.get("filename")
            destination_path = item.get("destination_path")

            if not isinstance(filename, str) or not filename.strip():
                raise UnrealEditorImportError(
                    "Import request {} requires a filename.".format(index)
                )

            source_file = Path(filename).resolve()

            if not source_file.is_file():
                raise UnrealEditorImportError(
                    "FBX source file does not exist: {}".format(source_file)
                )

            if source_file.suffix.lower() != ".fbx":
                raise UnrealEditorImportError(
                    "Only FBX files can be submitted to the Unreal importer."
                )

            if (
                not isinstance(destination_path, str)
                or not destination_path.startswith("/Game/")
                or ".." in destination_path.replace("\\", "/").split("/")
            ):
                raise UnrealEditorImportError(
                    "Import destination must be a safe /Game/ package path."
                )

            validated.append({
                "filename": str(source_file),
                "destination_path": destination_path,
            })

        return validated

    def import_assets(self, project_file, imports):
        """Launch Unreal Editor and return its structured import result."""

        # Validate the Unreal project file before launching the Editor.
        project_path = Path(project_file).resolve()

        if not project_path.is_file():
            raise UnrealEditorImportError(
                "Unreal project file does not exist: {}".format(project_path)
            )

        # Validate the configured Editor and its companion Python script.
        if not self._editor_executable.is_file():
            raise UnrealEditorImportError(
                "Unreal Editor executable does not exist: {}".format(
                    self._editor_executable
                )
            )

        if not self._script_path.is_file():
            raise UnrealEditorImportError(
                "Unreal Editor import script is missing: {}".format(
                    self._script_path
                )
            )

        validated_imports = self._validate_import_requests(imports)

        # Use a temporary directory so concurrent pipeline runs do not
        # overwrite each other's request and response files.
        with tempfile.TemporaryDirectory(
            prefix="agc_unreal_import_"
        ) as temporary_directory:

            temporary_root = Path(temporary_directory)
            request_path = temporary_root / "request.json"
            response_path = temporary_root / "response.json"

            request_data = {
                "schemaVersion": "1.0",
                "requestedEngineVersion": self._engine_version,
                "importType": self._import_type,
                "imports": validated_imports,
            }

            # Write the request before starting the external Editor process.
            with request_path.open("w", encoding="utf-8") as request_file:
                json.dump(
                    request_data,
                    request_file,
                    indent=2,
                )

            # Pass request and response locations through the child process
            # environment instead of relying on command-line quoting.
            environment = os.environ.copy()
            environment["AGC_UNREAL_IMPORT_REQUEST"] = str(request_path)
            environment["AGC_UNREAL_IMPORT_RESPONSE"] = str(response_path)

            command = [
                str(self._editor_executable),
                str(project_path),
                "-ExecutePythonScript={}".format(self._script_path),
                "-unattended",
                "-nop4",
                "-nosplash",
                "-stdout",
                "-FullStdOutLogOutput",
            ]

            try:
                # Run the Editor without a shell and enforce the configured timeout.
                process_result = subprocess.run(
                    command,
                    cwd=str(project_path.parent),
                    env=environment,
                    capture_output=True,
                    text=True,
                    timeout=self._timeout_seconds,
                    check=False,
                )

            except subprocess.TimeoutExpired:
                raise UnrealEditorImportError(
                    "Unreal Editor import timed out after {} seconds.".format(
                        self._timeout_seconds
                    )
                )

            except OSError as exc:
                raise UnrealEditorImportError(
                    "Could not launch Unreal Editor: {}".format(exc)
                )

            # A non-zero process exit is a failure even if a response exists.
            if process_result.returncode != 0:
                error_output = (
                    process_result.stderr
                    or process_result.stdout
                    or "No process output was returned."
                )

                raise UnrealEditorImportError(
                    "Unreal Editor exited with code {}: {}".format(
                        process_result.returncode,
                        error_output[-4000:],
                    )
                )

            # The structured response is authoritative for import completion.
            if not response_path.is_file():
                raise UnrealEditorImportError(
                    "Unreal Editor did not produce an import response. "
                    "Check that Python Editor Script Plugin and "
                    "Editor Scripting Utilities are enabled in the project."
                )

            try:
                with response_path.open(
                    "r",
                    encoding="utf-8",
                ) as response_file:
                    response_data = json.load(response_file)

            except (OSError, ValueError) as exc:
                raise UnrealEditorImportError(
                    "Unreal Editor returned an unreadable response: {}".format(
                        exc
                    )
                )

            # Validate the response schema before trusting its contents.
            if not isinstance(response_data, dict):
                raise UnrealEditorImportError(
                    "Unreal Editor response must be a JSON object."
                )

            if response_data.get("schemaVersion") != "1.0":
                raise UnrealEditorImportError(
                    "Unreal Editor returned an unsupported response schema."
                )

            actual_version = response_data.get("engineVersion")

            # Validate the actual runtime version reported by Unreal.
            actual_version_tuple = self.validate_supported_version(
                actual_version
            )

            if self._engine_version != "Auto":
                requested_tuple = self.parse_engine_version(
                    self._engine_version
                )

                if actual_version_tuple != requested_tuple:
                    raise UnrealEditorImportError(
                        "Configured Unreal version {} does not match "
                        "the running Editor version {}.".format(
                            self._engine_version,
                            actual_version,
                        )
                    )

            if response_data.get("status") != "Completed":
                raise UnrealEditorImportError(
                    response_data.get(
                        "error",
                        "Unreal Editor reported an unsuccessful import.",
                    )
                )

            imported_paths = response_data.get("importedObjectPaths")

            if not isinstance(imported_paths, list) or not imported_paths:
                raise UnrealEditorImportError(
                    "Unreal Editor reported completion without imported assets."
                )

            if not all(
                isinstance(path, str) and path.strip()
                for path in imported_paths
            ):
                raise UnrealEditorImportError(
                    "Unreal Editor returned invalid imported object paths."
                )

            return response_data
