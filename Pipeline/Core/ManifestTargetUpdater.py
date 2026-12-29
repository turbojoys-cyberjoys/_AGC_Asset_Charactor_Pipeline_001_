
import copy

from ManifestTargetManager import (
    _get_target_registry,
    _validate_target_record,
)


def update_manifest_target(manifest, engine, updates):
    # Validate the target engine key.
    if not isinstance(engine, str) or not engine.strip():
        raise ValueError("engine must be a non-empty string.")

    # Validate the update payload before processing the target.
    if not isinstance(updates, dict):
        raise ValueError("updates must be a dictionary.")

    targets = _get_target_registry(manifest)

    # Ensure the requested target exists.
    if engine not in targets:
        raise ValueError("Target does not exist: {}".format(engine))

    # Build the updated configuration independently of the original.
    updated_record = copy.deepcopy(targets[engine])

    for key, value in updates.items():
        updated_record[key] = copy.deepcopy(value)

    # Validate the complete merged record before committing changes.
    _validate_target_record(updated_record)

    # Commit the validated record atomically.
    targets[engine] = copy.deepcopy(updated_record)

    return copy.deepcopy(updated_record)
