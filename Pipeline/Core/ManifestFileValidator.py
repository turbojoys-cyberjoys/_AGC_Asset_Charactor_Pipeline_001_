
"""Physical file validation for character manifests."""

from pathlib import Path, PurePosixPath, PureWindowsPath


def validate_manifest_files(manifest, asset_root):
    """Validate that registered files exist inside the asset directory.

    Args:
        manifest: Loaded manifest dictionary.
        asset_root: Character asset root directory.

    Returns:
        list[str]: File validation errors.
    """

    errors = []

    if not isinstance(manifest, dict):
        return ["Manifest root must be a JSON object."]

    root = Path(asset_root).resolve()

    if not root.is_dir():
        return [
            f"Asset root directory does not exist: '{asset_root}'."
        ]

    files = manifest.get("files", [])

    if not isinstance(files, list):
        return errors

    for index, file_record in enumerate(files):
        location = f"files[{index}]"

        if not isinstance(file_record, dict):
            continue

        file_id = file_record.get("fileId", f"index {index}")
        relative_path = file_record.get("path")

        if not isinstance(relative_path, str) or not relative_path.strip():
            continue

        # Check both path conventions so Windows absolute paths and
        # traversal components are also detected consistently.
        windows_path = PureWindowsPath(relative_path)
        posix_path = PurePosixPath(relative_path)

        if windows_path.drive or windows_path.root or posix_path.is_absolute():
            errors.append(
                f"{location}.path for fileId '{file_id}' "
                "must be a relative path."
            )
            continue

        if ".." in windows_path.parts or ".." in posix_path.parts:
            errors.append(
                f"{location}.path for fileId '{file_id}' "
                "must not contain '..' traversal components."
            )
            continue

        candidate = (root / relative_path).resolve()

        # Resolve symbolic links before checking containment.
        try:
            candidate.relative_to(root)
        except ValueError:
            errors.append(
                f"{location}.path for fileId '{file_id}' "
                "resolves outside the asset root."
            )
            continue

        if not candidate.exists():
            errors.append(
                f"{location}.path for fileId '{file_id}' "
                f"does not exist: '{relative_path}'."
            )
            continue

        if not candidate.is_file():
            errors.append(
                f"{location}.path for fileId '{file_id}' "
                f"is not a file: '{relative_path}'."
            )

    return errors
