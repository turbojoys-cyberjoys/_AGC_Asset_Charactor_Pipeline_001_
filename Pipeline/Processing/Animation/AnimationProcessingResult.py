
from dataclasses import dataclass, field
from typing import List


@dataclass
class AnimationProcessingResult:
    """Describes the result of one animation processing operation."""

    animation_id: str
    skeleton_id: str
    operation: str
    status: str = "Completed"
    output_file_ids: List[str] = field(default_factory=list)
    messages: List[str] = field(default_factory=list)
    error: str = ""

    @property
    def is_success(self):
        """Return whether the operation completed successfully."""
        return self.status == "Completed"
