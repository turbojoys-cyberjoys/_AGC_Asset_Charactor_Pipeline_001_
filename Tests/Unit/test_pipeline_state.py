
import unittest

from Pipeline.Core.PipelineState import PipelineState


class TestPipelineState(unittest.TestCase):

    # Verify the complete set of runtime execution states.
    def test_defines_expected_states(self):
        self.assertEqual(
            [state.value for state in PipelineState],
            [
                "Pending",
                "Queued",
                "Running",
                "Succeeded",
                "Failed",
                "Cancelled",
            ],
        )

    # Verify that only the three completed outcomes are terminal.
    def test_identifies_terminal_states(self):
        for state in (
            PipelineState.SUCCEEDED,
            PipelineState.FAILED,
            PipelineState.CANCELLED,
        ):
            with self.subTest(state=state):
                self.assertTrue(state.is_terminal)

        for state in (
            PipelineState.PENDING,
            PipelineState.QUEUED,
            PipelineState.RUNNING,
        ):
            with self.subTest(state=state):
                self.assertFalse(state.is_terminal)

    # Verify each permitted forward transition.
    def test_accepts_permitted_transitions(self):
        transitions = [
            (PipelineState.PENDING, PipelineState.QUEUED),
            (PipelineState.PENDING, PipelineState.CANCELLED),
            (PipelineState.QUEUED, PipelineState.RUNNING),
            (PipelineState.QUEUED, PipelineState.CANCELLED),
            (PipelineState.RUNNING, PipelineState.SUCCEEDED),
            (PipelineState.RUNNING, PipelineState.FAILED),
            (PipelineState.RUNNING, PipelineState.CANCELLED),
        ]

        for current, target in transitions:
            with self.subTest(current=current, target=target):
                self.assertTrue(current.can_transition_to(target))
                current.validate_transition_to(target)

    # Verify backward, skipped, and terminal-state transitions are rejected.
    def test_rejects_invalid_transitions(self):
        transitions = [
            (PipelineState.PENDING, PipelineState.RUNNING),
            (PipelineState.QUEUED, PipelineState.PENDING),
            (PipelineState.RUNNING, PipelineState.QUEUED),
            (PipelineState.SUCCEEDED, PipelineState.RUNNING),
            (PipelineState.FAILED, PipelineState.QUEUED),
            (PipelineState.CANCELLED, PipelineState.PENDING),
        ]

        for current, target in transitions:
            with self.subTest(current=current, target=target):
                self.assertFalse(current.can_transition_to(target))
                with self.assertRaises(ValueError):
                    current.validate_transition_to(target)

    # Verify unsupported target types are handled explicitly.
    def test_rejects_non_state_transition_target(self):
        self.assertFalse(
            PipelineState.PENDING.can_transition_to("Queued")
        )
        with self.assertRaises(TypeError):
            PipelineState.PENDING.validate_transition_to("Queued")


if __name__ == "__main__":
    unittest.main()
