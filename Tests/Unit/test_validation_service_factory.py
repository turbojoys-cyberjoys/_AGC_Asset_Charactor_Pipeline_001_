import json
import tempfile
import unittest

from pathlib import Path

from Pipeline.Validation.ValidationProcessor import ValidationProcessor

from Pipeline.Validation.ValidationRequest import ValidationRequest

from Pipeline.Validation.ValidationService import (
    ValidationServiceError,
)

from Pipeline.Validation.ValidationServiceFactory import (
    create_validation_service,
)


EXPECTED_HANDLERS = {
    "ValidateMeshStatistics",
    "ValidateMeshManifestConsistency",
    "ValidateSkeletonManifestConsistency",
    "ValidateAnimationManifestConsistency",
    "ValidateAnimationClipTiming",
    "ValidateAnimationRootMotion",
    "ValidateTextureManifestConsistency",
    "ValidateTextureMetadata",
}


def make_manifest():
    """Create a minimal manifest covering all validation categories."""

    return {
        "files": [],
        "geometry": {
            "meshes": [],
        },
        "rig": {
            "skeletons": [],
        },
        "animations": [],
        "materials": [],
        "textures": [],
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {
                    "versionId": "VER_001",
                    "snapshot": {
                        "fileIds": [],
                        "meshIds": [],
                        "skeletonIds": [],
                        "animationIds": [],
                        "materialIds": [],
                        "textureIds": [],
                    },
                },
            ],
        },
        "production": {
            "validationHistory": [],
        },
    }


def make_request():
    """Create a request targeting the minimal manifest version."""

    return ValidationRequest(
        target_version_id="VER_001",
        rule_ids=(),
        categories=(),
        target_file_ids=(),
    )


class TestValidationServiceFactory(unittest.TestCase):

    def setUp(self):
        # Create an isolated configuration directory for each test.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.config_directory = Path(self.temp_directory.name)

        # Define the complete built-in validation rule configuration.
        self.write_builtin_configs()

    def tearDown(self):
        # Clean up temporary configuration files.
        self.temp_directory.cleanup()

    def write_config(self, filename, rules):
        # Write a versioned validation rule configuration.
        config = {
            "schemaVersion": "1.0",
            "rules": rules,
        }

        path = self.config_directory / filename

        with path.open("w", encoding="utf-8") as file:
            json.dump(config, file)

        return path

    def make_rule(self, rule_id, validator):
        # Build a rule using the established configuration schema.
        return {
            "ruleId": rule_id,
            "validator": validator,
            "severity": "error",
            "enabled": True,
            "parameters": {},
        }

    def write_builtin_configs(self):
        # Configure geometry validation rules.
        self.write_config(
            "Geometry.json",
            [
                self.make_rule(
                    "GEO_001",
                    "ValidateMeshStatistics",
                ),
                self.make_rule(
                    "GEO_002",
                    "ValidateMeshManifestConsistency",
                ),
            ],
        )

        # Configure skeleton validation rules.
        self.write_config(
            "Skeleton.json",
            [
                self.make_rule(
                    "SKL_001",
                    "ValidateSkeletonManifestConsistency",
                ),
            ],
        )

        # Configure animation validation rules.
        self.write_config(
            "Animation.json",
            [
                self.make_rule(
                    "AN_001",
                    "ValidateAnimationManifestConsistency",
                ),
                self.make_rule(
                    "AN_002",
                    "ValidateAnimationClipTiming",
                ),
                self.make_rule(
                    "AN_003",
                    "ValidateAnimationRootMotion",
                ),
            ],
        )

        # Configure texture validation rules.
        self.write_config(
            "Textures.json",
            [
                self.make_rule(
                    "TEX_001",
                    "ValidateTextureManifestConsistency",
                ),
                self.make_rule(
                    "TEX_002",
                    "ValidateTextureMetadata",
                ),
            ],
        )

    def test_creates_service_with_default_processor(self):
        service = create_validation_service(
            self.config_directory,
        )

        self.assertIsNotNone(service)

        self.assertEqual(
            service.rule_count(),
            8,
        )

    def test_registers_all_builtin_handlers(self):
        service = create_validation_service(
            self.config_directory,
        )

        registered_handlers = set(
            service._processor.list_registered_handlers()
        )

        self.assertEqual(
            registered_handlers,
            EXPECTED_HANDLERS,
        )

    def test_loads_all_builtin_rule_configurations(self):
        service = create_validation_service(
            self.config_directory,
        )

        rules = service.list_rules()

        self.assertEqual(len(rules), 8)

        configured_rule_ids = {
            rule.rule_id
            for rule in rules
        }

        self.assertEqual(
            configured_rule_ids,
            {
                "GEO_001",
                "GEO_002",
                "SKL_001",
                "AN_001",
                "AN_002",
                "AN_003",
                "TEX_001",
                "TEX_002",
            },
        )

    def test_executes_all_builtin_handlers(self):
        service = create_validation_service(
            self.config_directory,
        )

        manifest = make_manifest()

        # Supply the manifest and empty runtime geometry context.
        context = {
            "manifest": manifest,
            "geometry": {
                "meshStatistics": [],
            },
        }

        execution = service.execute(
            manifest=manifest,
            request=make_request(),
            context=context,
        )

        # Every configured built-in rule must execute.
        self.assertEqual(
            len(execution.results),
            8,
        )

        # All rules should be skipped because the minimal manifest
        # contains no actual geometry, skeleton, animation, or texture data.
        self.assertTrue(
            all(
                result.status == "skipped"
                for result in execution.results
            )
        )

        # Verify that the execution report and history were produced.
        self.assertTrue(execution.report.is_valid)

        self.assertEqual(
            execution.history_record["status"],
            "Skipped",
        )

        self.assertEqual(
            len(manifest["production"]["validationHistory"]),
            1,
        )

    def test_uses_supplied_processor(self):
        processor = ValidationProcessor()

        create_validation_service(
            config_directory=self.config_directory,
            processor=processor,
        )

        self.assertEqual(
            set(processor.list_registered_handlers()),
            EXPECTED_HANDLERS,
        )

    def test_rejects_processor_without_execution_support(self):
        with self.assertRaises(ValueError):
            create_validation_service(
                config_directory=self.config_directory,
                processor=object(),
            )

    def test_rejects_missing_configuration_directory(self):
        missing_directory = (
            self.config_directory / "missing"
        )

        with self.assertRaises(ValidationServiceError):
            create_validation_service(
                config_directory=missing_directory,
            )

    def test_rejects_file_as_configuration_directory(self):
        config_file = (
            self.config_directory / "not_a_directory.json"
        )

        config_file.write_text(
            "{}",
            encoding="utf-8",
        )

        with self.assertRaises(ValidationServiceError):
            create_validation_service(
                config_directory=config_file,
            )

    def test_rejects_duplicate_rule_ids_across_configurations(self):
        # Introduce a duplicate ID into another category.
        self.write_config(
            "Duplicate.json",
            [
                self.make_rule(
                    "GEO_001",
                    "ValidateMeshStatistics",
                ),
            ],
        )

        with self.assertRaises(ValidationServiceError):
            create_validation_service(
                config_directory=self.config_directory,
            )


if __name__ == "__main__":
    unittest.main()
