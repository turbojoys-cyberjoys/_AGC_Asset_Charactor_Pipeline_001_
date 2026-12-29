
import copy


def _get_export_registry(manifest):
    # Validate the manifest root before accessing its export history.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Ensure the export history uses the expected list structure.
    exports = manifest.get("exports")
    if not isinstance(exports, list):
        raise ValueError("Manifest exports must be a list.")

    return exports


def _validate_export_record(export_record):
    # Ensure each export record is represented by an object.
    if not isinstance(export_record, dict):
        raise ValueError("Export record must be a dictionary.")

    # Validate the required historical identity and configuration fields.
    required_fields = (
        "exportId",
        "engine",
        "exportProfile",
        "versionId",
        "status",
    )

    for field in required_fields:
        value = export_record.get(field)

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                "Export record requires a non-empty string '{}'.".format(field)
            )

    # Validate the exported output collection.
    files = export_record.get("files")

    if not isinstance(files, list):
        raise ValueError("Export record files must be a list.")

    seen_file_ids = set()

    for index, file_record in enumerate(files):
        # Ensure each output contains both its registry reference and path.
        if not isinstance(file_record, dict):
            raise ValueError(
                "Export file at index {} must be a dictionary.".format(index)
            )

        file_id = file_record.get("fileId")
        path = file_record.get("path")

        if not isinstance(file_id, str) or not file_id.strip():
            raise ValueError(
                "Export file at index {} requires a non-empty fileId.".format(
                    index
                )
            )

        if not isinstance(path, str) or not path.strip():
            raise ValueError(
                "Export file at index {} requires a non-empty path.".format(
                    index
                )
            )

        # Prevent the same registry file from appearing twice in one export.
        if file_id in seen_file_ids:
            raise ValueError(
                "Duplicate fileId '{}' in export record.".format(file_id)
            )

        seen_file_ids.add(file_id)


def register_manifest_export(manifest, export_record):
    # Validate the manifest export collection.
    exports = _get_export_registry(manifest)

    # Validate the new record before modifying the manifest.
    _validate_export_record(export_record)

    # Prevent duplicate export identifiers.
    export_id = export_record["exportId"]

    for existing_record in exports:
        if not isinstance(existing_record, dict):
            raise ValueError(
                "Existing export history contains an invalid record."
            )

        if existing_record.get("exportId") == export_id:
            raise ValueError(
                "Export '{}' is already registered.".format(export_id)
            )

    # Ensure the exported version exists in the manifest history.
    versioning = manifest.get("assetVersioning")

    if not isinstance(versioning, dict):
        raise ValueError("Manifest assetVersioning must be a dictionary.")

    versions = versioning.get("versions")

    if not isinstance(versions, list):
        raise ValueError("Manifest assetVersioning.versions must be a list.")

    version_ids = set()

    for version in versions:
        if isinstance(version, dict):
            version_id = version.get("versionId")

            if isinstance(version_id, str) and version_id:
                version_ids.add(version_id)

    if export_record["versionId"] not in version_ids:
        raise ValueError(
            "Export references unknown version '{}'.".format(
                export_record["versionId"]
            )
        )

    # Store a deep copy so the caller cannot mutate the stored history
    # through the original input object.
    stored_record = copy.deepcopy(export_record)
    exports.append(stored_record)

    # Return another copy to protect the stored historical record.
    return copy.deepcopy(stored_record)


def get_manifest_export(manifest, export_id):
    # Validate the requested export identifier.
    if not isinstance(export_id, str) or not export_id.strip():
        raise ValueError("export_id must be a non-empty string.")

    # Validate the manifest export collection.
    exports = _get_export_registry(manifest)

    # Locate the requested historical record.
    matches = [
        record
        for record in exports
        if isinstance(record, dict)
        and record.get("exportId") == export_id
    ]

    if len(matches) > 1:
        raise ValueError(
            "Duplicate export identifier '{}' found.".format(export_id)
        )

    if not matches:
        return None

    # Return a copy to keep the stored record read-only through this API.
    return copy.deepcopy(matches[0])


def list_manifest_exports(manifest, engine=None):
    # Validate an optional engine filter.
    if engine is not None:
        if not isinstance(engine, str) or not engine.strip():
            raise ValueError("engine must be a non-empty string.")

    # Validate the manifest export collection.
    exports = _get_export_registry(manifest)

    # Filter records without changing their stored order.
    results = []

    for record in exports:
        if not isinstance(record, dict):
            raise ValueError("Export history contains an invalid record.")

        if engine is not None and record.get("engine") != engine:
            continue

        results.append(copy.deepcopy(record))

    return results
