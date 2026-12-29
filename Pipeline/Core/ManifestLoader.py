
"""High-level manifest loading with structured validation."""

from ManifestIO import load_manifest
from ManifestValidator import validate_manifest
from ManifestReferenceValidator import validate_manifest_references
from ManifestFileValidator import validate_manifest_files
from ValidationReport import ValidationReport
from ManifestVersionValidator import validate_manifest_versions
from ManifestProductionValidator import validate_manifest_production
from ManifestGenerationValidator import validate_manifest_generation
from ManifestProcessingValidator import validate_manifest_processing
from ManifestValidationValidator import validate_manifest_validation
from ManifestApprovalValidator import validate_manifest_approval
from ManifestExportValidator import validate_manifest_exports


class ManifestValidationError(ValueError):
    """Raised when a loaded manifest fails validation."""

    def __init__(self, errors, report=None):
        self.errors = list(errors)
        self.report = report

        message = (
            "Manifest validation failed:\n- "
            + "\n- ".join(self.errors)
        )

        super().__init__(message)


def validate_manifest_report(manifest, asset_root=None):
    """Run manifest validation and return a structured report.

    Args:
        manifest: Parsed manifest dictionary.
        asset_root: Optional character asset root directory.
                    When supplied, registered physical files are checked.

    Returns:
        ValidationReport: Structured results from all requested checks.
    """

    report = ValidationReport()

    # Validate the manifest structure.
    structural_errors = validate_manifest(manifest)
    report.add_issues("structure", structural_errors)
	
	# Stop further validation when the manifest root is not an object.
    # Specialized validators expect a dictionary and cannot process other root types.
    if not isinstance(manifest, dict):
        return report

    # Validate cross-section references.
    reference_errors = validate_manifest_references(manifest)
    report.add_issues("reference", reference_errors)
	
	# Validate asset version history.
    version_errors = validate_manifest_versions(manifest)
    report.add_issues("versioning", version_errors)
	
	# Validate production history record structures.
    production_errors = validate_manifest_production(manifest)
    report.add_issues("production", production_errors)
	
    # Validate generation-specific history fields and references.
    generation_errors = validate_manifest_generation(manifest)
    report.add_issues("generation", generation_errors)
	
	# Validate processing-specific history fields and references.
    processing_errors = validate_manifest_processing(manifest)
    report.add_issues("processing", processing_errors)
	
	# Validate validation-specific history fields and references.  
    validation_errors = validate_manifest_validation(manifest)
    report.add_issues("validation", validation_errors)
	
    # Validate approval-specific history fields and version references.
    approval_errors = validate_manifest_approval(manifest)
    report.add_issues("approval", approval_errors)	

    # Validate historical export records and their version references.
    export_errors = validate_manifest_exports(manifest)
    report.add_issues("export", export_errors)

    # Validate physical files when an asset root is provided.
    if asset_root is not None:
        file_errors = validate_manifest_files(manifest, asset_root)
        report.add_issues("file", file_errors)

    return report


def load_and_validate_manifest(manifest_path, asset_root=None):
    """Load a manifest and run all requested validation layers.

    Args:
        manifest_path: Path to the JSON manifest.
        asset_root: Optional character asset root directory.

    Raises:
        ManifestValidationError:
            If any error-level validation issues are found.

        Any exception raised by load_manifest:
            If the manifest cannot be read or parsed.

    Returns:
        dict: The loaded and validated manifest.
    """

    # Load the JSON manifest.
    manifest = load_manifest(manifest_path)

    # Run validation and collect structured results.
    report = validate_manifest_report(manifest, asset_root)

    # Reject the manifest if any validation errors were found.
    if not report.is_valid:
        raise ManifestValidationError(
            report.errors,
            report,
        )

    return manifest
