
import copy

from ManifestSkeletonManager import (
    _get_skeleton_registry,
    _validate_skeleton_record,
)


def update_manifest_skeleton(manifest, skeleton_id, updates):
    """
    Update selected fields in an existing skeleton record.

    The skeleton ID is immutable. Updates are applied to a temporary copy,
    validated, and committed only after all checks succeed.

    Returns a deep copy of the updated skeleton record.
    """

    # Validate the requested skeleton ID.
    if not isinstance(skeleton_id, str) or not skeleton_id.strip():
        raise ValueError("skeleton_id must be a non-empty string.")

    # Validate the update payload before accessing the registry.
    if not isinstance(updates, dict):
        raise TypeError("updates must be a dictionary.")

    # Prevent callers from changing the identity of an existing skeleton.
    if "skeletonId" in updates:
        raise ValueError("skeletonId is immutable and cannot be updated.")

    # Locate the skeleton registry using shared registry validation.
    skeletons = _get_skeleton_registry(manifest)

    # Find the target skeleton record.
    target_skeleton = None

    for skeleton in skeletons:
        if (
            isinstance(skeleton, dict)
            and skeleton.get("skeletonId") == skeleton_id
        ):
            target_skeleton = skeleton
            break

    # Reject updates for skeletons that do not exist.
    if target_skeleton is None:
        raise ValueError("Skeleton not found: {}".format(skeleton_id))

    # Create a temporary copy so failed updates cannot modify the manifest.
    updated_skeleton = copy.deepcopy(target_skeleton)

    # Apply the requested fields to the temporary record.
    updated_skeleton.update(copy.deepcopy(updates))

    # Validate the complete merged record before committing it.
    _validate_skeleton_record(updated_skeleton)

    # Commit the update only after validation succeeds.
    target_skeleton.clear()
    target_skeleton.update(updated_skeleton)

    # Return an independent copy of the updated record.
    return copy.deepcopy(target_skeleton)
