
import unittest

from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationRule import ValidationRule
from Pipeline.Validation.ValidationRuleResult import ValidationRuleResult
from Pipeline.Validation.ValidationOutputValidator import (
    validate_validation_rule_result,
)
from Pipeline.Validation.ValidationProcessor import (
    ValidationProcessor,
    ValidationProcessingError,
)


def make_rule(
    rule_id="GEO_001",
    category="geometry",
    validator="geometry.test",
    severity="error",
    enabled=True,
    parameters=None,
):
    """Create a validation rule for testing."""

    return ValidationRule(
        rule_id=rule_id,
        category=category,
        validator=validator,
        severity=severity,
        enabled=enabled,
        parameters=parameters or {},
    )


def make_result(
    rule_id="GEO_001",
    severity="error",
    status="passed",
    message="",
):
    """Create a validation result for testing."""

    return ValidationRuleResult(
        rule_id=rule_id,
        severity=severity,
        status=status,
        message=message,
    )


class TestValidationProcessor(unittest.TestCase):

    def setUp(self):
        self.processor = ValidationProcessor()

        self.request = ValidationRequest(
            target_version_id="VER_001"
        )

    def test_register_handler(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(),
        )

        self.assertEqual(
            self.processor.list_registered_handlers(),
            ["geometry.test"],
        )

    def test_register_handler_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "",
                lambda request, rule, context: make_result(),
            )

    def test_register_handler_rejects_non_callable(self):
        with self.assertRaises(ValueError):
            self.processor.register_handler(
                "geometry.test",
                "not callable",
            )

    def test_register_handler_rejects_duplicate(self):
        handler = lambda request, rule, context: make_result()

        self.processor.register_handler("geometry.test", handler)

        with self.assertRaises(ValueError):
            self.processor.register_handler("geometry.test", handler)

    def test_unregister_handler(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(),
        )

        self.assertTrue(
            self.processor.unregister_handler("geometry.test")
        )

        self.assertEqual(
            self.processor.list_registered_handlers(),
            [],
        )

    def test_unregister_unknown_handler_returns_false(self):
        self.assertFalse(
            self.processor.unregister_handler("unknown")
        )

    def test_execute_one_rule(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(),
        )

        results = self.processor.execute(
            self.request,
            [make_rule()],
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].rule_id, "GEO_001")
        self.assertEqual(results[0].status, "passed")

    def test_execute_multiple_rules(self):
        rules = [
            make_rule("GEO_001", validator="geometry.first"),
            make_rule("GEO_002", validator="geometry.second"),
        ]

        self.processor.register_handler(
            "geometry.first",
            lambda request, rule, context: make_result(
                rule_id=rule.rule_id
            ),
        )

        self.processor.register_handler(
            "geometry.second",
            lambda request, rule, context: make_result(
                rule_id=rule.rule_id
            ),
        )

        results = self.processor.execute(self.request, rules)

        self.assertEqual(
            [result.rule_id for result in results],
            ["GEO_001", "GEO_002"],
        )

    def test_disabled_rule_is_skipped(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(),
        )

        results = self.processor.execute(
            self.request,
            [make_rule(enabled=False)],
        )

        self.assertEqual(results, [])

    def test_rule_id_filter(self):
        rules = [
            make_rule("GEO_001", validator="geometry.first"),
            make_rule("GEO_002", validator="geometry.second"),
        ]

        self.processor.register_handler(
            "geometry.first",
            lambda request, rule, context: make_result(
                rule_id=rule.rule_id
            ),
        )

        self.processor.register_handler(
            "geometry.second",
            lambda request, rule, context: make_result(
                rule_id=rule.rule_id
            ),
        )

        request = ValidationRequest(
            target_version_id="VER_001",
            rule_ids=["GEO_002"],
        )

        results = self.processor.execute(request, rules)

        self.assertEqual(
            [result.rule_id for result in results],
            ["GEO_002"],
        )

    def test_category_filter(self):
        rules = [
            make_rule(
                "GEO_001",
                category="geometry",
                validator="geometry.test",
            ),
            make_rule(
                "RIG_001",
                category="rigging",
                validator="rigging.test",
            ),
        ]

        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(
                rule_id=rule.rule_id
            ),
        )

        self.processor.register_handler(
            "rigging.test",
            lambda request, rule, context: make_result(
                rule_id=rule.rule_id
            ),
        )

        request = ValidationRequest(
            target_version_id="VER_001",
            categories=["rigging"],
        )

        results = self.processor.execute(request, rules)

        self.assertEqual(
            [result.rule_id for result in results],
            ["RIG_001"],
        )

    def test_unregistered_handler_raises_error(self):
        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(
                self.request,
                [make_rule()],
            )

    def test_invalid_request_type_raises_error(self):
        with self.assertRaises(ValidationProcessingError):
            self.processor.execute({}, [])

    def test_invalid_rules_collection_raises_error(self):
        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(self.request, "invalid")

    def test_invalid_rule_type_raises_error(self):
        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(self.request, [{}])

    def test_duplicate_rule_ids_raise_error(self):
        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(
                self.request,
                [
                    make_rule("GEO_001"),
                    make_rule("GEO_001"),
                ],
            )

    def test_handler_exception_is_wrapped(self):
        def failing_handler(request, rule, context):
            raise RuntimeError("Handler failure")

        self.processor.register_handler(
            "geometry.test",
            failing_handler,
        )

        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(
                self.request,
                [make_rule()],
            )

    def test_handler_result_identity_is_validated(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(
                rule_id="OTHER_RULE"
            ),
        )

        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(
                self.request,
                [make_rule()],
            )

    def test_handler_result_severity_is_validated(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: make_result(
                severity="warning"
            ),
        )

        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(
                self.request,
                [make_rule(severity="error")],
            )

    def test_handler_must_return_validation_rule_result(self):
        self.processor.register_handler(
            "geometry.test",
            lambda request, rule, context: {},
        )

        with self.assertRaises(ValidationProcessingError):
            self.processor.execute(
                self.request,
                [make_rule()],
            )

    def test_handler_receives_copies(self):
        context = {"mesh": {"vertices": [1, 2, 3]}}

        def handler(request, rule, handler_context):
            handler_context["mesh"]["vertices"].append(4)

            return make_result()

        self.processor.register_handler("geometry.test", handler)

        self.processor.execute(
            self.request,
            [make_rule()],
            context,
        )

        self.assertEqual(
            context["mesh"]["vertices"],
            [1, 2, 3],
        )

    def test_rule_parameters_are_isolated(self):
        parameters = {"minimumCount": 10}

        rule = make_rule(parameters=parameters)

        parameters["minimumCount"] = 100

        self.assertEqual(
            rule.parameters["minimumCount"],
            10,
        )

    def test_empty_rule_list_returns_empty_results(self):
        results = self.processor.execute(
            self.request,
            [],
        )

        self.assertEqual(results, [])


