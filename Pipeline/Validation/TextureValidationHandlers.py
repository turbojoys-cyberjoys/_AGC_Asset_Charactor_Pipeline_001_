
"""Built-in validation handlers for texture assets."""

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


def _get_texture_registry(manifest):
    """Retrieve the texture registry from a character manifest."""

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise ValueError("Validation manifest must be a dictionary.")

    # A missing registry is allowed before the texture production stage.
    if "textures" not in manifest:
        return None

    textures = manifest["textures"]

    if not isinstance(textures, list):
        raise ValueError("Manifest textures must be a list.")

    return textures


def _build_texture_lookup(textures):
    """Validate texture identities and build a unique ID lookup."""

    texture_lookup = {}

    # Validate every texture record before resolving external references.
    for index, texture in enumerate(textures):
        location = "manifest.textures[{}]".format(index)

        if not isinstance(texture, dict):
            raise ValueError(
                "{} must be a dictionary.".format(location)
            )

        # Require the stable logical texture identifier.
        texture_id = texture.get("textureId")

        if not isinstance(texture_id, str) or not texture_id.strip():
            raise ValueError(
                "{}.textureId must be a non-empty string.".format(
                    location
                )
            )

        # Reject duplicate texture identities.
        if texture_id in texture_lookup:
            raise ValueError(
                "Manifest textures contains duplicate textureId '{}'."
                .format(texture_id)
            )

        texture_lookup[texture_id] = texture

    return texture_lookup


def _validate_material_texture_references(
    manifest,
    known_texture_ids,
):
    """Validate material texture bindings against the texture registry."""

    errors = []
    references_found = False

    # Materials are optional before material production begins.
    if "materials" not in manifest:
        return errors, references_found

    materials = manifest["materials"]

    if not isinstance(materials, list):
        return [
            "Manifest materials must be a list."
        ], references_found

    seen_material_ids = set()

    # Inspect every material and its channel bindings.
    for index, material in enumerate(materials):
        location = "manifest.materials[{}]".format(index)

        if not isinstance(material, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # Validate the stable material identifier.
        material_id = material.get("materialId")

        if (
            not isinstance(material_id, str)
            or not material_id.strip()
        ):
            errors.append(
                "{}.materialId must be a non-empty string.".format(
                    location
                )
            )
        else:
            # Prevent ambiguous material reference reporting.
            if material_id in seen_material_ids:
                errors.append(
                    "Manifest materials contains duplicate materialId "
                    "'{}'.".format(material_id)
                )
            else:
                seen_material_ids.add(material_id)

        # A material without texture bindings is valid.
        bindings = material.get("textureBindings", {})

        if not isinstance(bindings, dict):
            errors.append(
                "{}.textureBindings must be a dictionary.".format(
                    location
                )
            )
            continue

        # Validate every channel-to-texture relationship.
        for channel, texture_id in bindings.items():
            binding_location = (
                "{}.textureBindings.{}".format(location, channel)
            )

            if not isinstance(channel, str) or not channel.strip():
                errors.append(
                    "{} contains an invalid texture channel name."
                    .format(location)
                )
                continue

            if not isinstance(texture_id, str) or not texture_id.strip():
                errors.append(
                    "{} must reference a non-empty texture ID.".format(
                        binding_location
                    )
                )
                continue

            references_found = True

            # Resolve the binding when the texture registry is available.
            if (
                known_texture_ids is not None
                and texture_id not in known_texture_ids
            ):
                errors.append(
                    "{} references unregistered texture '{}'.".format(
                        binding_location,
                        texture_id,
                    )
                )

    return errors, references_found


def _validate_version_texture_references(
    manifest,
    known_texture_ids,
):
    """Validate texture IDs stored in version snapshots."""

    errors = []
    references_found = False

    # Version history is optional for manifests without versioning.
    if "assetVersioning" not in manifest:
        return errors, references_found

    asset_versioning = manifest["assetVersioning"]

    if not isinstance(asset_versioning, dict):
        return [
            "Manifest assetVersioning must be a dictionary."
        ], references_found

    versions = asset_versioning.get("versions", [])

    if not isinstance(versions, list):
        return [
            "Manifest assetVersioning.versions must be a list."
        ], references_found

    # Inspect every historical version snapshot.
    for index, version in enumerate(versions):
        location = "assetVersioning.versions[{}]".format(index)

        if not isinstance(version, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # Validate the stable version identifier.
        version_id = version.get("versionId")

        if not isinstance(version_id, str) or not version_id.strip():
            errors.append(
                "{}.versionId must be a non-empty string.".format(
                    location
                )
            )

        # Validate the snapshot container.
        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            errors.append(
                "{}.snapshot must be a dictionary.".format(location)
            )
            continue

        texture_ids = snapshot.get("textureIds", [])

        if not isinstance(texture_ids, list):
            errors.append(
                "{}.snapshot.textureIds must be a list.".format(
                    location
                )
            )
            continue

        # Resolve every texture reference in the snapshot.
        for texture_index, texture_id in enumerate(texture_ids):
            reference_location = (
                "{}.snapshot.textureIds[{}]".format(
                    location,
                    texture_index,
                )
            )

            if (
                not isinstance(texture_id, str)
                or not texture_id.strip()
            ):
                errors.append(
                    "{} must be a non-empty string.".format(
                        reference_location
                    )
                )
                continue

            references_found = True

            if (
                known_texture_ids is not None
                and texture_id not in known_texture_ids
            ):
                errors.append(
                    "{} references unregistered texture '{}'."
                    .format(reference_location, texture_id)
                )

    return errors, references_found


def validate_texture_manifest_consistency(request, rule, context):
    """
    Validate texture identities and their manifest relationships.

    Expected context:
        {
            "manifest": character_manifest
        }

    Validates:
        - Unique texture IDs.
        - Material texture bindings.
        - Version snapshot texture references.

    Does not inspect physical texture files.
    """

    # Require the manifest context used by consistency handlers.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Texture validation context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Texture validation context is missing 'manifest'.",
        )

    manifest = context["manifest"]

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        return _create_result(
            rule,
            "failed",
            "Texture validation manifest must be a dictionary.",
        )

    # Retrieve the texture registry.
    try:
        textures = _get_texture_registry(manifest)
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Invalid texture registry: {}".format(error),
        )

    # Build the lookup only when the registry exists.
    if textures is None:
        texture_lookup = None
        known_texture_ids = None
    else:
        try:
            texture_lookup = _build_texture_lookup(textures)
        except ValueError as error:
            return _create_result(
                rule,
                "failed",
                "Texture registry validation failed: {}".format(error),
            )

        known_texture_ids = set(texture_lookup.keys())

    # Validate material bindings against registered texture IDs.
    material_errors, material_references_found = (
        _validate_material_texture_references(
            manifest,
            known_texture_ids,
        )
    )

    # Validate historical texture references.
    version_errors, version_references_found = (
        _validate_version_texture_references(
            manifest,
            known_texture_ids,
        )
    )

    errors = material_errors + version_errors

    references_found = (
        material_references_found or version_references_found
    )

    # A missing registry cannot resolve existing references.
    if textures is None and references_found:
        errors.append(
            "Texture references exist but manifest.textures is missing."
        )

    # Return all discovered relationship errors together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Texture manifest consistency validation failed: "
            + " ".join(errors),
        )

    # A missing or empty registry with no references is a valid pre-texture
    # state rather than a failed validation.
    if textures is None or not texture_lookup:
        return _create_result(
            rule,
            "skipped",
            "No texture records or texture references were available.",
        )

    # Report success after all records and references have passed.
    return _create_result(
        rule,
        "passed",
        "Validated {} texture record(s) and their manifest references."
        .format(len(texture_lookup)),
    )


