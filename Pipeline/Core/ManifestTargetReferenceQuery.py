
def find_manifest_target_references(manifest, engine):
    # Validate the requested engine key.
    if not isinstance(engine, str) or not engine.strip():
        raise ValueError("engine must be a non-empty string.")

    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    references = []

    # Inspect the actual export records.
    exports = manifest.get("exports", [])

    if not isinstance(exports, list):
        raise ValueError("Manifest exports must be a list.")

    for export_record in exports:
        if not isinstance(export_record, dict):
            raise ValueError("Export record must be a dictionary.")

        export_id = export_record.get("exportId")

        if not isinstance(export_id, str) or not export_id.strip():
            raise ValueError("Export record requires a valid exportId.")

        export_engine = export_record.get("engine")

        if not isinstance(export_engine, str) or not export_engine.strip():
            raise ValueError("Export record requires a valid engine.")

        # Record an external reference when the engine matches.
        if export_engine == engine:
            references.append({
                "section": "exports",
                "recordId": export_id,
                "field": "engine",
            })

    return references
