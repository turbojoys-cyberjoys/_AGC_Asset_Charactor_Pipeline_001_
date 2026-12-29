
"""
Manifest File Manager

Manages file records in a character manifest's central file registry.
Physical file validation is handled by ManifestFileValidator.
"""

import copy


def _get_file_registry(manifest):
    """Retrieve and validate the manifest file registry."""

    # Validate the manifest root before accessing its contents.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Ensure the central file registry exists and has the expected type.
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ValueError("Manifest files must be a list.")

    return files


def _validate_file_record(file_record):
    """Validate the required fields of a file record."""

    # Ensure the incoming record has the expected structure.
    if not isinstance(file_record, dict):
        raise TypeError("File record must be a dictionary.")

    # Validate the required file identity and metadata fields.
    required_fields = ("fileId", "role", "path", "format")

    for field in required_fields:
        value = file_record.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "File record field '{}' must be a non-empty string.".format(
                    field
                )
            )


def register_manifest_file(manifest, file_record):
    """
    Register a new file record in the manifest.

    The supplied record is copied before insertion.
    Returns a separate copy of the registered record.
    """

    # Validate the file record before changing the manifest.
    _validate_file_record(file_record)

    # Retrieve the existing registry.
    files = _get_file_registry(manifest)

    # Prevent duplicate file identifiers.
    file_id = file_record["fileId"]

    for existing_file in files:
        if not isinstance(existing_file, dict):
            raise ValueError(
                "Manifest file registry contains an invalid record."
            )

        if existing_file.get("fileId") == file_id:
            raise ValueError(
                "File ID is already registered: {}".format(file_id)
            )

    # Store an independent copy so external changes cannot affect the registry.
    registered_record = copy.deepcopy(file_record)
    files.append(registered_record)

    # Return a separate copy to protect the stored record from caller changes.
    return copy.deepcopy(registered_record)


def get_manifest_file(manifest, file_id):
    """
    Retrieve a file record by its file ID.

    Returns None when the requested ID is not registered.
    """

    # Validate the requested identifier.
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("file_id must be a non-empty string.")

    # Retrieve the registry before searching.
    files = _get_file_registry(manifest)

    # Return a copy of the matching record.
    for file_record in files:
        if not isinstance(file_record, dict):
            raise ValueError(
                "Manifest file registry contains an invalid record."
            )

        if file_record.get("fileId") == file_id:
            return copy.deepcopy(file_record)

    return None


def list_manifest_files(manifest, role=None):
    """
    Return registered file records.

    When role is supplied, only records matching that role are returned.
    The returned records are independent copies.
    """

    # Validate the optional role filter.
    if role is not None:
        if not isinstance(role, str) or not role.strip():
            raise ValueError("role must be a non-empty string.")

    # Retrieve the registry.
    files = _get_file_registry(manifest)

    # Build a separate result collection.
    result = []

    for file_record in files:
        if not isinstance(file_record, dict):
            raise ValueError(
                "Manifest file registry contains an invalid record."
            )

        # Apply the role filter when one was requested.
        if role is not None and file_record.get("role") != role:
            continue

        result.append(copy.deepcopy(file_record))

    return result
