
import copy

from ManifestTargetManager import _get_target_registry
from ManifestTargetReferenceQuery import (
    find_manifest_target_references,
)


def unregister_manifest_target(manifest, engine):
    # Validate the manifest root and requested engine key.
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a dictionary.")

    if not isinstance(engine, str) or not engine.strip():
        raise ValueError("engine must be a non-empty string.")

    targets = _get_target_registry(manifest)

    # Ensure the requested target exists.
    if engine not in targets:
        raise ValueError("Target does not exist: {}".format(engine))

    # Prevent removal while an export record references this engine.
    references = find_manifest_target_references(manifest, engine)

    if references:
        raise ValueError(
            "Cannot unregister target '{}': it is still referenced.".format(
                engine
            )
        )

    # Remove only the logical target configuration.
    updated_manifest = copy.deepcopy(manifest)
    del updated_manifest["targets"][engine]

    return updated_manifest
