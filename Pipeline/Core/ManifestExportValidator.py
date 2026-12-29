
import ntpath
import posixpath



def _is_safe_relative_path(path):
    # Reject paths that are not non-empty strings.
    if not isinstance(path, str) or not path.strip():
        return False

    # Check both Windows and POSIX absolute-path conventions.
    if ntpath.isabs(path) or ntpath.splitdrive(path)[0]:
        return False

    normalized_separators = path.replace("\\", "/")

    if posixpath.isabs(normalized_separators):
        return False

    # Reject traversal components before normalizing the path.
    path_parts = normalized_separators.split("/")

    if ".." in path_parts:
        return False

    return True


def validate_manifest_exports(manifest):
    errors = []

    # Validate the manifest root before inspecting export history.
    if not isinstance(manifest, dict):
        return ["Manifest root must be a dictionary."]

    # Let the structural validator handle missing or incorrectly typed sections.
    # This validator only checks records inside a correctly structured list.
    exports = manifest.get("exports")

    if not isinstance(exports, list):
        return []

    # Collect known version identifiers for export cross-reference checks.
    version_ids = set()
    versioning = manifest.get("assetVersioning")

    if isinstance(versioning, dict):
        versions = versioning.get("versions")

        if isinstance(versions, list):
            for version in versions:
                if isinstance(version, dict):
                    version_id = version.get("versionId")

                    if isinstance(version_id, str) and version_id:
                        version_ids.add(version_id)

    # Track export identifiers to detect duplicate history entries.
    seen_export_ids = set()

    for export_index, export_record in enumerate(exports):
        location = "exports[{}]".format(export_index)

        # Validate the export record object.
        if not isinstance(export_record, dict):
            errors.append("{} must be a dictionary.".format(location))
            continue

        # Validate required historical fields.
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
                errors.append(
                    "{}.{} must be a non-empty string.".format(
                        location,
                        field
                    )
                )

        # Validate export identifier uniqueness.
        export_id = export_record.get("exportId")

        if isinstance(export_id, str) and export_id.strip():
            if export_id in seen_export_ids:
                errors.append(
                    "Duplicate exportId '{}'.".format(export_id)
                )
            else:
                seen_export_ids.add(export_id)

        # Validate the exported version reference when the field is present.
        version_id = export_record.get("versionId")

        if isinstance(version_id, str) and version_id.strip():
            if version_id not in version_ids:
                errors.append(
                    "{} references unknown versionId '{}'.".format(
                        location,
                        version_id
                    )
                )

        # Validate the output collection.
        files = export_record.get("files")

        if not isinstance(files, list):
            errors.append("{}.files must be a list.".format(location))
            continue

        seen_file_ids = set()

        for file_index, file_record in enumerate(files):
            file_location = "{}.files[{}]".format(
                location,
                file_index
            )

            # Validate each exported output record.
            if not isinstance(file_record, dict):
                errors.append(
                    "{} must be a dictionary.".format(file_location)
                )
                continue

            file_id = file_record.get("fileId")
            path = file_record.get("path")

            if not isinstance(file_id, str) or not file_id.strip():
                errors.append(
                    "{}.fileId must be a non-empty string.".format(
                        file_location
                    )
                )
            else:
                # Prevent duplicate file references within one export.
                if file_id in seen_file_ids:
                    errors.append(
                        "{} contains duplicate fileId '{}'.".format(
                            location,
                            file_id
                        )
                    )

                seen_file_ids.add(file_id)

            # Ensure historical output paths remain relative and contained.
            if not isinstance(path, str) or not path.strip():
                errors.append(
                    "{}.path must be a non-empty string.".format(
                        file_location
                    )
                )
            elif not _is_safe_relative_path(path):
                errors.append(
                    "{}.path must be a safe relative path.".format(
                        file_location
                    )
                )

    return errors
