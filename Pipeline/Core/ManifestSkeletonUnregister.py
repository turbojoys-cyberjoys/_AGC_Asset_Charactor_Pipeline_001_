
import copy

from ManifestSkeletonManager import _get_skeleton_registry
from ManifestSkeletonReferenceQuery import (
    find_manifest_skeleton_references,
)


def unregister_manifest_skeleton(manifest, skeleton_id):
    """
    Remove an unreferenced skeleton record from the manifest.

    The physical source file is never deleted. The operation returns an
    independent copy of the updated manifest.
    """

    # Validate the manifest root before accessing the skeleton registry.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    # Validate the requested skeleton ID.
    if not isinstance(skeleton_id, str) or not skeleton_id.strip():
        raise ValueError("skeleton_id must be a non-empty string.")

    # Locate the skeleton registry using the shared registry validation.
    skeletons = _get_skeleton_registry(manifest)

    # Find all matching skeleton records and reject duplicate IDs.
    matching_indices = []

    for index, skeleton in enumerate(skeletons):
        if (
            isinstance(skeleton, dict)
            and skeleton.get("skeletonId") == skeleton_id
        ):
            matching_indices.append(index)

    # Reject an ID that does not exist in the skeleton registry.
    if not matching_indices:
        raise ValueError("Skeleton not found: {}".format(skeleton_id))

    # Reject ambiguous registry state rather than removing an arbitrary record.
    if len(matching_indices) > 1:
        raise ValueError(
            "Duplicate skeleton ID found: {}".format(skeleton_id)
        )

    # Check every supported reference before allowing removal.
    references = find_manifest_skeleton_references(
        manifest,
        skeleton_id
    )

    # Preserve the skeleton whenever any current or historical reference exists.
    if references:
        reference_details = ", ".join(
            "{} ({})".format(
                reference["section"],
                reference.get("recordId")
            )
            for reference in references
        )

        raise ValueError(
            "Cannot unregister skeleton '{}': it is still referenced by: {}"
            .format(skeleton_id, reference_details)
        )

    # Create an independent manifest copy before modifying the registry.
    updated_manifest = copy.deepcopy(manifest)

    # Locate the copied skeleton registry.
    updated_skeletons = _get_skeleton_registry(updated_manifest)

    # Remove only the skeleton record; retain its physical source file.
    updated_skeletons.pop(matching_indices[0])

    # Return the updated manifest without modifying the caller's object.
    return updated_manifest
