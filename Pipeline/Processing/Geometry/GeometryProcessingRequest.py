
from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class GeometryProcessingRequest:
    """Describe a geometry processing operation for one mesh."""

    mesh_id: str
    operation: str
    parameters: Dict[str, Any] = field(default_factory=dict)