def validate_texture_metadata(request, rule, context):
    """
    Validate optional texture metadata when supplied.

    Supported optional fields:
        assetName
        channel
        path
        resolution
        format
        colorSpace

    Custom metadata fields are preserved and ignored by this validator.
    """

    # Require the manifest context.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Texture validation context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Texture validation context is missing 'manifest'.",
        )

    manifest = context["manifest"]

    if not isinstance(manifest, dict):
        return _create_result(
            rule,
            "failed",
            "Texture validation manifest must be a dictionary.",
        )

    # Retrieve the texture registry.
    try:
        textures = _get_texture_registry(manifest)
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Invalid texture registry: {}".format(error),
        )

    # A manifest without textures has no metadata to validate.
    if textures is None or not textures:
        return _create_result(
            rule,
            "skipped",
            "No texture records were available for metadata validation.",
        )

    errors = []
    validated_count = 0

    # Validate optional metadata without making optional fields mandatory.
    for index, texture in enumerate(textures):
        location = "manifest.textures[{}]".format(index)

        if not isinstance(texture, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        record_has_metadata = False

        # Validate optional descriptive string fields.
        for field in (
            "assetName",
            "channel",
            "path",
            "format",
            "colorSpace",
        ):
            if field not in texture:
                continue

            record_has_metadata = True
            value = texture[field]

            if not isinstance(value, str) or not value.strip():
                errors.append(
                    "{}.{} must be a non-empty string.".format(
                        location,
                        field,
                    )
                )

        # Validate the optional two-dimensional resolution.
        if "resolution" in texture:
            record_has_metadata = True
            resolution = texture["resolution"]

            if not isinstance(resolution, list):
                errors.append(
                    "{}.resolution must be a list.".format(location)
                )
            elif len(resolution) != 2:
                errors.append(
                    "{}.resolution must contain width and height."
                    .format(location)
                )
            else:
                # Both dimensions must be positive integer values.
                for dimension_index, dimension in enumerate(resolution):
                    dimension_name = (
                        "width" if dimension_index == 0 else "height"
                    )

                    if (
                        isinstance(dimension, bool)
                        or not isinstance(dimension, int)
                    ):
                        errors.append(
                            "{}.resolution {} must be an integer."
                            .format(location, dimension_name)
                        )
                    elif dimension <= 0:
                        errors.append(
                            "{}.resolution {} must be greater than zero."
                            .format(location, dimension_name)
                        )

        if record_has_metadata:
            validated_count += 1

    # Report all discovered metadata errors together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Texture metadata validation failed: "
            + " ".join(errors),
        )

    # Texture records may contain only their required texture IDs.
    if validated_count == 0:
        return _create_result(
            rule,
            "skipped",
            "No optional texture metadata was supplied for validation.",
        )

    # Every supplied optional metadata field passed validation.
    return _create_result(
        rule,
        "passed",
        "Validated optional metadata for {} texture record(s).".format(
            validated_count
        ),
    )


def register_texture_validation_handlers(service):
    """Register the built-in texture validation handlers."""

    # Validate the service integration point before registration.
    if service is None:
        raise TypeError("Validation service must not be None.")

    register_handler = getattr(service, "register_handler", None)

    if not callable(register_handler):
        raise TypeError(
            "Validation service must provide register_handler()."
        )

    # Register texture manifest consistency validation.
    register_handler(
        "ValidateTextureManifestConsistency",
        validate_texture_manifest_consistency,
    )

    # Register optional texture metadata validation.
    register_handler(
        "ValidateTextureMetadata",
        validate_texture_metadata,
    )
