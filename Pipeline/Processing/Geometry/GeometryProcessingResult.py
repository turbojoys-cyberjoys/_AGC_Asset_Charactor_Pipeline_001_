
from dataclasses import dataclass, field
from typing import List


@dataclass
class GeometryProcessingResult:
    """Represent the outcome of a geometry processing operation."""

    mesh_id: str
    operation: str
    status: str
    output_file_ids: List[str] = field(default_factory=list)
    messages: List[str] = field(default_factory=list)
    error: str = ""

    @property
    def is_success(self):
        """Return whether the processing operation completed successfully."""
        return self.status == "Completed"
