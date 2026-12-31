"""Unreal Editor-side FBX import script.

This script is executed by UnrealEditor-Cmd.exe through
-ExecutePythonScript. It must use Unreal's embedded Python API.
"""

import json
import os
import re
import traceback


def _write_response(response_path, response_data):
    """Write the Editor result atomically for the external pipeline process."""

    temporary_path = response_path + ".tmp"

    with open(temporary_path, "w", encoding="utf-8") as response_file:
        json.dump(
            response_data,
            response_file,
            indent=2,
        )

    os.replace(temporary_path, response_path)


def _get_engine_version(unreal):
    """Return the actual engine version reported by the running Editor."""

    version_string = unreal.SystemLibrary.get_engine_version()

    if not isinstance(version_string, str):
        raise RuntimeError(
            "Unreal Editor returned an invalid engine version."
        )

    match = re.match(
        r"^\s*(\d+)\.(\d+)",
        version_string,
    )

    if not match:
        raise RuntimeError(
            "Could not parse Unreal Engine version: {}".format(
                version_string
            )
        )

    major = int(match.group(1))
    minor = int(match.group(2))

    # Keep the Editor-side compatibility check aligned with the runner.
    supported = (
        (major == 4 and minor == 27)
        or (major == 5 and 0 <= minor <= 9)
    )

    if not supported:
        raise RuntimeError(
            "Unreal Engine version {} is not supported. "
            "Supported versions are UE 4.27 and UE 5.0 through UE 5.9."
            .format(version_string)
        )

    return version_string, major, minor


def _configure_fbx_options(unreal, import_type):
    """Create the FBX options for the selected asset type."""

    options = unreal.FbxImportUI()

    # Keep mesh import explicit rather than relying on automatic type detection.
    options.set_editor_property("import_mesh", True)
    options.set_editor_property("import_animations", False)
    options.set_editor_property("import_materials", False)
    options.set_editor_property("import_textures", False)

    if import_type == "skeletal_mesh":
        options.set_editor_property("import_as_skeletal", True)
        options.set_editor_property("create_physics_asset", True)

    elif import_type == "static_mesh":
        options.set_editor_property("import_as_skeletal", False)

    else:
        raise RuntimeError(
            "Unsupported FBX import type: {}".format(import_type)
        )

    return options


def _run_import(unreal, request_data):
    """Import each requested FBX file and collect created Unreal assets."""

    import_type = request_data.get("importType")

    if import_type not in ("skeletal_mesh", "static_mesh"):
        raise RuntimeError(
            "Import type must be skeletal_mesh or static_mesh."
        )

    imports = request_data.get("imports")

    if not isinstance(imports, list) or not imports:
        raise RuntimeError(
            "Import request must contain at least one FBX file."
        )

    # Confirm the required Unreal Editor Python APIs are available.
    required_apis = (
        "AssetImportTask",
        "AssetToolsHelpers",
        "FbxImportUI",
    )

    for api_name in required_apis:
        if not hasattr(unreal, api_name):
            raise RuntimeError(
                "Required Unreal Python API is unavailable: {}".format(
                    api_name
                )
            )

    tasks = []

    for index, import_record in enumerate(imports):
        if not isinstance(import_record, dict):
            raise RuntimeError(
                "Import record {} must be a dictionary.".format(index)
            )

        filename = import_record.get("filename")
        destination_path = import_record.get("destination_path")

        # Validate source files again inside the Editor process.
        if not isinstance(filename, str) or not os.path.isfile(filename):
            raise RuntimeError(
                "FBX source file does not exist: {}".format(filename)
            )

        if not filename.lower().endswith(".fbx"):
            raise RuntimeError(
                "Only FBX files can be imported: {}".format(filename)
            )

        # Restrict package destinations to the project's /Game/ content root.
        if (
            not isinstance(destination_path, str)
            or not destination_path.startswith("/Game/")
            or ".." in destination_path.replace("\\", "/").split("/")
        ):
            raise RuntimeError(
                "Invalid Unreal package destination: {}".format(
                    destination_path
                )
            )

        # Configure one import task for each FBX source file.
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", filename)
        task.set_editor_property("destination_path", destination_path)
        task.set_editor_property("automated", True)
        task.set_editor_property("save", True)
        task.set_editor_property("replace_existing", False)
        task.set_editor_property("replace_existing_settings", False)
        task.set_editor_property(
            "options",
            _configure_fbx_options(unreal, import_type),
        )

        tasks.append(task)

    # Execute the import through Unreal's AssetTools API.
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_tools.import_asset_tasks(tasks)

    imported_object_paths = []

    # Collect the actual Unreal asset paths created by the Editor.
    for task in tasks:
        task_paths = task.get_editor_property(
            "imported_object_paths"
        )

        if not task_paths:
            raise RuntimeError(
                "Unreal did not create an asset for FBX file: {}".format(
                    task.get_editor_property("filename")
                )
            )

        imported_object_paths.extend(
            str(asset_path)
            for asset_path in task_paths
        )

    if not imported_object_paths:
        raise RuntimeError(
            "Unreal completed the import operation without creating assets."
        )

    return imported_object_paths


def main():
    """Read the request, execute the import, and write a structured result."""

    request_path = os.environ.get("AGC_UNREAL_IMPORT_REQUEST")
    response_path = os.environ.get("AGC_UNREAL_IMPORT_RESPONSE")

    if not request_path or not response_path:
        raise RuntimeError(
            "Unreal import request/response environment variables are missing."
        )

    response = {
        "schemaVersion": "1.0",
        "status": "Failed",
        "engineVersion": None,
        "importedObjectPaths": [],
        "messages": [],
        "error": "",
    }

    try:
        # Import Unreal only inside the Editor's embedded Python runtime.
        import unreal

        with open(request_path, "r", encoding="utf-8") as request_file:
            request_data = json.load(request_file)

        if not isinstance(request_data, dict):
            raise RuntimeError(
                "Unreal import request must be a JSON object."
            )

        if request_data.get("schemaVersion") != "1.0":
            raise RuntimeError(
                "Unsupported Unreal import request schema."
            )

        # Detect and validate the actual Editor version before importing.
        engine_version, major, minor = _get_engine_version(unreal)
        response["engineVersion"] = engine_version

        requested_version = request_data.get("requestedEngineVersion", "Auto")

        if requested_version != "Auto":
            match = re.match(
                r"^(\d+)\.(\d+)$",
                requested_version,
            )

            if not match:
                raise RuntimeError(
                    "Invalid requested Unreal Engine version."
                )

            if (
                int(match.group(1)) != major
                or int(match.group(2)) != minor
            ):
                raise RuntimeError(
                    "Requested Unreal version {} does not match "
                    "running Editor version {}.".format(
                        requested_version,
                        engine_version,
                    )
                )

        imported_paths = _run_import(unreal, request_data)

        response["status"] = "Completed"
        response["importedObjectPaths"] = imported_paths
        response["messages"] = [
            "Unreal Editor imported and saved {} asset(s).".format(
                len(imported_paths)
            )
        ]

    except Exception as exc:
        response["status"] = "Failed"
        response["error"] = "{}\n{}".format(
            exc,
            traceback.format_exc(),
        )

    # Always attempt to return a structured response to the pipeline.
    _write_response(response_path, response)


if __name__ == "__main__":
    main()
