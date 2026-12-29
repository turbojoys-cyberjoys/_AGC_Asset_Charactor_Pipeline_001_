
import copy


def _get_skeleton_registry(manifest):
    """
    Return the skeleton registry from a manifest.

    Raises an exception when the manifest or registry is invalid.
    """

    # Validate the manifest root before accessing its sections.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Validate the rig section before accessing skeleton records.
    rig = manifest.get("rig")

    if not isinstance(rig, dict):
        raise ValueError("Manifest rig section must be a dictionary.")

    # Validate that the skeleton registry exists and is a list.
    skeletons = rig.get("skeletons")

    if not isinstance(skeletons, list):
        raise ValueError("Manifest rig.skeletons must be a list.")

    return skeletons


def _validate_skeleton_record(skeleton_record):
    """
    Validate the required fields of a skeleton record.
    """

    # Ensure that the incoming record has the expected structure.
    if not isinstance(skeleton_record, dict):
        raise TypeError("Skeleton record must be a dictionary.")

    # Validate the stable skeleton identifier.
    skeleton_id = skeleton_record.get("skeletonId")

    if not isinstance(skeleton_id, str) or not skeleton_id.strip():
        raise ValueError("Skeleton record requires a non-empty skeletonId.")

    # Validate the skeleton's descriptive name.
    skeleton_name = skeleton_record.get("skeletonName")

    if not isinstance(skeleton_name, str) or not skeleton_name.strip():
        raise ValueError(
            "Skeleton record requires a non-empty skeletonName."
        )

    # Validate the skeleton type.
    skeleton_type = skeleton_record.get("skeletonType")

    if not isinstance(skeleton_type, str) or not skeleton_type.strip():
        raise ValueError(
            "Skeleton record requires a non-empty skeletonType."
        )

    # Validate the source file reference.
    source_file_id = skeleton_record.get("sourceFileId")

    if not isinstance(source_file_id, str) or not source_file_id.strip():
        raise ValueError(
            "Skeleton record requires a non-empty sourceFileId."
        )


def register_manifest_skeleton(manifest, skeleton_record):
    """
    Register a new skeleton record in the manifest.

    Returns a deep copy of the registered record.
    """

    # Validate the incoming skeleton record before accessing the registry.
    _validate_skeleton_record(skeleton_record)

    # Locate the skeleton registry using shared registry validation.
    skeletons = _get_skeleton_registry(manifest)

    # Reject duplicate skeleton identifiers.
    skeleton_id = skeleton_record["skeletonId"]

    for existing_skeleton in skeletons:
        if (
            isinstance(existing_skeleton, dict)
            and existing_skeleton.get("skeletonId") == skeleton_id
        ):
            raise ValueError(
                "Skeleton already registered: {}".format(skeleton_id)
            )

    # Store an independent copy to prevent external mutation.
    registered_skeleton = copy.deepcopy(skeleton_record)
    skeletons.append(registered_skeleton)

    # Return another independent copy to the caller.
    return copy.deepcopy(registered_skeleton)


def get_manifest_skeleton(manifest, skeleton_id):
    """
    Retrieve a skeleton record by its ID.

    Returns a deep copy, or None when the skeleton does not exist.
    """

    # Validate the requested skeleton ID.
    if not isinstance(skeleton_id, str) or not skeleton_id.strip():
        raise ValueError("skeleton_id must be a non-empty string.")

    # Locate the skeleton registry.
    skeletons = _get_skeleton_registry(manifest)

    # Return an independent copy of the matching record.
    for skeleton in skeletons:
        if (
            isinstance(skeleton, dict)
            and skeleton.get("skeletonId") == skeleton_id
        ):
            return copy.deepcopy(skeleton)

    return None


def list_manifest_skeletons(manifest, skeleton_type=None):
    """
    List registered skeleton records.

    An optional skeleton_type filters the returned records.
    Returns deep copies of all matching records.
    """

    # Validate the optional skeleton type filter.
    if skeleton_type is not None:
        if not isinstance(skeleton_type, str) or not skeleton_type.strip():
            raise ValueError(
                "skeleton_type must be a non-empty string or None."
            )

    # Locate the skeleton registry.
    skeletons = _get_skeleton_registry(manifest)

    # Build an independent list of matching skeleton records.
    result = []

    for skeleton in skeletons:
        if not isinstance(skeleton, dict):
            continue

        # Apply the optional skeleton type filter.
        if (
            skeleton_type is not None
            and skeleton.get("skeletonType") != skeleton_type
        ):
            continue

        result.append(copy.deepcopy(skeleton))

    return result
