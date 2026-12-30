
"""
AssetDefinition.py

Defines an immutable specification for a new pipeline asset.

An AssetDefinition captures the identity and descriptive information
required to initialize an asset. It is an input model, not a persisted
manifest or a record of production state.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AssetDefinition:
    """
    Immutable specification used when creating a new asset.

    Required fields:
        display_name: Human-readable asset name.
        art_style: Art style assigned to the asset.

    Optional fields:
        asset_id: Explicit asset identifier. None allows the manifest
            factory to generate one.
        asset_type: General asset category.
        character_type: Character classification.
        description: Optional asset description.
    """

    # Define the required asset identity fields first.
    display_name: str
    art_style: str

    # Define optional identity and descriptive fields.
    asset_id: Optional[str] = None
    asset_type: str = "Character"
    character_type: str = "Humanoid"
    description: str = ""

    def __post_init__(self):
        # Validate the display name type and required value.
        if not isinstance(self.display_name, str):
            raise TypeError("display_name must be a string.")

        if not self.display_name.strip():
            raise ValueError(
                "display_name must be a non-empty string."
            )

        # Validate the art style type and required value.
        if not isinstance(self.art_style, str):
            raise TypeError("art_style must be a string.")

        if not self.art_style.strip():
            raise ValueError(
                "art_style must be a non-empty string."
            )

        # Validate the optional asset identifier.
        if self.asset_id is not None:
            if (
                not isinstance(self.asset_id, str)
                or not self.asset_id.strip()
            ):
                raise ValueError(
                    "asset_id must be a non-empty string when supplied."
                )

        # Validate the asset category.
        if (
            not isinstance(self.asset_type, str)
            or not self.asset_type.strip()
        ):
            raise ValueError(
                "asset_type must be a non-empty string."
            )

        # Validate the character classification.
        if (
            not isinstance(self.character_type, str)
            or not self.character_type.strip()
        ):
            raise ValueError(
                "character_type must be a non-empty string."
            )

        # Validate the optional description.
        if not isinstance(self.description, str):
            raise TypeError("description must be a string.")

    def to_manifest_kwargs(self):
        """
        Return the asset identity as keyword arguments accepted
        by ManifestFactory.create_manifest().

        A new dictionary is returned on every call.
        """

        # Map the definition fields to the manifest factory arguments.
        return {
            "asset_id": self.asset_id,
            "display_name": self.display_name,
            "asset_type": self.asset_type,
            "character_type": self.character_type,
            "art_style": self.art_style,
            "description": self.description,
        }
