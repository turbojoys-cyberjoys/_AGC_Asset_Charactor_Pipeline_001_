
def _count_records(value):
    # Count records only when the supplied value is a list.
    if isinstance(value, list):
        return len(value)

    return 0


def build_manifest_summary(manifest):
    """
    Build a compact, read-only summary of a character manifest.

    The input is expected to be a manifest dictionary.
    Detailed manifest validation remains the responsibility
    of ManifestLoader and the individual validators.
    """

    # Ensure the manifest root is an object.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Read the major manifest sections.
    metadata = manifest.get("metadata", {})
    identity = manifest.get("identity", {})
    versioning = manifest.get("assetVersioning", {})
    geometry = manifest.get("geometry", {})
    rig = manifest.get("rig", {})
    production = manifest.get("production", {})

    # Protect summary generation when optional sections are absent
    # or have unexpected types.
    if not isinstance(metadata, dict):
        metadata = {}

    if not isinstance(identity, dict):
        identity = {}

    if not isinstance(versioning, dict):
        versioning = {}

    if not isinstance(geometry, dict):
        geometry = {}

    if not isinstance(rig, dict):
        rig = {}

    if not isinstance(production, dict):
        production = {}

    # Read the production history collections.
    generation_history = production.get("generationHistory", [])
    processing_history = production.get("processingHistory", [])
    validation_history = production.get("validationHistory", [])
    approval_history = production.get("approvalHistory", [])

    # Read the asset's current production state.
    production_status = production.get("status")
    current_stage = production.get("currentStage")

    # Build the summary without modifying the original manifest.
    summary = {
        "manifestSchemaVersion": metadata.get("manifestSchemaVersion"),
        "pipelineVersion": metadata.get("pipelineVersion"),

        "assetId": identity.get("assetId"),
        "displayName": identity.get("displayName"),
        "assetType": identity.get("assetType"),
        "characterType": identity.get("characterType"),
        "artStyle": identity.get("artStyle"),

        "currentVersionId": versioning.get("currentVersionId"),

        "productionStatus": production_status,
        "currentStage": current_stage,

        # Count the asset's registered content.
        "counts": {
            "files": _count_records(manifest.get("files")),
            "meshes": _count_records(geometry.get("meshes")),
            "skeletons": _count_records(rig.get("skeletons")),
            "animations": _count_records(manifest.get("animations")),
            "materials": _count_records(manifest.get("materials")),
            "textures": _count_records(manifest.get("textures")),
            "exports": _count_records(manifest.get("exports")),
        },

        # Count the recorded production activities.
        "historyCounts": {
            "generation": _count_records(generation_history),
            "processing": _count_records(processing_history),
            "validation": _count_records(validation_history),
            "approval": _count_records(approval_history),
        },
    }

    return summary
