
from datetime import datetime, timedelta, timezone


def _get_current_timestamp():
    # Generate a UTC timestamp using ISO 8601 format.
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def update_manifest_timestamp(manifest):
    """
    Update the manifest's last-modified timestamp.

    Only metadata.updatedAt is modified.
    The original creation timestamp and all other fields are preserved.

    The new timestamp is guaranteed to be later than a valid existing
    updatedAt value, even when the system clock has not advanced.
    """

    # Validate the manifest root.
    if not isinstance(manifest, dict):
        raise TypeError("Manifest must be a dictionary.")

    # Validate the metadata section.
    metadata = manifest.get("metadata")

    if not isinstance(metadata, dict):
        raise ValueError("Manifest metadata must be a dictionary.")

    # Generate the current UTC timestamp.
    current_timestamp = _get_current_timestamp()

    current_datetime = datetime.fromisoformat(
        current_timestamp.replace("Z", "+00:00")
    )

    # Read the previous timestamp when it is available.
    previous_timestamp = metadata.get("updatedAt")

    if isinstance(previous_timestamp, str):
        try:
            previous_datetime = datetime.fromisoformat(
                previous_timestamp.replace("Z", "+00:00")
            )

            # Treat a timezone-naive legacy timestamp as UTC.
            if previous_datetime.tzinfo is None:
                previous_datetime = previous_datetime.replace(
                    tzinfo=timezone.utc
                )

            # Ensure every update advances the timestamp.
            if current_datetime <= previous_datetime:
                current_datetime = previous_datetime + timedelta(
                    microseconds=1
                )

        except ValueError:
            # Replace an invalid previous timestamp with the current time.
            pass

    # Store the updated timestamp in the established UTC format.
    metadata["updatedAt"] = (
        current_datetime.isoformat().replace("+00:00", "Z")
    )

    return manifest
