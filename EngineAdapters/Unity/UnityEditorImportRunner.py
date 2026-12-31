
import json
import os
import subprocess
import tempfile
from pathlib import Path


class UnityEditorImportError(RuntimeError):
    """Raised when Unity Editor FBX import automation fails."""


class UnityEditorImportRunner:
    """Run Unity Editor FBX imports through the managed C# bridge."""

    REQUEST_ENV = "AGC_UNITY_IMPORT_REQUEST"
    RESPONSE_ENV = "AGC_UNITY_IMPORT_RESPONSE"

    EXECUTE_METHOD = (
        "AGCCharacterPipeline.Editor.AGCUnityImportBridge.Import"
    )

    ANIMATION_TYPES = (
        "Generic",
        "Humanoid",
        "Legacy",
        "None",
    )

    def __init__(
        self,
        editor_executable,
        animation_type="Generic",
        expected_unity_version="Auto",
        timeout_seconds=600,
    ):
        self.editor_executable = Path(
            editor_executable
        ).expanduser()

        self.animation_type = animation_type
        self.expected_unity_version = expected_unity_version
        self.timeout_seconds = timeout_seconds

        # Validate configuration before launching an external process.
        if animation_type not in self.ANIMATION_TYPES:
            raise ValueError(
                "Unsupported Unity animation type: "
                + str(animation_type)
            )

        if (
            not isinstance(timeout_seconds, (int, float))
            or isinstance(timeout_seconds, bool)
            or timeout_seconds <= 0
        ):
            raise ValueError(
                "timeout_seconds must be a positive number"
            )

        if not isinstance(expected_unity_version, str):
            raise ValueError(
                "expected_unity_version must be a string"
            )

    def import_assets(self, project_root, asset_paths):
        """Import staged FBX assets into the specified Unity project."""

        # Resolve the project root before validating staged assets.
        project_root = Path(
            project_root
        ).expanduser().resolve()

        self._validate_editor()
        self._validate_project(project_root)

        normalized_paths = self._validate_asset_paths(
            project_root,
            asset_paths,
        )

        # The bridge source is shipped alongside this Python runner.
        bridge_source = Path(__file__).with_name(
            "AGCUnityImportBridge.cs"
        )

        if not bridge_source.is_file():
            raise UnityEditorImportError(
                "Unity Editor bridge source was not found: "
                + str(bridge_source)
            )

        bridge_destination = (
            project_root
            / "Assets"
            / "Editor"
            / "AGCCharacterPipeline"
            / "AGCUnityImportBridge.cs"
        )

        self._install_bridge(
            bridge_source,
            bridge_destination,
        )

        return self._run_editor(
            project_root,
            normalized_paths,
        )

    def _validate_editor(self):
        """Ensure the configured Unity Editor executable exists."""

        if not self.editor_executable.is_file():
            raise UnityEditorImportError(
                "Unity Editor executable does not exist: "
                + str(self.editor_executable)
            )

    @staticmethod
    def _validate_project(project_root):
        """Ensure the selected directory is a Unity project."""

        if not project_root.is_dir():
            raise UnityEditorImportError(
                "Unity project directory does not exist: "
                + str(project_root)
            )

        if not (project_root / "Assets").is_dir():
            raise UnityEditorImportError(
                "Unity project is missing its Assets directory"
            )

        if not (project_root / "ProjectSettings").is_dir():
            raise UnityEditorImportError(
                "Unity project is missing its ProjectSettings directory"
            )

    @staticmethod
    def _is_within_directory(directory, target):
        """Compare path ancestry while handling Windows path aliases."""

        directory = Path(directory)
        target = Path(target)

        current = target

        # Compare filesystem identity instead of path strings.
        # This handles Windows short-name and long-name aliases.
        while True:
            try:
                if os.path.samefile(
                    str(directory),
                    str(current),
                ):
                    return True
            except OSError:
                pass

            parent = current.parent

            if parent == current:
                return False

            current = parent

    @classmethod
    def _validate_asset_paths(cls, project_root, asset_paths):
        """Validate staged FBX paths and return normalized project paths."""

        if not isinstance(asset_paths, (list, tuple)):
            raise UnityEditorImportError(
                "asset_paths must be a list or tuple"
            )

        if not asset_paths:
            raise UnityEditorImportError(
                "At least one FBX asset path is required"
            )

        normalized_paths = []
        seen_paths = set()

        for asset_path in asset_paths:
            if (
                not isinstance(asset_path, str)
                or not asset_path.strip()
            ):
                raise UnityEditorImportError(
                    "Every asset path must be a non-empty string"
                )

            relative = asset_path.replace("\\", "/")

            # Unity AssetDatabase paths must be project-relative.
            if not relative.startswith("Assets/"):
                raise UnityEditorImportError(
                    "Asset path must be inside Assets: "
                    + relative
                )

            path_parts = relative.split("/")

            if ".." in path_parts:
                raise UnityEditorImportError(
                    "Asset path cannot contain parent traversal: "
                    + relative
                )

            if Path(relative).suffix.lower() != ".fbx":
                raise UnityEditorImportError(
                    "Only FBX assets are supported: "
                    + relative
                )

            # Resolve the physical file before checking project ancestry.
            absolute = (
                project_root / Path(relative)
            ).resolve()

            if not cls._is_within_directory(
                project_root,
                absolute,
            ):
                raise UnityEditorImportError(
                    "Resolved asset path escapes the project: "
                    + relative
                )

            if not absolute.is_file():
                raise UnityEditorImportError(
                    "Staged FBX file does not exist: "
                    + relative
                )

            # Normalize separators for the Unity C# bridge.
            normalized = relative
            path_key = normalized.casefold()

            if path_key in seen_paths:
                raise UnityEditorImportError(
                    "Duplicate FBX asset path: "
                    + normalized
                )

            seen_paths.add(path_key)
            normalized_paths.append(normalized)

        # Return a list to match the established test contract.
        return normalized_paths

    @staticmethod
    def _install_bridge(bridge_source, bridge_destination):
        """Install the bridge without overwriting conflicting user code."""

        source_content = bridge_source.read_text(
            encoding="utf-8"
        )

        bridge_destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if bridge_destination.exists():
            existing_content = bridge_destination.read_text(
                encoding="utf-8"
            )

            if existing_content != source_content:
                raise UnityEditorImportError(
                    "A different Unity import bridge already exists. "
                    "Refusing to overwrite: "
                    + str(bridge_destination)
                )

            return

        bridge_destination.write_text(
            source_content,
            encoding="utf-8",
        )

    def _run_editor(self, project_root, asset_paths):
        """Launch Unity in batch mode and validate its import response."""

        with tempfile.TemporaryDirectory(
            prefix="agc_unity_import_"
        ) as temporary_directory:

            temporary_root = Path(temporary_directory)

            request_path = temporary_root / "request.json"
            response_path = temporary_root / "response.json"
            log_path = temporary_root / "unity_editor.log"

            # Write the request consumed by the Unity C# bridge.
            request_data = {
                "assetPaths": list(asset_paths),
                "animationType": self.animation_type,
            }

            request_path.write_text(
                json.dumps(request_data, indent=2),
                encoding="utf-8",
            )

            environment = os.environ.copy()

            environment[self.REQUEST_ENV] = str(request_path)
            environment[self.RESPONSE_ENV] = str(response_path)

            command = [
                str(self.editor_executable.resolve()),
                "-batchmode",
                "-quit",
                "-projectPath",
                str(project_root),
                "-executeMethod",
                self.EXECUTE_METHOD,
                "-logFile",
                str(log_path),
            ]

            try:
                process = subprocess.run(
                    command,
                    cwd=str(project_root),
                    env=environment,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    universal_newlines=True,
                    timeout=self.timeout_seconds,
                    check=False,
                )

            except subprocess.TimeoutExpired as exc:
                raise UnityEditorImportError(
                    "Unity Editor import timed out after "
                    + str(self.timeout_seconds)
                    + " seconds"
                ) from exc

            except OSError as exc:
                raise UnityEditorImportError(
                    "Unable to launch Unity Editor: "
                    + str(exc)
                ) from exc

            # The bridge must write a response even when an import fails.
            if not response_path.is_file():
                log_tail = self._read_log_tail(log_path)

                raise UnityEditorImportError(
                    "Unity Editor did not produce an import response. "
                    "Exit code: "
                    + str(process.returncode)
                    + ". Log: "
                    + log_tail
                )

            try:
                response = json.loads(
                    response_path.read_text(
                        encoding="utf-8"
                    )
                )

            except (OSError, ValueError) as exc:
                raise UnityEditorImportError(
                    "Unity Editor returned an invalid JSON response"
                ) from exc

            if process.returncode != 0:
                raise UnityEditorImportError(
                    "Unity Editor exited with code "
                    + str(process.returncode)
                    + ": "
                    + self._read_log_tail(log_path)
                )

            if not isinstance(response, dict):
                raise UnityEditorImportError(
                    "Unity Editor response must be a JSON object"
                )

            if response.get("success") is not True:
                raise UnityEditorImportError(
                    "Unity Editor import failed: "
                    + str(
                        response.get(
                            "error",
                            "Unknown Unity Editor error",
                        )
                    )
                )

            # Validate the actual Unity version reported by the bridge.
            unity_version = response.get("unityVersion")

            if (
                not isinstance(unity_version, str)
                or not unity_version
            ):
                raise UnityEditorImportError(
                    "Unity Editor response is missing unityVersion"
                )

            if (
                self.expected_unity_version != "Auto"
                and not unity_version.startswith(
                    self.expected_unity_version
                )
            ):
                raise UnityEditorImportError(
                    "Unexpected Unity version. Expected "
                    + self.expected_unity_version
                    + ", received "
                    + unity_version
                )

            # Validate the structured asset records returned by the bridge.
            imported_assets = response.get("importedAssets")

            if not isinstance(imported_assets, list):
                raise UnityEditorImportError(
                    "Unity Editor response is missing importedAssets"
                )

            # Extract paths from the structured import records.
            imported_set = {
                asset["assetPath"].casefold()
                for asset in imported_assets
                if (
                    isinstance(asset, dict)
                    and isinstance(asset.get("assetPath"), str)
                )
            }

            # Confirm that every requested FBX was imported successfully.
            missing_paths = [
                path
                for path in asset_paths
                if path.casefold() not in imported_set
            ]

            if missing_paths:
                raise UnityEditorImportError(
                    "Unity Editor did not confirm these imported assets: "
                    + ", ".join(missing_paths)
                )

            return response

    @staticmethod
    def _read_log_tail(log_path, max_characters=4000):
        """Read the end of the Unity log for actionable error context."""

        try:
            if not log_path.is_file():
                return "No Unity log file was produced."

            content = log_path.read_text(
                encoding="utf-8",
                errors="replace",
            )

            return content[-max_characters:]

        except OSError:
            return "Unity log could not be read."
