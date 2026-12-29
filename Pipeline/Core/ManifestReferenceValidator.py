
"""Cross-section reference validation for character manifests."""


def validate_manifest_references(manifest):
    """Validate references between registered manifest assets.

    This layer checks whether referenced IDs exist. Structural validation
    remains responsible for required fields and basic field types.

    Returns:
        list[str]: Reference errors. An empty list means no errors.
    """

    errors = []

    if not isinstance(manifest, dict):
        return ["Manifest root must be a JSON object."]

    files = manifest.get("files", [])
    geometry = manifest.get("geometry", {})
    rig = manifest.get("rig", {})
    animations = manifest.get("animations", [])

    if not isinstance(files, list):
        return errors

    if not isinstance(geometry, dict):
        geometry = {}

    if not isinstance(rig, dict):
        rig = {}

    if not isinstance(animations, list):
        animations = []

    meshes = geometry.get("meshes", [])
    skeletons = rig.get("skeletons", [])
    mesh_bindings = rig.get("meshBindings", [])

    if not isinstance(meshes, list):
        meshes = []

    if not isinstance(skeletons, list):
        skeletons = []

    if not isinstance(mesh_bindings, list):
        mesh_bindings = []

    # Build registries of IDs defined in the manifest.
    file_ids = _collect_ids(files, "fileId", "files", errors)
    mesh_ids = _collect_ids(
        meshes, "meshId", "geometry.meshes", errors
    )
    skeleton_ids = _collect_ids(
        skeletons, "skeletonId", "rig.skeletons", errors
    )

    # Geometry meshes must reference registered source files.
    _validate_references(
        meshes,
        "sourceFileId",
        file_ids,
        "geometry.meshes",
        errors,
    )

    # Skeletons must reference registered source files.
    _validate_references(
        skeletons,
        "sourceFileId",
        file_ids,
        "rig.skeletons",
        errors,
    )

    # Mesh bindings must reference existing meshes and skeletons.
    _validate_references(
        mesh_bindings,
        "meshId",
        mesh_ids,
        "rig.meshBindings",
        errors,
    )

    _validate_references(
        mesh_bindings,
        "skeletonId",
        skeleton_ids,
        "rig.meshBindings",
        errors,
    )

    # Animation clips must reference existing source files
    # and skeleton definitions.
    _validate_references(
        animations,
        "sourceFileId",
        file_ids,
        "animations",
        errors,
    )

    _validate_references(
        animations,
        "skeletonId",
        skeleton_ids,
        "animations",
        errors,
    )

    return errors


def _collect_ids(records, id_field, section_name, errors):
    """Collect registered IDs and report duplicates."""

    registered_ids = set()

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue

        value = record.get(id_field)

        if not isinstance(value, str) or not value.strip():
            continue

        if value in registered_ids:
            errors.append(
                f"Duplicate {id_field} '{value}' in {section_name}."
            )

        registered_ids.add(value)

    return registered_ids


def _validate_references(
    records,
    reference_field,
    registered_ids,
    section_name,
    errors,
):
    """Check that present references point to registered IDs."""

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue

        # Missing references are handled by structural validation.
        if reference_field not in record:
            continue

        value = record[reference_field]
        location = f"{section_name}[{index}].{reference_field}"

        if not isinstance(value, str) or not value.strip():
            errors.append(
                f"{location} must be a non-empty string."
            )
            continue

        if value not in registered_ids:
            errors.append(
                f"{location} references unknown ID '{value}'."
            )
