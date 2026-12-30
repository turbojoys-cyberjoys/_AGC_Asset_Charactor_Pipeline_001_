
"""Built-in validation handlers for animation assets."""

from Pipeline.Validation.ValidationRuleResult import (
    ValidationRuleResult,
)


VALID_ROOT_MOTION_MODES = {
    "InPlace",
    "RootMotion",
    "Custom",
}


def _create_result(rule, status, message):
    """Create a result using the configured rule identity and severity."""

    return ValidationRuleResult(
        rule_id=rule.rule_id,
        severity=rule.severity,
        status=status,
        message=message,
    )


def _get_animation_registry(manifest):
    """Retrieve the animation registry from a character manifest."""

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise ValueError("Validation manifest must be a dictionary.")

    # A missing animation section means the asset has not entered animation.
    if "animations" not in manifest:
        return None

    animations = manifest["animations"]

    if not isinstance(animations, list):
        raise ValueError("Manifest animations must be a list.")

    return animations


def _build_file_lookup(files):
    """Build a file-ID lookup and reject malformed or duplicate IDs."""

    file_lookup = {}

    # Validate every file record before resolving animation sources.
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


def _build_skeleton_lookup(rig):
    """Build a lookup of registered skeleton IDs."""

    # Validate the rig section before accessing its registry.
    if not isinstance(rig, dict):
        raise ValueError("Manifest rig must be a dictionary.")

    skeletons = rig.get("skeletons")

    if not isinstance(skeletons, list):
        raise ValueError("Manifest rig.skeletons must be a list.")

    skeleton_lookup = {}

    # Validate skeleton identities used by animation references.
    for index, skeleton in enumerate(skeletons):
        location = "manifest.rig.skeletons[{}]".format(index)

        if not isinstance(skeleton, dict):
            raise ValueError(
                "{} must be a dictionary.".format(location)
            )

        skeleton_id = skeleton.get("skeletonId")

        if not isinstance(skeleton_id, str) or not skeleton_id.strip():
            raise ValueError(
                "{}.skeletonId must be a non-empty string.".format(
                    location
                )
            )

        # Reject duplicate skeleton identities.
        if skeleton_id in skeleton_lookup:
            raise ValueError(
                "Manifest rig.skeletons contains duplicate skeletonId "
                "'{}'.".format(skeleton_id)
            )

        skeleton_lookup[skeleton_id] = skeleton

    return skeleton_lookup


