
from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class AnimationProcessingRequest:
    """Describes one requested animation processing operation."""

    animation_id: str
    operation: str
    parameters: Dict[str, Any] = field(default_factory=dict)
