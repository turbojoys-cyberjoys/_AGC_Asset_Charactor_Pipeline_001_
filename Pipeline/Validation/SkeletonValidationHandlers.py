
"""Built-in validation handlers for skeleton assets."""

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


def _get_skeleton_registry(manifest):
    """Retrieve the skeleton registry from a character manifest."""

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise ValueError("Validation manifest must be a dictionary.")

    # Validate the rig section before accessing skeleton records.
    rig = manifest.get("rig")

    if not isinstance(rig, dict):
        raise ValueError("Manifest rig must be a dictionary.")

    # Require the same registry structure used by skeleton management.
    skeletons = rig.get("skeletons")

    if not isinstance(skeletons, list):
        raise ValueError("Manifest rig.skeletons must be a list.")

    return rig, skeletons


def _build_file_lookup(files):
    """Build a file-ID lookup and reject malformed or duplicate IDs."""

    file_lookup = {}

    # Validate every file record before resolving skeleton references.
    for index, file_record in enumerate(files):
        location = "manifest.files[{}]".format(index)

        if not isinstance(file_record, dict):
            raise ValueError(
                "{} must be a dictionary.".format(location)
            )

        file_id = file_record.get("fileId")

        if not isinstance(file_id, str) or not file_id.strip():
            raise ValueError(
                "{}.fileId must be a non-empty string.".format(location)
            )

        # Duplicate file IDs make source references ambiguous.
        if file_id in file_lookup:
            raise ValueError(
                "Manifest files contains duplicate fileId '{}'.".format(
                    file_id
                )
            )

        file_lookup[file_id] = file_record

    return file_lookup


def _build_skeleton_lookup(skeletons, file_lookup):
    """Validate skeleton records and resolve their source file IDs."""

    skeleton_lookup = {}

    # Validate every skeleton record independently.
    for index, skeleton in enumerate(skeletons):
        location = "manifest.rig.skeletons[{}]".format(index)

        if not isinstance(skeleton, dict):
            raise ValueError(
                "{} must be a dictionary.".format(location)
            )

        # Validate the stable skeleton identifier.
        skeleton_id = skeleton.get("skeletonId")

        if not isinstance(skeleton_id, str) or not skeleton_id.strip():
            raise ValueError(
                "{}.skeletonId must be a non-empty string.".format(
                    location
                )
            )

        # Reject duplicate skeleton IDs before building the lookup.
        if skeleton_id in skeleton_lookup:
            raise ValueError(
                "Manifest rig.skeletons contains duplicate skeletonId "
                "'{}'.".format(skeleton_id)
            )

        # Validate the required descriptive name.
        skeleton_name = skeleton.get("skeletonName")

        if (
            not isinstance(skeleton_name, str)
            or not skeleton_name.strip()
        ):
            raise ValueError(
                "{}.skeletonName must be a non-empty string.".format(
                    location
                )
            )

        # Validate the required skeleton type.
        skeleton_type = skeleton.get("skeletonType")

        if (
            not isinstance(skeleton_type, str)
            or not skeleton_type.strip()
        ):
            raise ValueError(
                "{}.skeletonType must be a non-empty string.".format(
                    location
                )
            )

        # Validate the required source file identifier.
        source_file_id = skeleton.get("sourceFileId")

        if (
            not isinstance(source_file_id, str)
            or not source_file_id.strip()
        ):
            raise ValueError(
                "{}.sourceFileId must be a non-empty string.".format(
                    location
                )
            )

        # Ensure the skeleton source resolves through the central registry.
        if source_file_id not in file_lookup:
            raise ValueError(
                "Skeleton '{}' references unknown source file ID '{}'."
                .format(skeleton_id, source_file_id)
            )

        skeleton_lookup[skeleton_id] = skeleton

    return skeleton_lookup