def _validate_animation_version_references(
    asset_versioning,
    known_animation_ids,
):
    """Validate animation IDs stored in historical version snapshots."""

    errors = []

    # Versioning is optional for manifests that have not entered versioning.
    if asset_versioning is None:
        return errors

    if not isinstance(asset_versioning, dict):
        return ["Manifest assetVersioning must be a dictionary."]

    versions = asset_versioning.get("versions", [])

    if not isinstance(versions, list):
        return ["Manifest assetVersioning.versions must be a list."]

    # Inspect every version snapshot for animation references.
    for index, version in enumerate(versions):
        location = "assetVersioning.versions[{}]".format(index)

        if not isinstance(version, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        version_id = version.get("versionId")

        if not isinstance(version_id, str) or not version_id.strip():
            errors.append(
                "{}.versionId must be a non-empty string.".format(
                    location
                )
            )

        snapshot = version.get("snapshot", {})

        if not isinstance(snapshot, dict):
            errors.append(
                "{}.snapshot must be a dictionary.".format(location)
            )
            continue

        animation_ids = snapshot.get("animationIds", [])

        if not isinstance(animation_ids, list):
            errors.append(
                "{}.snapshot.animationIds must be a list.".format(
                    location
                )
            )
            continue

        # Every snapshot reference must resolve to a registered animation.
        for animation_index, animation_id in enumerate(animation_ids):
            reference_location = (
                "{}.snapshot.animationIds[{}]".format(
                    location,
                    animation_index,
                )
            )

            if (
                not isinstance(animation_id, str)
                or not animation_id.strip()
            ):
                errors.append(
                    "{} must be a non-empty string.".format(
                        reference_location
                    )
                )
                continue

            if animation_id not in known_animation_ids:
                errors.append(
                    "{} references unregistered animation '{}'."
                    .format(reference_location, animation_id)
                )

    return errors


def validate_animation_manifest_consistency(request, rule, context):
    """
    Validate animation identities and manifest relationships.

    Expected context:
        {
            "manifest": character_manifest
        }

    The handler validates manifest-level references only.
    It does not inspect animation file contents.
    """

    # Require the manifest context used by consistency handlers.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Animation validation context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Animation validation context is missing 'manifest'.",
        )

    manifest = context["manifest"]

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        return _create_result(
            rule,
            "failed",
            "Animation validation manifest must be a dictionary.",
        )

    # Retrieve the animation registry.
    try:
        animations = _get_animation_registry(manifest)
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Invalid animation registry: {}".format(error),
        )

    # A manifest without an animation section has not entered this stage.
    if animations is None:
        return _create_result(
            rule,
            "skipped",
            "Manifest has no animation section; validation was skipped.",
        )

    # An empty registry has no animation records to validate.
    if not animations:
        return _create_result(
            rule,
            "skipped",
            "No animation records were available for validation.",
        )

    # Resolve the central file registry.
    files = manifest.get("files")

    if not isinstance(files, list):
        return _create_result(
            rule,
            "failed",
            "Manifest files must be a list when animations exist.",
        )

    try:
        file_lookup = _build_file_lookup(files)
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Animation file registry validation failed: {}".format(error),
        )

    # Resolve the skeleton registry used by animation records.
    try:
        skeleton_lookup = _build_skeleton_lookup(
            manifest.get("rig")
        )
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Animation skeleton registry validation failed: {}".format(
                error
            ),
        )

    errors = []
    known_animation_ids = set()

    # Validate every animation record independently.
    for index, animation in enumerate(animations):
        location = "manifest.animations[{}]".format(index)

        if not isinstance(animation, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # Validate all required identity and relationship fields.
        required_fields = (
            "animationId",
            "assetName",
            "skeletonId",
            "sourceFileId",
        )

        record_is_identifiable = True

        for field in required_fields:
            value = animation.get(field)

            if not isinstance(value, str) or not value.strip():
                errors.append(
                    "{}.{} must be a non-empty string.".format(
                        location,
                        field,
                    )
                )

                if field == "animationId":
                    record_is_identifiable = False

        # Validate the stable animation identifier.
        animation_id = animation.get("animationId")

        if record_is_identifiable:
            # Reject duplicate logical animation identities.
            if animation_id in known_animation_ids:
                errors.append(
                    "{} contains duplicate animationId '{}'.".format(
                        location,
                        animation_id,
                    )
                )
            else:
                known_animation_ids.add(animation_id)

        # Resolve the animation's physical source file.
        source_file_id = animation.get("sourceFileId")

        if (
            isinstance(source_file_id, str)
            and source_file_id.strip()
            and source_file_id not in file_lookup
        ):
            errors.append(
                "{} references unknown source file ID '{}'.".format(
                    location,
                    source_file_id,
                )
            )

        # Resolve the skeleton associated with this animation.
        skeleton_id = animation.get("skeletonId")

        if (
            isinstance(skeleton_id, str)
            and skeleton_id.strip()
            and skeleton_id not in skeleton_lookup
        ):
            errors.append(
                "{} references unregistered skeleton '{}'.".format(
                    location,
                    skeleton_id,
                )
            )

    # Validate historical animation references after collecting current IDs.
    errors.extend(
        _validate_animation_version_references(
            manifest.get("assetVersioning", {}),
            known_animation_ids,
        )
    )

    # Return all discovered relationship errors together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Animation manifest consistency validation failed: "
            + " ".join(errors),
        )

    # Report success only after all records and references have passed.
    return _create_result(
        rule,
        "passed",
        "Validated {} animation record(s) and their manifest references."
        .format(len(animations)),
    )


