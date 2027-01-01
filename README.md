# AI Weather Assistant

An AI-powered conversational weather application built using Google's Gemini API and function calling. It understands natural-language questions, retrieves weather information through Open-Meteo, and generates contextual responses.

The application includes an asynchronous FastAPI backend, persistent conversation history using SQLite, session management, request monitoring, rate limiting, and automated tests.

## Features

### AI Assistant
- Natural-language weather queries.
- Gemini function calling for automatic weather tool selection.
- Current weather information for cities worldwide.
- Weather forecasts for up to 7 days.
- Conversational context and follow-up questions.
- Handles unrelated questions without unnecessarily calling the weather API.

### Backend API
- Asynchronous FastAPI application.
- REST API for conversational interactions.
- Persistent conversation history using SQLite.
- Multiple independent conversation sessions.
- Session reset functionality.
- Per-session concurrency protection.
- Request validation and structured error handling.
- Rate limiting to protect the chat endpoint.
- Request ID tracking and application logging.

### Reliability and Testing
- Input validation for locations and forecast duration.
- Graceful handling of API timeouts and connection failures.
- Handling of malformed and incomplete API responses.
- Gemini API failure handling.
- Automated tests for assistant, API, weather tool, and GenAI workflows.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python 3.12 |
| AI Model | Google Gemini API |
| AI Integration | Gemini Function Calling |
| Backend | FastAPI |
| Server | Uvicorn |
| Weather Data | Open-Meteo API |
| Database | SQLite |
| Data Validation | Pydantic |
| Rate Limiting | SlowAPI |
| HTTP Requests | Requests, HTTPX |
| Environment Configuration | python-dotenv |
| Testing | Python unittest, FastAPI TestClient |

## Architecture

The application provides two ways to interact with the AI assistant.

### 1. CLI Workflow

1. User enters a natural-language question.
2. Gemini interprets the question.
3. Gemini determines whether the weather tool is required.
4. Gemini calls the `get_weather` function when necessary.
5. The weather tool retrieves information from Open-Meteo.
6. The structured result is returned to Gemini.
7. Gemini generates a human-readable response.

### 2. REST API Workflow

1. Client sends a question to the FastAPI `/chat` endpoint.
2. FastAPI validates the request.
3. A session ID identifies the conversation.
4. Previous conversation history is loaded from SQLite.
5. Gemini processes the question and invokes the weather tool when required.
6. Updated conversation history is saved to SQLite.
7. FastAPI returns the assistant response and session ID.

## Project Structure

```text
ai-weather-assistant/
│
├── api/
│   ├── __init__.py
│   ├── schemas.py
│   ├── server.py
│   └── test_api.py
│
├── database/
│   ├── __init__.py
│   └── conversation_store.py
│
├── main.py
├── weather_tool.py
├── test_weather_tool.py
├── test_main.py
├── test_genai_evaluation.py
├── requirements.txt
├── .gitignore
└── README.md
```

Note: `.env`, the SQLite database, and the virtual environment are local files excluded from Git.

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/yedupatirohan/ai-weather-assistant.git
cd ai-weather-assistant
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
```

Get your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

Never commit your `.env` file or expose your API key.

## Running the Application

### Option 1: Command-Line Interface

```bash
python main.py
```

The CLI supports conversational interactions, follow-up questions, and session reset.

### Option 2: FastAPI Backend

Start the API server:

```bash
uvicorn api.server:app --reload
```

The server runs locally at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Health check |
| POST | `/chat` | Send a conversational question |
| DELETE | `/sessions/{session_id}` | Delete a conversation session |

### Chat Endpoint

**POST** `/chat`

Request:

```json
{
  "question": "What is the weather in Hyderabad?",
  "session_id": null
}
```

Response:

```json
{
  "session_id": "generated-session-id",
  "answer": "The current weather in Hyderabad is ..."
}
```

For follow-up questions, send the returned `session_id` with the next request.

### Reset Conversation

**DELETE** `/sessions/{session_id}`

Deletes the specified conversation history.

## Testing

Run the complete automated test suite:

```bash
python -m unittest discover -v
```

Run individual test modules:

```bash
python -m unittest -v test_weather_tool
python -m unittest -v test_main
python -m unittest -v api.test_api
python -m unittest -v test_genai_evaluation
```

**Current test results: 43 tests passing.**

| Test Module | Tests |
|---|---:|
| Weather tool | 14 |
| Assistant | 8 |
| FastAPI | 15 |
| GenAI evaluation | 6 |
| **Total** | **43** |

The GenAI evaluation tests use mocked Gemini responses to verify application behavior without requiring live API calls.

## Security and Reliability

- API keys are stored in environment variables.
- `.env` and SQLite database files are excluded through `.gitignore`.
- Input validation prevents invalid requests.
- Rate limiting protects the chat endpoint.
- Session-level locks prevent concurrent requests from corrupting conversation history.
- SQLite connections are properly managed.
- Application logs include request IDs and execution details.
- API errors are handled with appropriate HTTP responses.

## Future Improvements

- React.js frontend for conversational interaction.
- Improved conversation history interface.
- Docker containerization.
- Cloud deployment.
- Additional AI evaluation scenarios.

## APIs Used

- [Google Gemini API](https://ai.google.dev/gemini-api/docs)
- [Open-Meteo Weather API](https://open-meteo.com/)

## Author

**Yedupati Rohan**

- GitHub: https://github.com/yedupatirohan
- LinkedIn: https://www.linkedin.com/in/yedupatirohan/