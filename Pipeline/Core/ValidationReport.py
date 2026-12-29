
"""Structured validation report shared by pipeline components."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ValidationIssue:
    """One individual validation issue."""

    category: str
    message: str
    severity: str = "error"

    def to_dict(self):
        """Convert the issue into a serializable dictionary."""
        return {
            "category": self.category,
            "severity": self.severity,
            "message": self.message,
        }


@dataclass
class ValidationReport:
    """Collects and summarizes validation issues."""

    issues: list[ValidationIssue] = field(default_factory=list)

    @property
    def is_valid(self):
        """True when no error-level issues exist."""
        return not any(
            issue.severity == "error"
            for issue in self.issues
        )

    @property
    def errors(self):
        """Return error messages for backward compatibility."""
        return [
            issue.message
            for issue in self.issues
            if issue.severity == "error"
        ]

    @property
    def warnings(self):
        """Return warning messages."""
        return [
            issue.message
            for issue in self.issues
            if issue.severity == "warning"
        ]

    @property
    def summary(self):
        """Return issue counts grouped by severity."""
        return {
            "total": len(self.issues),
            "errors": len(self.errors),
            "warnings": len(self.warnings),
        }

    def add_issues(self, category, messages, severity="error"):
        """Add messages from one validation category."""
        for message in messages:
            self.issues.append(
                ValidationIssue(
                    category=category,
                    message=message,
                    severity=severity,
                )
            )

    def to_dict(self):
        """Convert the complete report into a serializable dictionary."""
        return {
            "isValid": self.is_valid,
            "summary": self.summary,
            "issues": [
                issue.to_dict()
                for issue in self.issues
            ],
        }