def validate_animation_clip_timing(request, rule, context):
    """
    Validate optional animation clip metadata.

    Expected clip structure:
        {
            "startFrame": int,
            "endFrame": int,
            "frameRate": number
        }
    """

    # Require the manifest context.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Animation validation context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Animation validation context is missing 'manifest'.",
        )

    manifest = context["manifest"]

    if not isinstance(manifest, dict):
        return _create_result(
            rule,
            "failed",
            "Animation validation manifest must be a dictionary.",
        )

    # Retrieve the animation records.
    try:
        animations = _get_animation_registry(manifest)
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Invalid animation registry: {}".format(error),
        )

    if animations is None or not animations:
        return _create_result(
            rule,
            "skipped",
            "No animation records were available for clip validation.",
        )

    errors = []
    validated_count = 0

    # Validate clip metadata only when an animation supplies it.
    for index, animation in enumerate(animations):
        location = "manifest.animations[{}]".format(index)

        if not isinstance(animation, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # Clip metadata is optional in the animation record.
        if "clip" not in animation:
            continue

        clip = animation["clip"]

        if not isinstance(clip, dict):
            errors.append(
                "{}.clip must be a dictionary.".format(location)
            )
            continue

        validated_count += 1

        # Validate the optional descriptive clip name.
        if "clipName" in animation:
            clip_name = animation["clipName"]

            if (
                not isinstance(clip_name, str)
                or not clip_name.strip()
            ):
                errors.append(
                    "{}.clipName must be a non-empty string.".format(
                        location
                    )
                )

        # Validate the beginning and ending frame values.
        frame_values = {}

        for field in ("startFrame", "endFrame"):
            if field not in clip:
                errors.append(
                    "{}.clip.{} is required.".format(location, field)
                )
                continue

            value = clip[field]

            # Boolean values must not be accepted as integer frame numbers.
            if isinstance(value, bool) or not isinstance(value, int):
                errors.append(
                    "{}.clip.{} must be an integer.".format(
                        location,
                        field,
                    )
                )
                continue

            frame_values[field] = value

        # The ending frame cannot precede the starting frame.
        if (
            "startFrame" in frame_values
            and "endFrame" in frame_values
            and frame_values["endFrame"] < frame_values["startFrame"]
        ):
            errors.append(
                "{}.clip.endFrame must not precede startFrame.".format(
                    location
                )
            )

        # Validate the clip's frame rate.
        if "frameRate" not in clip:
            errors.append(
                "{}.clip.frameRate is required.".format(location)
            )
        else:
            frame_rate = clip["frameRate"]

            if (
                isinstance(frame_rate, bool)
                or not isinstance(frame_rate, (int, float))
            ):
                errors.append(
                    "{}.clip.frameRate must be a number.".format(
                        location
                    )
                )
            elif frame_rate <= 0:
                errors.append(
                    "{}.clip.frameRate must be greater than zero.".format(
                        location
                    )
                )

        # Validate the optional loop setting.
        if "loop" in animation and not isinstance(
            animation["loop"],
            bool,
        ):
            errors.append(
                "{}.loop must be a boolean.".format(location)
            )

    # Report malformed clip records together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Animation clip timing validation failed: "
            + " ".join(errors),
        )

    # No animation record supplied clip metadata.
    if validated_count == 0:
        return _create_result(
            rule,
            "skipped",
            "No animation clip metadata was available for validation.",
        )

    # Every supplied clip passed the structural and timing checks.
    return _create_result(
        rule,
        "passed",
        "Validated clip timing for {} animation record(s).".format(
            validated_count
        ),
    )


