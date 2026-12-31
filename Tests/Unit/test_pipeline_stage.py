
import unittest

from Pipeline.Orchestration.PipelineStage import PipelineStage


class TestPipelineStage(unittest.TestCase):

    # Verify a valid stage retains its stable identifier.
    def test_initializes_stage(self):
        stage = PipelineStage("geometry", lambda context: "done")
        self.assertEqual(stage.stage_id, "geometry")

    # Verify execution passes the shared context to the handler.
    def test_executes_handler_with_context(self):
        received = {}

        def handler(context):
            received.update(context)
            return "completed"

        stage = PipelineStage("geometry", handler)
        context = {"asset_id": "CHR_001"}
        result = stage.execute(context)

        self.assertEqual(result, "completed")
        self.assertEqual(received, context)

    # Verify handler return values are passed through unchanged.
    def test_returns_handler_result(self):
        result_value = {"processed": True}
        stage = PipelineStage("materials", lambda context: result_value)
        self.assertIs(stage.execute({}), result_value)

    # Verify handler exceptions propagate to the orchestrator.
    def test_propagates_handler_exception(self):
        def handler(context):
            raise RuntimeError("stage failed")

        stage = PipelineStage("geometry", handler)
        with self.assertRaisesRegex(RuntimeError, "stage failed"):
            stage.execute({})

    # Verify invalid stage identifiers are rejected.
    def test_rejects_non_string_stage_id(self):
        with self.assertRaises(TypeError):
            PipelineStage(123, lambda context: None)

    def test_rejects_empty_stage_id(self):
        with self.assertRaises(ValueError):
            PipelineStage("  ", lambda context: None)

    # Verify non-callable handlers are rejected.
    def test_rejects_non_callable_handler(self):
        with self.assertRaises(TypeError):
            PipelineStage("geometry", None)

    # Verify execution requires the common context dictionary.
    def test_rejects_non_dictionary_context(self):
        stage = PipelineStage("geometry", lambda context: None)
        with self.assertRaises(TypeError):
            stage.execute(None)

    # Verify stage identifiers cannot be reassigned through the public API.
    def test_stage_id_is_read_only(self):
        stage = PipelineStage("geometry", lambda context: None)
        with self.assertRaises(AttributeError):
            stage.stage_id = "materials"


if __name__ == "__main__":
    unittest.main()
