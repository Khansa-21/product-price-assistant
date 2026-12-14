import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from product_assistant import ask_assistant, lookup_product_price


class LookupProductPriceTests(unittest.TestCase):
    def test_finds_product_without_case_sensitive_matching(self):
        result = lookup_product_price("dEsK lAmP")

        self.assertEqual(
            result,
            {
                "found": True,
                "name": "Desk Lamp",
                "price": 24.99,
                "currency": "USD",
            },
        )

    def test_returns_not_found_for_unknown_product(self):
        result = lookup_product_price("Unknown Item")

        self.assertFalse(result["found"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"})
    @patch("openai.OpenAI")
    def test_executes_tool_call_and_sends_result_back_to_model(self, openai_client):
        tool_call = SimpleNamespace(
            id="call-1",
            function=SimpleNamespace(
                name="lookup_product_price",
                arguments='{"product_name": "Desk Lamp"}',
            ),
        )
        tool_request = SimpleNamespace(
            tool_calls=[tool_call],
            content=None,
        )
        final_answer = SimpleNamespace(tool_calls=None, content="It costs $24.99 USD.")
        create = openai_client.return_value.chat.completions.create
        create.side_effect = [
            SimpleNamespace(choices=[SimpleNamespace(message=tool_request)]),
            SimpleNamespace(choices=[SimpleNamespace(message=final_answer)]),
        ]

        answer = ask_assistant("How much is a desk lamp?")

        self.assertEqual(answer, "It costs $24.99 USD.")
        self.assertEqual(create.call_count, 2)
        sent_tool_result = next(
            message
            for message in create.call_args_list[1].kwargs["messages"]
            if isinstance(message, dict) and message.get("role") == "tool"
        )
        self.assertEqual(sent_tool_result["role"], "tool")
        self.assertEqual(sent_tool_result["tool_call_id"], "call-1")
        self.assertIn('"price": 24.99', sent_tool_result["content"])


if __name__ == "__main__":
    unittest.main()
