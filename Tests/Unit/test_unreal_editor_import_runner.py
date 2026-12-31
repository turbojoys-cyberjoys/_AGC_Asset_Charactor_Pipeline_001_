"""Unit tests for the Unreal Editor import process bridge."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from EngineAdapters.Unreal.UnrealEditorImportRunner import (
    UnrealEditorImportError,
    UnrealEditorImportRunner,
)


class TestUnrealEditorImportRunner(unittest.TestCase):
    """Verify Editor process handling and structured import responses."""

    def setUp(self):
        # Create an isolated fake Unreal installation and project.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_directory.name)

        self.editor_executable = self.test_root / "UnrealEditor-Cmd.exe"
        self.editor_executable.write_bytes(b"fake editor")

        self.project_file = self.test_root / "TestProject.uproject"
        self.project_file.write_text("{}", encoding="utf-8")

        self.fbx_file = self.test_root / "CHR_Test.fbx"
        self.fbx_file.write_bytes(b"fake fbx")

        # Use the real companion script path shipped with the runner.
        self.runner = UnrealEditorImportRunner(
            editor_executable=self.editor_executable,
            engine_version="Auto",
            import_type="skeletal_mesh",
        )

        self.imports = [{
            "filename": str(self.fbx_file),
            "destination_path": "/Game/Characters/CHR_Test",
        }]

    def tearDown(self):
        # Remove all temporary test files.
        self.temp_directory.cleanup()

    def _write_success_response(self, environment):
        # Simulate the JSON response written by Unreal Editor.
        response_path = Path(
            environment["AGC_UNREAL_IMPORT_RESPONSE"]
        )

        response = {
            "schemaVersion": "1.0",
            "status": "Completed",
            "engineVersion": "5.4.4",
            "importedObjectPaths": [
                "/Game/Characters/CHR_Test/SK_CHR_Test.SK_CHR_Test"
            ],
            "messages": ["Import completed."],
            "error": "",
        }

        response_path.write_text(
            json.dumps(response),
            encoding="utf-8",
        )

    def test_successful_editor_import_returns_structured_result(self):
        # Simulate a successful Editor run and response.
        def fake_run(command, **kwargs):
            self._write_success_response(kwargs["env"])
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="Editor completed.",
                stderr="",
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            result = self.runner.import_assets(
                self.project_file,
                self.imports,
            )

        self.assertEqual(result["status"], "Completed")
        self.assertEqual(result["engineVersion"], "5.4.4")
        self.assertEqual(
            result["importedObjectPaths"],
            [
                "/Game/Characters/CHR_Test/SK_CHR_Test.SK_CHR_Test"
            ],
        )

    def test_editor_command_uses_project_and_python_script(self):
        # Verify the expected command-line invocation.
        def fake_run(command, **kwargs):
            self._write_success_response(kwargs["env"])

            self.assertEqual(
                command[0],
                str(self.editor_executable),
            )
            # Compare the actual filesystem target rather than Windows path spelling.
            self.assertTrue(
                Path(command[1]).samefile(self.project_file)
            )
            self.assertTrue(
                any(
                    argument.startswith("-ExecutePythonScript=")
                    for argument in command
                )
            )
            self.assertIn("-unattended", command)
            self.assertIn("-nop4", command)

            return subprocess.CompletedProcess(
                command,
                0,
                stdout="",
                stderr="",
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            self.runner.import_assets(
                self.project_file,
                self.imports,
            )

    def test_rejects_explicit_engine_version_mismatch(self):
        # An explicit requested version must match the running Editor.
        runner = UnrealEditorImportRunner(
            editor_executable=self.editor_executable,
            engine_version="5.3",
        )

        def fake_run(command, **kwargs):
            self._write_success_response(kwargs["env"])
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="",
                stderr="",
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            with self.assertRaises(UnrealEditorImportError):
                runner.import_assets(
                    self.project_file,
                    self.imports,
                )

    def test_rejects_unsupported_engine_version(self):
        # Unknown engine versions must not be treated as compatible.
        def fake_run(command, **kwargs):
            response_path = Path(
                kwargs["env"]["AGC_UNREAL_IMPORT_RESPONSE"]
            )

            response_path.write_text(
                json.dumps({
                    "schemaVersion": "1.0",
                    "status": "Completed",
                    "engineVersion": "6.0.0",
                    "importedObjectPaths": ["/Game/Test.Test"],
                    "messages": [],
                    "error": "",
                }),
                encoding="utf-8",
            )

            return subprocess.CompletedProcess(
                command,
                0,
                stdout="",
                stderr="",
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            with self.assertRaises(UnrealEditorImportError):
                self.runner.import_assets(
                    self.project_file,
                    self.imports,
                )

    def test_rejects_nonzero_editor_exit_code(self):
        # A failed Editor process must not be reported as a successful import.
        def fake_run(command, **kwargs):
            return subprocess.CompletedProcess(
                command,
                1,
                stdout="",
                stderr="Editor failure",
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            with self.assertRaises(UnrealEditorImportError):
                self.runner.import_assets(
                    self.project_file,
                    self.imports,
                )

    def test_rejects_missing_editor_response(self):
        # A zero exit code without a response is not sufficient evidence.
        def fake_run(command, **kwargs):
            return subprocess.CompletedProcess(
                command,
                0,
                stdout="",
                stderr="",
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            with self.assertRaises(UnrealEditorImportError):
                self.runner.import_assets(
                    self.project_file,
                    self.imports,
                )

    def test_handles_editor_timeout(self):
        # A hung Editor process must produce a controlled pipeline error.
        def fake_run(command, **kwargs):
            raise subprocess.TimeoutExpired(
                command,
                timeout=1800,
            )

        with patch(
            "EngineAdapters.Unreal.UnrealEditorImportRunner.subprocess.run",
            side_effect=fake_run,
        ):
            with self.assertRaises(UnrealEditorImportError):
                self.runner.import_assets(
                    self.project_file,
                    self.imports,
                )

    def test_rejects_missing_fbx_source(self):
        # The runner must reject missing source files before launching Editor.
        invalid_imports = [{
            "filename": str(self.test_root / "Missing.fbx"),
            "destination_path": "/Game/Characters",
        }]

        with self.assertRaises(UnrealEditorImportError):
            self.runner.import_assets(
                self.project_file,
                invalid_imports,
            )

    def test_rejects_unsafe_package_destination(self):
        # Package traversal must not escape the /Game/ content root.
        invalid_imports = [{
            "filename": str(self.fbx_file),
            "destination_path": "/Game/Characters/../Outside",
        }]

        with self.assertRaises(UnrealEditorImportError):
            self.runner.import_assets(
                self.project_file,
                invalid_imports,
            )

    def test_version_parser_extracts_major_and_minor(self):
        # Runtime version parsing must tolerate full Unreal build strings.
        self.assertEqual(
            self.runner.parse_engine_version("5.4.4-123456+UE5"),
            (5, 4),
        )
        self.assertEqual(
            self.runner.parse_engine_version("4.27.2"),
            (4, 27),
        )


if __name__ == "__main__":
    unittest.main()
