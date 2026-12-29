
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


def find_manifest_exports(
    manifest,
    engine=None,
    status=None,
    version_id=None
):
    # Validate optional query filters.
    filters = {
        "engine": engine,
        "status": status,
        "versionId": version_id,
    }

    for field, value in filters.items():
        if value is not None:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    "{} filter must be a non-empty string.".format(field)
                )

    # Validate the manifest export collection.
    exports = _get_export_registry(manifest)

    # Apply all supplied filters while preserving historical order.
    results = []

    for record in exports:
        if not isinstance(record, dict):
            raise ValueError("Export history contains an invalid record.")

        if engine is not None and record.get("engine") != engine:
            continue

        if status is not None and record.get("status") != status:
            continue

        if version_id is not None:
            if record.get("versionId") != version_id:
                continue

        results.append(copy.deepcopy(record))

    return results
