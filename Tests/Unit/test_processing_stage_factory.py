
"""Unit tests for processing stage adapter construction and execution."""

import unittest

from Pipeline.Orchestration.ProcessingStageFactory import (
    create_processing_stage,
)


class FakeProcessingExecutor:
    """Capture calls made by the processing stage adapter."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def process(self, manifest, request, **kwargs):
        # Preserve the exact arguments supplied by the adapter.
        self.calls.append({
            "manifest": manifest,
            "request": request,
            "kwargs": kwargs,
        })

        if self.error is not None:
            raise self.error

        return self.result


class TestProcessingStageFactory(unittest.TestCase):
    """Verify the adapter delegates to existing processing executors."""

    def setUp(self):
        # Prepare a representative shared pipeline context.
        self.manifest = {
            "files": [],
            "production": {
                "processingHistory": [],
            },
        }
        self.context = {
            "manifest": self.manifest,
            "asset_root": "CharacterAsset",
            "stage_results": {},
        }
        self.request = object()
        self.result = object()
        self.executor = FakeProcessingExecutor(result=self.result)

    def _create_stage(self, **overrides):
        # Keep the common valid configuration consistent across tests.
        arguments = {
            "stage_id": "GeometryProcessing",
            "executor": self.executor,
            "request_factory": lambda context: self.request,
        }
        arguments.update(overrides)
        return create_processing_stage(**arguments)

    def test_creates_stage_with_requested_identifier(self):
        stage = self._create_stage()

        self.assertEqual(stage.stage_id, "GeometryProcessing")

    def test_delegates_manifest_and_request_to_executor(self):
        stage = self._create_stage()

        stage.execute(self.context)

        self.assertEqual(len(self.executor.calls), 1)
        self.assertIs(
            self.executor.calls[0]["manifest"],
            self.manifest,
        )
        self.assertIs(
            self.executor.calls[0]["request"],
            self.request,
        )

    def test_returns_executor_result(self):
        stage = self._create_stage()

        result = stage.execute(self.context)

        self.assertIs(result, self.result)

    def test_default_executor_arguments_are_empty(self):
        stage = self._create_stage()

        stage.execute(self.context)

        self.assertEqual(
            self.executor.calls[0]["kwargs"],
            {},
        )

    def test_request_factory_receives_pipeline_context(self):
        received = []

        def request_factory(context):
            received.append(context)
            return self.request

        stage = self._create_stage(
            request_factory=request_factory,
        )
        stage.execute(self.context)

        self.assertEqual(received, [self.context])

    def test_executor_kwargs_factory_receives_context_and_request(self):
        received = []

        def kwargs_factory(context, request):
            received.append((context, request))
            return {"processing_id": "PROCESS-001"}

        stage = self._create_stage(
            executor_kwargs_factory=kwargs_factory,
        )
        stage.execute(self.context)

        self.assertEqual(
            received,
            [(self.context, self.request)],
        )

    def test_passes_executor_specific_keyword_arguments(self):
        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: {
                "input_file_ids": ["FILE-001"],
                "output_file_records": [],
                "processing_id": "PROCESS-001",
            },
        )

        stage.execute(self.context)

        self.assertEqual(
            self.executor.calls[0]["kwargs"],
            {
                "input_file_ids": ["FILE-001"],
                "output_file_records": [],
                "processing_id": "PROCESS-001",
            },
        )

    def test_supports_output_file_records_only(self):
        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: {
                "output_file_records": [],
            },
        )

        stage.execute(self.context)

        self.assertEqual(
            self.executor.calls[0]["kwargs"],
            {"output_file_records": []},
        )

    def test_does_not_mutate_factory_keyword_arguments(self):
        supplied_kwargs = {
            "input_file_ids": ["FILE-001"],
        }

        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: supplied_kwargs,
        )
        stage.execute(self.context)

        self.assertEqual(
            supplied_kwargs,
            {"input_file_ids": ["FILE-001"]},
        )

    def test_rejects_non_string_stage_identifier(self):
        with self.assertRaises(TypeError):
            self._create_stage(stage_id=123)

    def test_rejects_empty_stage_identifier(self):
        with self.assertRaises(ValueError):
            self._create_stage(stage_id=" ")

    def test_rejects_executor_without_process_method(self):
        with self.assertRaises(TypeError):
            self._create_stage(executor=object())

    def test_rejects_missing_executor(self):
        with self.assertRaises(TypeError):
            self._create_stage(executor=None)

    def test_rejects_non_callable_request_factory(self):
        with self.assertRaises(TypeError):
            self._create_stage(request_factory=None)

    def test_rejects_non_callable_kwargs_factory(self):
        with self.assertRaises(TypeError):
            self._create_stage(executor_kwargs_factory="invalid")

    def test_rejects_non_dictionary_context(self):
        stage = self._create_stage()

        with self.assertRaises(TypeError):
            stage.execute(None)

    def test_rejects_missing_manifest(self):
        stage = self._create_stage()

        with self.assertRaises(ValueError):
            stage.execute({})

    def test_rejects_non_dictionary_manifest(self):
        stage = self._create_stage()
        context = {"manifest": []}

        with self.assertRaises(ValueError):
            stage.execute(context)

    def test_rejects_request_factory_returning_none(self):
        stage = self._create_stage(
            request_factory=lambda context: None,
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.executor.calls, [])

    def test_propagates_request_factory_exception(self):
        expected_error = RuntimeError("Request creation failed.")

        def request_factory(context):
            raise expected_error

        stage = self._create_stage(
            request_factory=request_factory,
        )

        with self.assertRaises(RuntimeError) as error:
            stage.execute(self.context)

        self.assertIs(error.exception, expected_error)
        self.assertEqual(self.executor.calls, [])

    def test_rejects_non_dictionary_executor_kwargs(self):
        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: [],
        )

        with self.assertRaises(TypeError):
            stage.execute(self.context)

        self.assertEqual(self.executor.calls, [])

    def test_rejects_manifest_override(self):
        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: {
                "manifest": {},
            },
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.executor.calls, [])

    def test_rejects_request_override(self):
        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: {
                "request": object(),
            },
        )

        with self.assertRaises(ValueError):
            stage.execute(self.context)

        self.assertEqual(self.executor.calls, [])

    def test_rejects_non_string_keyword_names(self):
        stage = self._create_stage(
            executor_kwargs_factory=lambda context, request: {
                123: "invalid",
            },
        )

        with self.assertRaises(TypeError):
            stage.execute(self.context)

        self.assertEqual(self.executor.calls, [])

    def test_propagates_executor_exception(self):
        expected_error = RuntimeError("Processing execution failed.")
        executor = FakeProcessingExecutor(error=expected_error)

        stage = self._create_stage(executor=executor)

        with self.assertRaises(RuntimeError) as error:
            stage.execute(self.context)

        self.assertIs(error.exception, expected_error)
        self.assertEqual(len(executor.calls), 1)

    def test_preserves_context_for_request_and_kwargs_factories(self):
        received = []

        def request_factory(context):
            received.append(("request", context))
            return self.request

        def kwargs_factory(context, request):
            received.append(("kwargs", context, request))
            return {}

        stage = self._create_stage(
            request_factory=request_factory,
            executor_kwargs_factory=kwargs_factory,
        )
        stage.execute(self.context)

        self.assertEqual(
            received,
            [
                ("request", self.context),
                ("kwargs", self.context, self.request),
            ],
        )


if __name__ == "__main__":
    unittest.main()
