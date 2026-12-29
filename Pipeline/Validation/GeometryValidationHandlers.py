
"""Built-in validation handlers for geometry assets."""

from Pipeline.Validation.ValidationRuleResult import (
    ValidationRuleResult,
)


def _create_result(rule, status, message):
    """Create a result using the configured rule identity and severity."""

    return ValidationRuleResult(
        rule_id=rule.rule_id,
        severity=rule.severity,
        status=status,
        message=message,
    )


def validate_mesh_statistics(request, rule, context):
    """
    Validate mesh statistics supplied by a geometry data provider.

    Expected context:
        {
            "geometry": {
                "meshStatistics": [
                    {
                        "meshId": str,
                        "vertexCount": int,
                        "triangleCount": int
                    }
                ]
            }
        }
    """

    # Skip this rule when no runtime context was supplied.
    if context is None:
        return _create_result(
            rule,
            "skipped",
            "No geometry validation context was supplied.",
        )

    # Validate the runtime context root.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Geometry validation context must be a dictionary.",
        )

    # Skip when the context does not contain geometry data.
    geometry = context.get("geometry")

    if geometry is None:
        return _create_result(
            rule,
            "skipped",
            "No geometry data was supplied for validation.",
        )

    # Validate the geometry context section.
    if not isinstance(geometry, dict):
        return _create_result(
            rule,
            "failed",
            "Geometry validation context must contain a dictionary "
            "under 'geometry'.",
        )

    # Require the provider to supply the mesh statistics collection.
    if "meshStatistics" not in geometry:
        return _create_result(
            rule,
            "failed",
            "Geometry context is missing 'meshStatistics'.",
        )

    mesh_statistics = geometry["meshStatistics"]

    if not isinstance(mesh_statistics, list):
        return _create_result(
            rule,
            "failed",
            "'meshStatistics' must be a list.",
        )

    # Skip the rule when the provider reports no meshes.
    if not mesh_statistics:
        return _create_result(
            rule,
            "skipped",
            "No mesh statistics were available.",
        )

    errors = []
    seen_mesh_ids = set()

    # Validate each mesh statistics record independently.
    for index, mesh_record in enumerate(mesh_statistics):
        location = "meshStatistics[{}]".format(index)

        # Each statistics entry must be an object.
        if not isinstance(mesh_record, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # Validate the mesh identifier.
        mesh_id = mesh_record.get("meshId")

        if not isinstance(mesh_id, str) or not mesh_id.strip():
            errors.append(
                "{}.meshId must be a non-empty string.".format(location)
            )
        else:
            normalized_mesh_id = mesh_id.strip()

            # Prevent ambiguous statistics for the same mesh.
            if normalized_mesh_id in seen_mesh_ids:
                errors.append(
                    "{} contains duplicate meshId '{}'.".format(
                        location,
                        normalized_mesh_id,
                    )
                )
            else:
                seen_mesh_ids.add(normalized_mesh_id)

        # Validate both geometry count fields.
        for field in ("vertexCount", "triangleCount"):
            if field not in mesh_record:
                errors.append(
                    "{}.{} is required.".format(location, field)
                )
                continue

            value = mesh_record[field]

            # Booleans are integers in Python, but are not valid counts.
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append(
                    "{}.{} must be an integer.".format(
                        location,
                        field,
                    )
                )
                continue

            # Geometry counts cannot be negative.
            if value < 0:
                errors.append(
                    "{}.{} must not be negative.".format(
                        location,
                        field,
                    )
                )

    # Return a failed result containing all discovered problems.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Mesh statistics validation failed: "
            + " ".join(errors),
        )

    # Report success only after every mesh record has passed.
    return _create_result(
        rule,
        "passed",
        "Validated statistics for {} mesh record(s).".format(
            len(mesh_statistics),
        ),
    )


def _get_mesh_registry(manifest):
    """Retrieve the mesh registry without modifying the manifest."""

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise ValueError("Validation context manifest must be a dictionary.")

    # Validate the geometry section.
    geometry = manifest.get("geometry")

    if not isinstance(geometry, dict):
        raise ValueError("Manifest geometry must be a dictionary.")

    # Validate the mesh registry.
    meshes = geometry.get("meshes")

    if not isinstance(meshes, list):
        raise ValueError("Manifest geometry.meshes must be a list.")

    return meshes


def _validate_mesh_record_identity(meshes, source_name):
    """Build an identifier lookup and reject malformed or duplicate IDs."""

    mesh_lookup = {}

    # Validate every mesh record before comparing the two data sources.
    for index, mesh_record in enumerate(meshes):
        location = "{}[{}]".format(source_name, index)

        if not isinstance(mesh_record, dict):
            raise ValueError(
                "{} must be a dictionary.".format(location)
            )

        mesh_id = mesh_record.get("meshId")

        if not isinstance(mesh_id, str) or not mesh_id.strip():
            raise ValueError(
                "{}.meshId must be a non-empty string.".format(location)
            )

        mesh_id = mesh_id.strip()

        # Duplicate IDs make the relationship ambiguous.
        if mesh_id in mesh_lookup:
            raise ValueError(
                "{} contains duplicate meshId '{}'.".format(
                    source_name,
                    mesh_id,
                )
            )

        mesh_lookup[mesh_id] = mesh_record

    return mesh_lookup


