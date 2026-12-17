import unittest
from unittest.mock import Mock, patch

from app.agent.orchestrator import process_complaint


class ToolCallingLoopTests(unittest.TestCase):
    @patch("app.agent.orchestrator.client.models.generate_content")
    def test_agent_executes_only_the_function_it_calls(self, generate_content):
        function_call = Mock(name="function_call")
        function_call.name = "transaction_lookup"
        function_call.args = {"transaction_id": "TXN1002"}
        first = Mock()
        first.function_calls = [function_call]
        first.candidates = [Mock(content="model-tool-request")]
        final = Mock()
        final.function_calls = []
        final.text = """{
          "category": "UPI", "priority": "P1",
          "next_tool": "transaction_lookup",
          "reasoning": "A UPI payment is disputed.",
          "why": "The transaction status determines the next case action.",
          "confidence": 0.93,
          "audit_trace": ["UPI payment and transaction ID identified.", "Lookup result used for routing."]
        }"""
        generate_content.side_effect = [first, final]

        response = process_complaint(
            "Money was deducted but the recipient did not receive it.",
            transaction_id="TXN1002",
        )

        self.assertEqual(response.decision.next_tool, "transaction_lookup")
        self.assertTrue(response.tool_output["found"])
        self.assertEqual(len(generate_content.call_args_list), 2)
        self.assertEqual(response.reasoning_trace[1].tool_name, "transaction_lookup")


if __name__ == "__main__":
    unittest.main()
