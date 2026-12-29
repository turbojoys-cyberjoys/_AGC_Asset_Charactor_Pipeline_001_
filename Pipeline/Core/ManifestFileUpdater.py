
"""
Manifest File Updater

Updates existing records in a character manifest's central file registry.
File IDs are immutable and physical file validation remains the
responsibility of ManifestFileValidator.
"""

import copy


def update_manifest_file(manifest, file_id, updates):
    """
    Apply partial updates to a registered file record.

    Args:
        manifest: Character manifest dictionary.
        file_id: ID of the file record to update.
        updates: Dictionary containing fields to update.

    Returns:
        An independent copy of the updated file record.
    """

    # Validate the requested file identifier.
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("file_id must be a non-empty string.")

    # Validate the update payload before accessing the registry.
    if not isinstance(updates, dict):
        raise TypeError("updates must be a dictionary.")

    if not updates:
        raise ValueError("updates must not be empty.")

    # Prevent callers from changing the stable registry identifier.
    if "fileId" in updates:
        raise ValueError("File ID cannot be changed.")

    # Validate the manifest root.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Retrieve and validate the central file registry.
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ValueError("Manifest files must be a list.")

    # Locate the target record without modifying the registry.
    target_index = None

    for index, file_record in enumerate(files):
        if not isinstance(file_record, dict):
            raise ValueError(
                "Manifest file registry contains an invalid record."
            )

        if file_record.get("fileId") == file_id:
            target_index = index
            break

    # Reject updates for records that are not registered.
    if target_index is None:
        raise ValueError(
            "File ID is not registered: {}".format(file_id)
        )

    # Build the updated record separately so failed validation
    # cannot leave the manifest partially modified.
    updated_record = copy.deepcopy(files[target_index])
    updated_record.update(copy.deepcopy(updates))

    # Validate the required fields after applying the partial updates.
    required_fields = ("fileId", "role", "path", "format")

    for field in required_fields:
        value = updated_record.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "File record field '{}' must be a non-empty string.".format(
                    field
                )
            )

    # Commit the update only after all validation has succeeded.
    files[target_index] = updated_record

    # Return a separate copy to protect the internal registry.
    return copy.deepcopy(updated_record)
