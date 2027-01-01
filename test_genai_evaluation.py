import unittest
from unittest.mock import AsyncMock, patch

from google.genai import types

import main


class TestGenAIEvaluation(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.history = []

    def create_response(self, text=None, function_call=None):
        parts = []

        if function_call:
            parts.append(
                types.Part.from_function_call(
                    name=function_call["name"],
                    args=function_call["args"],
                )
            )

        elif text:
            parts.append(types.Part.from_text(text=text))

        content = types.Content(
            role="model",
            parts=parts,
        )

        return types.GenerateContentResponse(
            candidates=[
                types.Candidate(
                    content=content,
                    index=0,
                )
            ]
        )

    @patch.object(main.client.aio.models, "generate_content", new_callable=AsyncMock)
    async def test_normal_weather_response(self, mock_generate):
        mock_generate.return_value = self.create_response(
            text="The weather in Vijayawada is sunny."
        )

        answer = await main.ask_assistant(
            "What's the weather in Vijayawada?",
            self.history,
        )

        self.assertIn("sunny", answer.lower())
        self.assertEqual(mock_generate.await_count, 1)
        self.assertEqual(self.history[0].role, "user")

    @patch.object(main.client.aio.models, "generate_content", new_callable=AsyncMock)
    async def test_weather_tool_call(self, mock_generate):

        mock_generate.side_effect = [
            self.create_response(
                function_call={
                    "name": "get_weather",
                    "args": {
                        "location": "Vijayawada",
                        "forecast_days": 1,
                    },
                }
            ),
            self.create_response(
                text="The weather in Vijayawada is sunny."
            ),
        ]

        with patch.object(
            main,
            "execute_tool",
            return_value={
                "success": True,
                "location": "Vijayawada",
                "temperature": 30,
            },
        ) as mock_tool:

            answer = await main.ask_assistant(
                "What's the weather in Vijayawada?",
                self.history,
            )

        self.assertIn("sunny", answer.lower())
        mock_tool.assert_called_once()

        self.assertEqual(
            mock_tool.call_args.args[0].name,
            "get_weather",
        )

        self.assertEqual(mock_generate.await_count, 2)

    @patch.object(main.client.aio.models, "generate_content", new_callable=AsyncMock)
    async def test_weather_tool_error_is_returned_to_model(self, mock_generate):

        mock_generate.side_effect = [
            self.create_response(
                function_call={
                    "name": "get_weather",
                    "args": {
                        "location": "UnknownCity",
                    },
                }
            ),
            self.create_response(
                text="I couldn't find weather information for that city."
            ),
        ]

        with patch.object(
            main,
            "execute_tool",
            return_value={
                "success": False,
                "error": "City not found.",
            },
        ):

            answer = await main.ask_assistant(
                "What's the weather in UnknownCity?",
                self.history,
            )

        self.assertIn("couldn't find", answer.lower())
        self.assertEqual(mock_generate.await_count, 2)

    @patch.object(main.client.aio.models, "generate_content", new_callable=AsyncMock)
    async def test_gemini_api_failure_restores_history(self, mock_generate):

        mock_generate.side_effect = RuntimeError(
            "Gemini API unavailable"
        )

        self.history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text="Previous question")],
            )
        )

        original_history_length = len(self.history)

        with self.assertRaises(RuntimeError):
            await main.ask_assistant(
                "What's the weather in London?",
                self.history,
            )

        self.assertEqual(
            len(self.history),
            original_history_length,
        )

    @patch.object(main.client.aio.models, "generate_content", new_callable=AsyncMock)
    async def test_empty_gemini_response(self, mock_generate):

        mock_generate.return_value = types.GenerateContentResponse(
            candidates=[]
        )

        answer = await main.ask_assistant(
            "What's the weather in London?",
            self.history,
        )

        self.assertIn("couldn't generate", answer.lower())
        self.assertEqual(len(self.history), 0)

    @patch.object(main.client.aio.models, "generate_content", new_callable=AsyncMock)
    async def test_tool_call_limit(self, mock_generate):

        mock_generate.return_value = self.create_response(
            function_call={
                "name": "get_weather",
                "args": {
                    "location": "London",
                },
            }
        )

        with patch.object(
            main,
            "execute_tool",
            return_value={
                "success": True,
                "location": "London",
            },
        ):

            answer = await main.ask_assistant(
                "What's the weather in London?",
                self.history,
            )

        self.assertIn("maximum tool-call limit", answer.lower())
        self.assertEqual(mock_generate.await_count, 4)
        self.assertEqual(len(self.history), 0)


if __name__ == "__main__":
    unittest.main()