class TestValidationRequest(unittest.TestCase):

    def test_target_version_is_required(self):
        with self.assertRaises(ValueError):
            ValidationRequest(target_version_id="")

    def test_rule_ids_are_normalized(self):
        request = ValidationRequest(
            target_version_id="VER_001",
            rule_ids=["GEO_001", "GEO_002"],
        )

        self.assertEqual(
            request.rule_ids,
            ("GEO_001", "GEO_002"),
        )

    def test_duplicate_rule_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            ValidationRequest(
                target_version_id="VER_001",
                rule_ids=["GEO_001", "GEO_001"],
            )

    def test_empty_category_is_rejected(self):
        with self.assertRaises(ValueError):
            ValidationRequest(
                target_version_id="VER_001",
                categories=[""],
            )

    def test_target_file_ids_are_normalized(self):
        request = ValidationRequest(
            target_version_id="VER_001",
            target_file_ids=["FILE_001"],
        )

        self.assertEqual(
            request.target_file_ids,
            ("FILE_001",),
        )


class TestValidationOutputValidator(unittest.TestCase):

    def test_valid_result(self):
        rule = make_rule()
        result = make_result()

        self.assertEqual(
            validate_validation_rule_result(result, rule),
            [],
        )

    def test_wrong_result_type(self):
        errors = validate_validation_rule_result(
            {},
            make_rule(),
        )

        self.assertTrue(errors)

    def test_wrong_rule_identity(self):
        errors = validate_validation_rule_result(
            make_result(rule_id="OTHER"),
            make_rule(),
        )

        self.assertTrue(
            any("rule ID" in error for error in errors)
        )

    def test_wrong_severity(self):
        errors = validate_validation_rule_result(
            make_result(severity="warning"),
            make_rule(severity="error"),
        )

        self.assertTrue(
            any("severity" in error for error in errors)
        )


if __name__ == "__main__":
    unittest.main()
