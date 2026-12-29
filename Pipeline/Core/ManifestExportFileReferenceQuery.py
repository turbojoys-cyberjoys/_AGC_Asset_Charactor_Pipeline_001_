
def find_manifest_export_file_references(manifest, file_id):
    # Validate the requested file identifier.
    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("file_id must be a non-empty string.")

    # Validate the manifest root before accessing export history.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Ensure the export history uses the expected list structure.
    exports = manifest.get("exports")

    if not isinstance(exports, list):
        raise ValueError("Manifest exports must be a list.")

    references = []

    for export_index, export_record in enumerate(exports):
        # Validate each historical export record before inspecting outputs.
        if not isinstance(export_record, dict):
            raise ValueError(
                "Export record at index {} must be a dictionary.".format(
                    export_index
                )
            )

        export_id = export_record.get("exportId")

        if not isinstance(export_id, str) or not export_id.strip():
            raise ValueError(
                "Export record at index {} requires a valid exportId.".format(
                    export_index
                )
            )

        files = export_record.get("files")

        if not isinstance(files, list):
            raise ValueError(
                "Export '{}' files must be a list.".format(export_id)
            )

        # Inspect each output record for the requested file identifier.
        for file_index, file_record in enumerate(files):
            if not isinstance(file_record, dict):
                raise ValueError(
                    "Export '{}' file at index {} must be a dictionary.".format(
                        export_id,
                        file_index
                    )
                )

            if file_record.get("fileId") == file_id:
                references.append({
                    "section": "exports.files",
                    "recordId": export_id,
                    "field": "files[{}].fileId".format(file_index),
                })

    return references
