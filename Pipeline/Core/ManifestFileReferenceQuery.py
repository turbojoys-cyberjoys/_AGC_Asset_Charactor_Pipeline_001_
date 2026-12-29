
"""
Manifest File Reference Query

Finds references to a registered file throughout a character manifest.
This module is read-only and does not modify the supplied manifest.
"""


def _validate_manifest(manifest):
    """Validate the manifest root."""

    # Ensure the caller supplies a manifest dictionary.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")


def _scan_record_field(
    references,
    records,
    section_name,
    record_id_field,
    reference_field,
    file_id,
):
    """Find references stored in a single record field."""

    # Ignore optional sections that are not present.
    if records is None:
        return

    # Validate the collection before iterating over its records.
    if not isinstance(records, list):
        raise ValueError(
            "Manifest section '{}' must be a list.".format(section_name)
        )

    # Inspect each record for the requested file reference.
    for record in records:
        if not isinstance(record, dict):
            raise ValueError(
                "Manifest section '{}' contains an invalid record.".format(
                    section_name
                )
            )

        if record.get(reference_field) == file_id:
            references.append({
                "section": section_name,
                "recordId": record.get(record_id_field),
                "field": reference_field,
            })


def _scan_record_id_list(
    references,
    records,
    section_name,
    record_id_field,
    reference_field,
    file_id,
):
    """Find references stored in a list of file IDs within each record."""

    # Ignore optional sections that are not present.
    if records is None:
        return

    # Validate the history collection before inspecting its entries.
    if not isinstance(records, list):
        raise ValueError(
            "Manifest section '{}' must be a list.".format(section_name)
        )

    # Inspect each record's file ID collection.
    for record in records:
        if not isinstance(record, dict):
            raise ValueError(
                "Manifest section '{}' contains an invalid record.".format(
                    section_name
                )
            )

        file_ids = record.get(reference_field, [])

        # Treat an omitted optional reference list as having no references.
        if not isinstance(file_ids, list):
            raise ValueError(
                "Field '{}.{}' must be a list.".format(
                    section_name,
                    reference_field,
                )
            )

        # Report every matching reference occurrence.
        for referenced_file_id in file_ids:
            if referenced_file_id == file_id:
                references.append({
                    "section": section_name,
                    "recordId": record.get(record_id_field),
                    "field": reference_field,
                })


def find_manifest_file_references(manifest, file_id):
    """
    Find all known manifest references to a file ID.

    Returns:
        A list of reference locations. An empty list means that no
        references were found in the supported manifest sections.
    """

    # Validate the manifest and requested file identifier.
    _validate_manifest(manifest)

    if not isinstance(file_id, str) or not file_id.strip():
        raise ValueError("file_id must be a non-empty string.")

    references = []

    # Inspect geometry mesh source-file references.
    geometry = manifest.get("geometry", {})
    if geometry is not None:
        if not isinstance(geometry, dict):
            raise ValueError("Manifest geometry must be a dictionary.")

        _scan_record_field(
            references,
            geometry.get("meshes"),
            "geometry.meshes",
            "meshId",
            "sourceFileId",
            file_id,
        )

    # Inspect rig skeleton source-file references.
    rig = manifest.get("rig", {})
    if rig is not None:
        if not isinstance(rig, dict):
            raise ValueError("Manifest rig must be a dictionary.")

        _scan_record_field(
            references,
            rig.get("skeletons"),
            "rig.skeletons",
            "skeletonId",
            "sourceFileId",
            file_id,
        )

    # Inspect animation source-file references.
    _scan_record_field(
        references,
        manifest.get("animations"),
        "animations",
        "animationId",
        "sourceFileId",
        file_id,
    )

    # Retrieve and validate the production section.
    production = manifest.get("production", {})
    if production is not None:
        if not isinstance(production, dict):
            raise ValueError("Manifest production must be a dictionary.")

        # Inspect generation history reference files.
        _scan_record_id_list(
            references,
            production.get("generationHistory"),
            "production.generationHistory",
            "generationId",
            "referenceFileIds",
            file_id,
        )

        # Inspect generation history output files.
        _scan_record_id_list(
            references,
            production.get("generationHistory"),
            "production.generationHistory",
            "generationId",
            "outputFileIds",
            file_id,
        )

        # Inspect processing history input files.
        _scan_record_id_list(
            references,
            production.get("processingHistory"),
            "production.processingHistory",
            "processingId",
            "inputFileIds",
            file_id,
        )

        # Inspect processing history output files.
        _scan_record_id_list(
            references,
            production.get("processingHistory"),
            "production.processingHistory",
            "processingId",
            "outputFileIds",
            file_id,
        )

        # Inspect validation history target files.
        _scan_record_id_list(
            references,
            production.get("validationHistory"),
            "production.validationHistory",
            "validationId",
            "targetFileIds",
            file_id,
        )

    # Return every discovered reference without modifying the manifest.
    return references
