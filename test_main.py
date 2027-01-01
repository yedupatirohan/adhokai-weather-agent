import unittest
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock
from contextlib import redirect_stdout
from io import StringIO

import main


class TestAssistant(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.history = []

    @patch(
        "main.client.aio.models.generate_content",
        new_callable=AsyncMock,
    )
    async def test_successful_assistant_response(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(role="model", parts=[])
                )
            ],
            function_calls=[],
            text="The weather in Vijayawada is clear.",
        )

        result = await main.ask_assistant(
            "What's the weather in Vijayawada?",
            self.history,
        )

        self.assertEqual(
            result,
            "The weather in Vijayawada is clear.",
        )
        self.assertEqual(len(self.history), 2)
        mock_generate.assert_awaited_once()

    @patch(
        "main.client.aio.models.generate_content",
        new_callable=AsyncMock,
    )
    async def test_api_failure_restores_conversation_history(
        self,
        mock_generate,
    ):
        mock_generate.side_effect = RuntimeError("API unavailable")

        with self.assertRaises(RuntimeError):
            await main.ask_assistant("Hello", self.history)

        self.assertEqual(self.history, [])

    @patch(
        "main.client.aio.models.generate_content",
        new_callable=AsyncMock,
    )
    async def test_empty_gemini_response(self, mock_generate):
        mock_generate.return_value = SimpleNamespace(
            candidates=[],
            function_calls=[],
            text=None,
        )

        result = await main.ask_assistant("Hello", self.history)

        self.assertEqual(
            result,
            "I couldn't generate a response. Please try again.",
        )
        self.assertEqual(self.history, [])

    @patch("main.get_weather")
    def test_successful_tool_execution(self, mock_weather):
        expected = {
            "success": True,
            "location": {"resolved_name": "Vijayawada"},
        }
        mock_weather.return_value = expected

        function_call = SimpleNamespace(
            name="get_weather",
            args={"location": "Vijayawada"},
        )

        result = main.execute_tool(function_call)

        self.assertEqual(result, expected)
        mock_weather.assert_called_once_with(location="Vijayawada")

    def test_unknown_tool(self):
        function_call = SimpleNamespace(
            name="unknown_tool",
            args={},
        )

        result = main.execute_tool(function_call)

        self.assertFalse(result["success"])
        self.assertIn("Unknown tool", result["error"])

    @patch("main.get_weather")
    def test_invalid_tool_arguments(self, mock_weather):
        mock_weather.side_effect = TypeError("Invalid arguments")

        function_call = SimpleNamespace(
            name="get_weather",
            args={"invalid_argument": "value"},
        )

        result = main.execute_tool(function_call)

        self.assertFalse(result["success"])
        self.assertIn("Invalid arguments", result["error"])

    @patch("main.get_weather")
    def test_unexpected_tool_error(self, mock_weather):
        mock_weather.side_effect = RuntimeError("Service unavailable")

        function_call = SimpleNamespace(
            name="get_weather",
            args={"location": "Vijayawada"},
        )

        result = main.execute_tool(function_call)

        self.assertFalse(result["success"])
        self.assertIn("Weather tool execution failed", result["error"])

    @patch("main.execute_tool")
    @patch(
        "main.client.aio.models.generate_content",
        new_callable=AsyncMock,
    )
    async def test_assistant_tool_call_round_trip(
        self,
        mock_generate,
        mock_execute_tool,
    ):
        mock_execute_tool.return_value = {
            "success": True,
            "weather": "Clear sky",
        }

        tool_call = SimpleNamespace(
            name="get_weather",
            args={"location": "Vijayawada"},
        )

        tool_response = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(role="model", parts=[])
                )
            ],
            function_calls=[tool_call],
            text=None,
        )

        final_response = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(role="model", parts=[])
                )
            ],
            function_calls=[],
            text="The weather is clear.",
        )

        mock_generate.side_effect = [
            tool_response,
            final_response,
        ]

        with redirect_stdout(StringIO()):
            result = await main.ask_assistant(
                "What's the weather in Vijayawada?",
                self.history,
            )

        self.assertEqual(result, "The weather is clear.")
        self.assertEqual(mock_generate.await_count, 2)
        mock_execute_tool.assert_called_once_with(tool_call)
        self.assertEqual(len(self.history), 4)


if __name__ == "__main__":
    unittest.main()
