
"""Coordinates validation execution, reporting, and history recording."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timezone

from Pipeline.Core.ValidationReport import ValidationReport
from Pipeline.Validation.ValidationHistoryRecorder import (
    ValidationHistoryRecorder,
)
from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationRule import ValidationRule
from Pipeline.Validation.ValidationRuleResult import ValidationRuleResult


@dataclass(frozen=True)
class ValidationExecutionResult:
    """Contains the outputs of one completed validation execution."""

    validation_id: str
    results: tuple
    report: ValidationReport
    history_record: dict


class ValidationExecutor:
    """Executes validation rules and records the resulting history."""

    def __init__(
        self,
        processor,
        history_recorder=None,
        validator_name="ValidationProcessor",
        clock=None,
    ):
        # Keep the processor and recorder replaceable for testing and integration.
        if not callable(getattr(processor, "execute", None)):
            raise ValueError("Processor must provide an execute method")

        if not isinstance(validator_name, str) or not validator_name.strip():
            raise ValueError("Validator name must be a non-empty string")

        self._processor = processor
        self._history_recorder = (
            history_recorder or ValidationHistoryRecorder()
        )
        self._validator_name = validator_name
        self._clock = clock or (
            lambda: datetime.now(timezone.utc)
        )

    def _timestamp(self):
        # Capture an aware UTC timestamp for the history record.
        value = self._clock()

        if not isinstance(value, datetime):
            raise ValueError("Clock must return a datetime")

        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)

        return value.isoformat().replace("+00:00", "Z")

    def _build_report(self, results, rules):
        # Resolve rule categories so report issues retain their source category.
        rules_by_id = {
            rule.rule_id: rule
            for rule in rules
            if isinstance(rule, ValidationRule)
        }

        report = ValidationReport()

        # Only failed and warning outcomes represent report issues.
        for result in results:
            if not isinstance(result, ValidationRuleResult):
                continue

            if result.status not in ("failed", "warning"):
                continue

            rule = rules_by_id.get(result.rule_id)
            category = (
                rule.category
                if rule is not None
                else "validation"
            )

            message = result.message or (
                "Rule '{}' reported status '{}'".format(
                    result.rule_id,
                    result.status,
                )
            )

            # Preserve the configured severity used by ValidationReport.
            report.add_issues(
                category,
                [message],
                severity=result.severity,
            )

        return report

    def execute(self, manifest, request, rules, context=None):
        """Run validation, append history, and return the execution result."""

        # Validate the public request boundary before starting the run.
        if not isinstance(manifest, dict):
            raise ValueError("Manifest must be an object")

        if not isinstance(request, ValidationRequest):
            raise ValueError("Request must be a ValidationRequest")

        if not isinstance(rules, (list, tuple)):
            raise ValueError("Rules must be a list or tuple")

        started_at = self._timestamp()

        try:
            # Delegate rule selection and handler execution to the processor.
            results = self._processor.execute(
                request,
                rules,
                context=context,
            )

            if not isinstance(results, list):
                raise TypeError(
                    "Validation processor must return a list of results"
                )

            # Capture completion time after all rules have finished.
            completed_at = self._timestamp()

            # Build the shared report from the returned rule outcomes.
            report = self._build_report(results, rules)

            # Append a validated history record to the manifest.
            history_record = self._history_recorder.record_validation(
                manifest=manifest,
                request=request,
                results=results,
                validator=self._validator_name,
                started_at=started_at,
                completed_at=completed_at,
            )

            return ValidationExecutionResult(
                validation_id=history_record["validationId"],
                results=tuple(deepcopy(results)),
                report=report,
                history_record=deepcopy(history_record),
            )

        except Exception:
            # Preserve failed execution attempts when the target references
            # are valid and a history record can still be written.
            try:
                completed_at = self._timestamp()

                self._history_recorder.record_validation(
                    manifest=manifest,
                    request=request,
                    results=[],
                    validator=self._validator_name,
                    started_at=started_at,
                    completed_at=completed_at,
                    status="Failed",
                )
            except Exception:
                # Never replace the original processor or execution exception
                # with a secondary history-recording exception.
                pass

            raise
