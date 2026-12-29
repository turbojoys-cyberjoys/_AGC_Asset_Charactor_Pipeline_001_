
"""
Manifest File Unregister

Removes an unreferenced file record from the manifest's central registry.
This module does not delete physical files from disk.
"""

import copy

from ManifestFileReferenceQuery import find_manifest_file_references


def unregister_manifest_file(manifest, file_id):
    """
    Remove an unreferenced file record from the manifest registry.

    Args:
        manifest: Character manifest dictionary.
        file_id: ID of the file record to unregister.

    Returns:
        An independent copy of the removed file record.

    Raises:
        TypeError: If the manifest root is not a dictionary.
        ValueError: If the ID is invalid, missing, duplicated, or referenced.
    """

    # Validate the requested file identifier.
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("file_id must be a non-empty string.")

    # Validate the manifest root before accessing its registry.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Retrieve and validate the central file registry.
    files = manifest.get("files")
    if not isinstance(files, list):
        raise ValueError("Manifest files must be a list.")

    # Locate the requested record and reject malformed registry entries.
    target_index = None

    for index, file_record in enumerate(files):
        if not isinstance(file_record, dict):
            raise ValueError(
                "Manifest file registry contains an invalid record."
            )

        if file_record.get("fileId") == file_id:
            if target_index is not None:
                raise ValueError(
                    "File ID is registered more than once: {}".format(
                        file_id
                    )
                )

            target_index = index

    # Reject IDs that are not present in the registry.
    if target_index is None:
        raise ValueError(
            "File ID is not registered: {}".format(file_id)
        )

    # Check known manifest references before changing the registry.
    references = find_manifest_file_references(manifest, file_id)

    if references:
        locations = [
            "{}.{} ({})".format(
                reference["section"],
                reference["field"],
                reference.get("recordId") or "unknown record",
            )
            for reference in references
        ]

        raise ValueError(
            "Cannot unregister file '{}': it is still referenced by: {}"
            .format(file_id, ", ".join(locations))
        )

    # Preserve an independent copy of the record being removed.
    removed_record = copy.deepcopy(files[target_index])

    # Remove the registry entry only after all checks have succeeded.
    del files[target_index]

    # Return the removed record without exposing internal references.
    return removed_record
