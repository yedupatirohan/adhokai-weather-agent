import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from google.genai import types

import database.conversation_store as store
from api.server import app, limiter


client = TestClient(app)


class TestWeatherAPI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.database_patcher = patch.object(
            store,
            "DATABASE_PATH",
            Path(self.temp_dir.name) / "test_conversations.db",
        )

        self.database_patcher.start()
        store.init_db()

        # Reset rate-limit storage before every test.
        limiter.reset()

    def tearDown(self):
        limiter.reset()
        self.database_patcher.stop()
        self.temp_dir.cleanup()

    async def fake_assistant(self, question, history):
        history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=question)],
            )
        )

        answer = f"Mock response for: {question}"

        history.append(
            types.Content(
                role="model",
                parts=[types.Part.from_text(text=answer)],
            )
        )

        return answer

    def test_health_check(self):
        response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")

    @patch("api.server.ask_assistant")
    def test_create_new_session(self, mock_assistant):
        mock_assistant.side_effect = self.fake_assistant

        response = client.post(
            "/chat",
            json={"question": "What's the weather in Vijayawada?"},
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()
        session_id = data["session_id"]

        self.assertTrue(session_id)

        self.assertEqual(
            data["answer"],
            "Mock response for: What's the weather in Vijayawada?",
        )

        self.assertTrue(store.session_exists(session_id))

        saved_history = store.load_history(session_id)

        self.assertEqual(len(saved_history), 2)
        self.assertEqual(saved_history[0].role, "user")
        self.assertEqual(saved_history[1].role, "model")

        mock_assistant.assert_called_once()

    @patch("api.server.ask_assistant")
    def test_conversation_continuity(self, mock_assistant):
        mock_assistant.side_effect = self.fake_assistant

        first_response = client.post(
            "/chat",
            json={"question": "What's the weather in Vijayawada?"},
        )

        self.assertEqual(first_response.status_code, 200)

        session_id = first_response.json()["session_id"]

        second_response = client.post(
            "/chat",
            json={
                "question": "What about tomorrow?",
                "session_id": session_id,
            },
        )

        self.assertEqual(second_response.status_code, 200)

        self.assertEqual(
            second_response.json()["session_id"],
            session_id,
        )

        self.assertEqual(mock_assistant.call_count, 2)

        first_history = mock_assistant.call_args_list[0].args[1]
        second_history = mock_assistant.call_args_list[1].args[1]

        self.assertIsNot(first_history, second_history)
        self.assertEqual(len(second_history), 4)

        self.assertEqual(second_history[0].role, "user")
        self.assertEqual(
            second_history[0].parts[0].text,
            "What's the weather in Vijayawada?",
        )

        self.assertEqual(second_history[2].role, "user")
        self.assertEqual(
            second_history[2].parts[0].text,
            "What about tomorrow?",
        )

        saved_history = store.load_history(session_id)

        self.assertEqual(len(saved_history), 4)
        self.assertEqual(saved_history[-2].role, "user")
        self.assertEqual(
            saved_history[-2].parts[0].text,
            "What about tomorrow?",
        )

    @patch("api.server.ask_assistant")
    def test_session_isolation(self, mock_assistant):
        mock_assistant.side_effect = self.fake_assistant

        first_response = client.post(
            "/chat",
            json={"question": "Weather in Vijayawada?"},
        )

        second_response = client.post(
            "/chat",
            json={"question": "Weather in Hyderabad?"},
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        first_session = first_response.json()["session_id"]
        second_session = second_response.json()["session_id"]

        self.assertNotEqual(first_session, second_session)

        first_history = store.load_history(first_session)
        second_history = store.load_history(second_session)

        self.assertNotEqual(
            first_history[0].parts[0].text,
            second_history[0].parts[0].text,
        )

    @patch("api.server.ask_assistant")
    def test_persistent_conversation_history(self, mock_assistant):
        mock_assistant.side_effect = self.fake_assistant

        response = client.post(
            "/chat",
            json={"question": "Weather in London?"},
        )

        self.assertEqual(response.status_code, 200)

        session_id = response.json()["session_id"]

        restored_history = store.load_history(session_id)

        self.assertIsNotNone(restored_history)
        self.assertEqual(len(restored_history), 2)
        self.assertEqual(restored_history[0].role, "user")

        self.assertEqual(
            restored_history[0].parts[0].text,
            "Weather in London?",
        )

    @patch("api.server.ask_assistant")
    def test_concurrent_requests_preserve_history(self, mock_assistant):

        async def delayed_assistant(question, history):
            await asyncio.sleep(0.1)

            history.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=question)],
                )
            )

            answer = f"Mock response for: {question}"

            history.append(
                types.Content(
                    role="model",
                    parts=[types.Part.from_text(text=answer)],
                )
            )

            return answer

        mock_assistant.side_effect = delayed_assistant

        async def run_concurrent_requests():

            transport = httpx.ASGITransport(app=app)

            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://testserver",
                timeout=10.0,
            ) as async_client:

                initial_response = await async_client.post(
                    "/chat",
                    json={"question": "Weather in Vijayawada?"},
                )

                self.assertEqual(initial_response.status_code, 200)

                session_id = initial_response.json()["session_id"]

                first_response, second_response = await asyncio.gather(
                    async_client.post(
                        "/chat",
                        json={
                            "question": "What about tomorrow?",
                            "session_id": session_id,
                        },
                    ),
                    async_client.post(
                        "/chat",
                        json={
                            "question": "And what about the weekend?",
                            "session_id": session_id,
                        },
                    ),
                )

                return (
                    session_id,
                    first_response,
                    second_response,
                )

        (
            session_id,
            first_response,
            second_response,
        ) = asyncio.run(run_concurrent_requests())

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        saved_history = store.load_history(session_id)

        self.assertEqual(len(saved_history), 6)

        saved_questions = [
            saved_history[index].parts[0].text
            for index in range(0, len(saved_history), 2)
        ]

        self.assertIn("Weather in Vijayawada?", saved_questions)
        self.assertIn("What about tomorrow?", saved_questions)
        self.assertIn("And what about the weekend?", saved_questions)

        self.assertEqual(mock_assistant.call_count, 3)

    def test_invalid_session(self):
        response = client.post(
            "/chat",
            json={
                "question": "What about tomorrow?",
                "session_id": "invalid-session-id",
            },
        )

        self.assertEqual(response.status_code, 404)

        self.assertIn(
            "not found",
            response.json()["detail"].lower(),
        )

    def test_empty_question(self):
        response = client.post(
            "/chat",
            json={"question": "   "},
        )

        self.assertEqual(response.status_code, 422)

    def test_missing_question(self):
        response = client.post(
            "/chat",
            json={},
        )

        self.assertEqual(response.status_code, 422)

    def test_question_exceeds_maximum_length(self):
        response = client.post(
            "/chat",
            json={"question": "a" * 2001},
        )

        self.assertEqual(response.status_code, 422)

    @patch("api.server.ask_assistant")
    def test_assistant_error_handling(self, mock_assistant):
        mock_assistant.side_effect = RuntimeError(
            "Gemini API unavailable"
        )

        response = client.post(
            "/chat",
            json={"question": "What's the weather in London?"},
        )

        self.assertEqual(response.status_code, 502)

        self.assertIn(
            "could not process",
            response.json()["detail"].lower(),
        )

    @patch("api.server.ask_assistant")
    def test_chat_rate_limit(self, mock_assistant):
        mock_assistant.side_effect = self.fake_assistant

        # The configured production limit is 10 requests per minute.
        for index in range(10):
            response = client.post(
                "/chat",
                json={"question": f"Weather request {index}"},
            )

            self.assertEqual(
                response.status_code,
                200,
                f"Request {index + 1} unexpectedly failed.",
            )

        # The 11th request from the same client should be rejected.
        blocked_response = client.post(
            "/chat",
            json={"question": "One more weather request"},
        )

        self.assertEqual(blocked_response.status_code, 429)

    def test_root_endpoint(self):
        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")

    @patch("api.server.ask_assistant")
    def test_reset_session(self, mock_assistant):
        mock_assistant.side_effect = self.fake_assistant

        response = client.post(
            "/chat",
            json={"question": "Weather in Vijayawada?"},
        )

        self.assertEqual(response.status_code, 200)

        session_id = response.json()["session_id"]

        self.assertTrue(store.session_exists(session_id))

        reset_response = client.delete(
            f"/sessions/{session_id}"
        )

        self.assertEqual(reset_response.status_code, 200)

        self.assertEqual(
            reset_response.json()["message"],
            "Conversation session cleared.",
        )

        self.assertFalse(store.session_exists(session_id))

    def test_reset_invalid_session(self):
        response = client.delete(
            "/sessions/invalid-session"
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