def validate_animation_root_motion(request, rule, context):
    """
    Validate optional root-motion settings.

    Supported modes:
        InPlace
        RootMotion
        Custom
    """

    # Require the manifest context.
    if not isinstance(context, dict):
        return _create_result(
            rule,
            "failed",
            "Animation validation context must be a dictionary.",
        )

    if "manifest" not in context:
        return _create_result(
            rule,
            "failed",
            "Animation validation context is missing 'manifest'.",
        )

    manifest = context["manifest"]

    if not isinstance(manifest, dict):
        return _create_result(
            rule,
            "failed",
            "Animation validation manifest must be a dictionary.",
        )

    # Retrieve the animation records.
    try:
        animations = _get_animation_registry(manifest)
    except ValueError as error:
        return _create_result(
            rule,
            "failed",
            "Invalid animation registry: {}".format(error),
        )

    if animations is None or not animations:
        return _create_result(
            rule,
            "skipped",
            "No animation records were available for root-motion validation.",
        )

    errors = []
    validated_count = 0

    # Validate root-motion settings only when supplied.
    for index, animation in enumerate(animations):
        location = "manifest.animations[{}]".format(index)

        if not isinstance(animation, dict):
            errors.append(
                "{} must be a dictionary.".format(location)
            )
            continue

        # Root motion is optional in the animation record.
        if "rootMotion" not in animation:
            continue

        root_motion = animation["rootMotion"]

        if not isinstance(root_motion, dict):
            errors.append(
                "{}.rootMotion must be a dictionary.".format(location)
            )
            continue

        validated_count += 1

        # Require a supported root-motion mode when settings are present.
        mode = root_motion.get("mode")

        if not isinstance(mode, str) or not mode.strip():
            errors.append(
                "{}.rootMotion.mode must be a non-empty string.".format(
                    location
                )
            )
        elif mode not in VALID_ROOT_MOTION_MODES:
            errors.append(
                "{}.rootMotion.mode '{}' is not supported.".format(
                    location,
                    mode,
                )
            )

        # Validate the optional root bone name.
        if "rootBone" in root_motion:
            root_bone = root_motion["rootBone"]

            if (
                not isinstance(root_bone, str)
                or not root_bone.strip()
            ):
                errors.append(
                    "{}.rootMotion.rootBone must be a non-empty string."
                    .format(location)
                )

        # Validate optional extraction flags.
        for field in ("extractTranslation", "extractRotation"):
            if field in root_motion and not isinstance(
                root_motion[field],
                bool,
            ):
                errors.append(
                    "{}.rootMotion.{} must be a boolean.".format(
                        location,
                        field,
                    )
                )

    # Return all root-motion errors together.
    if errors:
        return _create_result(
            rule,
            "failed",
            "Animation root-motion validation failed: "
            + " ".join(errors),
        )

    # No animation supplied root-motion settings.
    if validated_count == 0:
        return _create_result(
            rule,
            "skipped",
            "No root-motion settings were available for validation.",
        )

    # Every supplied root-motion record passed validation.
    return _create_result(
        rule,
        "passed",
        "Validated root-motion settings for {} animation record(s)."
        .format(validated_count),
    )


def register_animation_validation_handlers(service):
    """Register the built-in animation validation handlers."""

    # Validate the service integration point before registration.
    if service is None:
        raise TypeError("Validation service must not be None.")

    register_handler = getattr(service, "register_handler", None)

    if not callable(register_handler):
        raise TypeError(
            "Validation service must provide register_handler()."
        )

    # Register the animation manifest consistency rule.
    register_handler(
        "ValidateAnimationManifestConsistency",
        validate_animation_manifest_consistency,
    )

    # Register the animation clip timing rule.
    register_handler(
        "ValidateAnimationClipTiming",
        validate_animation_clip_timing,
    )

    # Register the animation root-motion rule.
    register_handler(
        "ValidateAnimationRootMotion",
        validate_animation_root_motion,
    )
