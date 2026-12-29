
import copy


def _get_target_registry(manifest):
    # Validate the manifest root before accessing its target registry.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Ensure the target registry exists and has the expected type.
    targets = manifest.get("targets")

    if not isinstance(targets, dict):
        raise ValueError("Manifest targets must be a dictionary.")

    return targets


def _validate_target_record(target_record):
    # Ensure the incoming target record is an object.
    if not isinstance(target_record, dict):
        raise ValueError("Target record must be a dictionary.")

    # Validate the required target activation setting.
    enabled = target_record.get("enabled")

    if not isinstance(enabled, bool):
        raise ValueError("Target record requires a boolean enabled field.")

    # Validate the export profile identifier.
    export_profile = target_record.get("exportProfile")

    if not isinstance(export_profile, str) or not export_profile.strip():
        raise ValueError(
            "Target record requires a non-empty exportProfile."
        )

    # Validate the target's character-relative export destination.
    export_path = target_record.get("exportPath")

    if not isinstance(export_path, str) or not export_path.strip():
        raise ValueError(
            "Target record requires a non-empty exportPath."
        )


def register_manifest_target(manifest, engine, target_record):
    # Validate the engine key before modifying the manifest.
    if not isinstance(engine, str) or not engine.strip():
        raise ValueError("engine must be a non-empty string.")

    # Validate the incoming target configuration.
    _validate_target_record(target_record)

    targets = _get_target_registry(manifest)

    # Reject duplicate engine keys.
    if engine in targets:
        raise ValueError("Target already exists: {}".format(engine))

    # Store a deep copy to prevent external mutation of manifest data.
    stored_record = copy.deepcopy(target_record)
    targets[engine] = stored_record

    return copy.deepcopy(stored_record)


def get_manifest_target(manifest, engine):
    # Validate the requested engine key.
    if not isinstance(engine, str) or not engine.strip():
        raise ValueError("engine must be a non-empty string.")

    targets = _get_target_registry(manifest)

    # Return an independent copy when the target exists.
    if engine not in targets:
        return None

    return copy.deepcopy(targets[engine])


def list_manifest_targets(manifest, enabled=None):
    # Validate the optional enabled-state filter.
    if enabled is not None and not isinstance(enabled, bool):
        raise ValueError("enabled must be a boolean or None.")

    targets = _get_target_registry(manifest)

    # Return independent copies of matching target configurations.
    result = {}

    for engine, target_record in targets.items():
        if not isinstance(target_record, dict):
            continue

        if enabled is not None and target_record.get("enabled") != enabled:
            continue

        result[engine] = copy.deepcopy(target_record)

    return result