def _validate_reference_list(
    records,
    section_name,
    record_id_field,
    known_skeleton_ids,
):
    """Validate skeleton references in a manifest record collection."""

    errors = []

    # Validate the collection before inspecting individual references.
    if not isinstance(records, list):
        return [
            "{} must be a list.".format(section_name)
        ]

    # Inspect every record in the collection.
    for index, record in enumerate(records):
        location = "{}[{}]".format(section_name, index)

        if not isinstance(record, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # A record without a skeleton reference is not a skeleton binding.
        if "skeletonId" not in record:
            continue

        skeleton_id = record.get("skeletonId")

        # Reject malformed references before checking registry membership.
        if not isinstance(skeleton_id, str) or not skeleton_id.strip():
            errors.append(
                "{}.skeletonId must be a non-empty string.".format(
                    location
                )
            )
            continue

        # Every declared reference must resolve to a registered skeleton.
        if skeleton_id not in known_skeleton_ids:
            record_id = record.get(record_id_field)

            errors.append(
                "{} references unregistered skeleton '{}' "
                "from record '{}'.".format(
                    location,
                    skeleton_id,
                    record_id,
                )
            )

    return errors


def _validate_version_references(asset_versioning, known_skeleton_ids):
    """Validate skeleton references stored in version snapshots."""

    errors = []

    # Versioning is optional for manifests that have not entered versioning.
    if asset_versioning is None:
        return errors

    if not isinstance(asset_versioning, dict):
        return ["Manifest assetVersioning must be a dictionary."]

    versions = asset_versioning.get("versions", [])

    if not isinstance(versions, list):
        return ["Manifest assetVersioning.versions must be a list."]

    # Inspect each historical version snapshot.
    for index, version in enumerate(versions):
        location = "assetVersioning.versions[{}]".format(index)

        if not isinstance(version, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            errors.append(
                "{}.snapshot must be a dictionary.".format(location)
            )
            continue

        skeleton_ids = snapshot.get("skeletonIds", [])

        if not isinstance(skeleton_ids, list):
            errors.append(
                "{}.snapshot.skeletonIds must be a list.".format(
                    location
                )
            )
            continue

        # Every snapshot skeleton ID must resolve to a registered skeleton.
        for skeleton_index, skeleton_id in enumerate(skeleton_ids):
            reference_location = (
                "{}.snapshot.skeletonIds[{}]".format(
                    location,
                    skeleton_index,
                )
            )

            if (
                not isinstance(skeleton_id, str)
                or not skeleton_id.strip()
            ):
                errors.append(
                    "{} must be a non-empty string.".format(
                        reference_location
                    )
                )
                continue

            if skeleton_id not in known_skeleton_ids:
                errors.append(
                    "{} references unregistered skeleton '{}'."
                    .format(reference_location, skeleton_id)
                )

    return errors


def validate_skeleton_manifest_consistency(request, rule, context):
    """
    Validate skeleton records and their manifest relationships.

    Expected context:
        {
            "manifest": character_manifest
        }

    This handler validates manifest-level relationships only.
    It does not inspect physical skeleton files or bone hierarchies.
    """

    # Require the manifest context used by other consistency handlers.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Skeleton validation context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Skeleton validation context is missing 'manifest'.",
        )

    manifest = context["manifest"]

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        return _create_result(
            rule,
            "failed",
            "Skeleton validation manifest must be a dictionary.",
        )

    # A character that has not entered rigging has no skeletons to validate.
    if "rig" not in manifest:
        return _create_result(
            rule,
            "skipped",
            "Manifest has no rig section; skeleton validation was skipped.",
        )

    # Retrieve the skeleton registry using the established manifest shape.
    try:
        rig, skeletons = _get_skeleton_registry(manifest)
    except (TypeError, ValueError) as error:
        return _create_result(
            rule,
            "failed",
            "Invalid skeleton registry: {}".format(error),
        )

    errors = []

    # Build the skeleton lookup and validate required skeleton fields.
    try:
        if skeletons:
            files = manifest.get("files")

            if not isinstance(files, list):
                raise ValueError(
                    "Manifest files must be a list when skeletons exist."
                )

            file_lookup = _build_file_lookup(files)
        else:
            file_lookup = {}

        skeleton_lookup = _build_skeleton_lookup(
            skeletons,
            file_lookup,
        )
    except (TypeError, ValueError) as error:
        return _create_result(
            rule,
            "failed",
            "Skeleton manifest validation failed: {}".format(error),
        )

    known_skeleton_ids = set(skeleton_lookup.keys())

    # Validate current rig mesh bindings.
    mesh_bindings = rig.get("meshBindings", [])

    errors.extend(
        _validate_reference_list(
            mesh_bindings,
            "manifest.rig.meshBindings",
            "meshId",
            known_skeleton_ids,
        )
    )

    # Validate animation skeleton references.
    animations = manifest.get("animations", [])

    errors.extend(
        _validate_reference_list(
            animations,
            "manifest.animations",
            "animationId",
            known_skeleton_ids,
        )
    )

    # Validate historical skeleton references in version snapshots.
    errors.extend(
        _validate_version_references(
            manifest.get("assetVersioning", {}),
            known_skeleton_ids,
        )
    )

    # Return all discovered relationship errors together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Skeleton manifest consistency validation failed: "
            + " ".join(errors),
        )

    # An empty registry with no references has nothing to validate.
    if not skeleton_lookup:
        return _create_result(
            rule,
            "skipped",
            "No skeleton records or skeleton references were available.",
        )

    # Report success only after all records and references have passed.
    return _create_result(
        rule,
        "passed",
        "Validated {} skeleton record(s) and their manifest references."
        .format(len(skeleton_lookup)),
    )


def register_skeleton_validation_handlers(service):
    """Register the built-in skeleton validation handler."""

    # Validate the service integration point before registration.
    if service is None:
        raise TypeError("Validation service must not be None.")

    register_handler = getattr(service, "register_handler", None)

    if not callable(register_handler):
        raise TypeError(
            "Validation service must provide register_handler()."
        )

    # Register the skeleton manifest consistency rule.
    register_handler(
        "ValidateSkeletonManifestConsistency",
        validate_skeleton_manifest_consistency,
    )