def validate_mesh_manifest_consistency(request, rule, context):
    """
    Compare runtime mesh statistics with the manifest mesh registry.

    Expected context:
        {
            "manifest": character_manifest,
            "geometry": {
                "meshStatistics": [...]
            }
        }

    Manifest vertexCount and triangleCount fields are optional.
    When present, their values must match the runtime statistics.
    """

    # A manifest and runtime geometry data are both required.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Geometry consistency context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Geometry consistency context is missing 'manifest'.",
        )

    if "geometry" not in context:
        return _create_result(
            rule,
            "failed",
            "Geometry consistency context is missing 'geometry'.",
        )

    # Validate the runtime geometry section.
    geometry_context = context["geometry"]

    if not isinstance(geometry_context, dict):
        return _create_result(
            rule,
            "failed",
            "Runtime geometry context must be a dictionary.",
        )

    statistics = geometry_context.get("meshStatistics")

    if not isinstance(statistics, list):
        return _create_result(
            rule,
            "failed",
            "Runtime geometry meshStatistics must be a list.",
        )

    # Retrieve the manifest's logical mesh registry.
    try:
        manifest_meshes = _get_mesh_registry(context["manifest"])

        # Build unique ID lookups for both data sources.
        manifest_lookup = _validate_mesh_record_identity(
            manifest_meshes,
            "manifest.geometry.meshes",
        )

        statistics_lookup = _validate_mesh_record_identity(
            statistics,
            "geometry.meshStatistics",
        )

    except (TypeError, ValueError) as error:
        return _create_result(
            rule,
            "failed",
            "Invalid geometry registry: {}".format(error),
        )

    # An empty registry contains no mesh relationships to compare.
    if not manifest_lookup and not statistics_lookup:
        return _create_result(
            rule,
            "skipped",
            "No manifest meshes or runtime mesh statistics were available.",
        )

    errors = []

    # Ensure every registered manifest mesh has runtime statistics.
    for mesh_id in manifest_lookup:
        if mesh_id not in statistics_lookup:
            errors.append(
                "Manifest mesh '{}' has no runtime statistics.".format(
                    mesh_id
                )
            )

    # Ensure runtime statistics do not refer to unregistered meshes.
    for mesh_id in statistics_lookup:
        if mesh_id not in manifest_lookup:
            errors.append(
                "Runtime statistics reference unregistered mesh '{}'.".format(
                    mesh_id
                )
            )

    # Compare optional manifest counts against the runtime values.
    for mesh_id in manifest_lookup:
        if mesh_id not in statistics_lookup:
            continue

        manifest_record = manifest_lookup[mesh_id]
        statistics_record = statistics_lookup[mesh_id]

        for field in ("vertexCount", "triangleCount"):
            # A count absent from the manifest is not compared.
            if field not in manifest_record:
                continue

            manifest_value = manifest_record[field]

            # Reject malformed manifest metadata rather than comparing it.
            if (
                isinstance(manifest_value, bool)
                or not isinstance(manifest_value, int)
                or manifest_value < 0
            ):
                errors.append(
                    "Manifest mesh '{}' has an invalid {} value.".format(
                        mesh_id,
                        field,
                    )
                )
                continue

            runtime_value = statistics_record.get(field)

            # The statistics rule checks this field separately, but this
            # handler remains safe when executed independently.
            if (
                isinstance(runtime_value, bool)
                or not isinstance(runtime_value, int)
                or runtime_value < 0
            ):
                errors.append(
                    "Runtime mesh '{}' has an invalid {} value.".format(
                        mesh_id,
                        field,
                    )
                )
                continue

            # Both sources must agree when manifest metadata is present.
            if manifest_value != runtime_value:
                errors.append(
                    "Mesh '{}' {} mismatch: manifest={}, runtime={}.".format(
                        mesh_id,
                        field,
                        manifest_value,
                        runtime_value,
                    )
                )

    # Return all discovered inconsistencies together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Geometry manifest consistency validation failed: "
            + " ".join(errors),
        )

    # Report success after all mesh identities and available counts match.
    return _create_result(
        rule,
        "passed",
        "Manifest and runtime statistics match for {} mesh record(s).".format(
            len(manifest_lookup),
        ),
    )


def register_geometry_validation_handlers(service):
    """Register the built-in geometry validation handlers."""

    # Validate the service integration point before registration.
    if service is None:
        raise TypeError("Validation service must not be None.")

    register_handler = getattr(service, "register_handler", None)

    if not callable(register_handler):
        raise TypeError(
            "Validation service must provide register_handler()."
        )

    # Register both geometry validation rules.
    register_handler(
        "ValidateMeshStatistics",
        validate_mesh_statistics,
    )

    register_handler(
        "ValidateMeshManifestConsistency",
        validate_mesh_manifest_consistency,
    )
