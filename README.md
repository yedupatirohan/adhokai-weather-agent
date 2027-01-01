# Atmos AI — AI Weather Assistant

An AI-powered conversational weather application built using Google's Gemini API and function calling. It understands natural-language questions, retrieves real-time weather information and forecasts through Open-Meteo, and generates contextual responses.

Atmos AI combines a React frontend, asynchronous FastAPI backend, and SQLite persistence to provide an interactive weather assistant with multi-session conversation history.

## Features

### AI Weather Assistant
- Natural-language weather queries.
- Gemini function calling for automatic weather tool selection.
- Weather information for cities worldwide.
- Weather forecasts for up to 7 days.
- Context-aware follow-up questions.
- Handles unrelated questions without unnecessarily calling the weather API.
- Clear error messages for invalid locations and API failures.

### React Frontend
- Modern, responsive conversational interface.
- Start new conversations.
- View recent conversations.
- Restore previously saved conversations.
- Continue existing conversations with contextual follow-ups.
- Persistent conversation history across browser refreshes.
- Suggested weather prompts for quick interactions.
- Loading states and API error handling.

### FastAPI Backend
- Asynchronous REST API.
- Persistent conversation storage using SQLite.
- Multiple independent conversation sessions.
- Conversation listing and retrieval.
- Session deletion.
- Per-session concurrency protection.
- Request validation and structured error handling.
- Rate limiting on the chat endpoint.
- Request ID tracking and application logging.

### Reliability and Testing
- Input validation for locations and forecast duration.
- Graceful handling of API timeouts and connection failures.
- Handling of malformed and incomplete API responses.
- Gemini API failure handling.
- Automated backend tests covering weather tools, assistant workflows, API endpoints, and GenAI evaluations.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.12, JavaScript |
| AI Model | Google Gemini API |
| AI Integration | Gemini Function Calling |
| Frontend | React.js |
| Frontend Tooling | Vite |
| UI Icons | Lucide React |
| Backend | FastAPI |
| ASGI Server | Uvicorn |
| Weather Data | Open-Meteo API |
| Database | SQLite |
| Data Validation | Pydantic |
| Rate Limiting | SlowAPI |
| HTTP Communication | Requests, HTTPX |
| Environment Configuration | python-dotenv |
| Testing | Python unittest, FastAPI TestClient |

## Architecture

```text
                 USER
                  |
                  v
          REACT FRONTEND
                  |
             REST API
                  |
                  v
          FASTAPI BACKEND
                  |
          SESSION MANAGEMENT
                  |
                  v
          SQLITE DATABASE
          (Conversation History)
                  |
                  v
             GEMINI API
                  |
          FUNCTION CALLING
                  |
                  v
             WEATHER TOOL
                  |
                  v
            OPEN-METEO API
                  |
                  v
          WEATHER RESPONSE
                  |
                  v
          GEMINI AI RESPONSE
                  |
                  v
             REACT UI
```

### Conversation Workflow

1. User submits a natural-language weather question through the React interface.
2. The frontend sends the question and session ID to the FastAPI `/chat` endpoint.
3. FastAPI validates the request and identifies the conversation session.
4. Previous conversation history is loaded from SQLite.
5. Gemini interprets the question and invokes the weather function when required.
6. The weather tool retrieves the requested information from Open-Meteo.
7. Gemini generates a contextual response.
8. Updated conversation history is saved to SQLite.
9. The response and session ID are returned to the frontend.

### Conversation Persistence

- Every conversation receives a unique session ID.
- Conversation titles are generated from the initial user message.
- Recent conversations can be listed and reopened.
- Previous messages are restored from SQLite.
- Follow-up questions continue within the selected session.
- Starting a new conversation does not delete previous conversations.
- Conversation history remains available after browser refreshes.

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
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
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

Note: `.env`, the SQLite database, virtual environment, `node_modules`, and frontend build output are local/generated files excluded from Git.

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/yedupatirohan/ai-weather-assistant.git
cd ai-weather-assistant
```

### 2. Set up the Python backend

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
```

Get your API key from [Google AI Studio](https://aistudio.google.com/apikey).

Never commit your `.env` file or expose your API key.

### 4. Set up the React frontend

Open another terminal:

```bash
cd frontend
npm install
```

## Running the Application

The frontend and backend run separately during local development.

### 1. Start the FastAPI backend

From the project root:

```powershell
.\venv\Scripts\Activate.ps1
python -m uvicorn api.server:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 2. Start the React frontend

From the frontend directory:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

The React application communicates with the FastAPI backend through REST endpoints.

### 3. Run the CLI version (Optional)

From the project root:

```bash
python main.py
```

The CLI supports conversational weather queries, follow-up questions, and session reset.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | API health check |
| POST | `/chat` | Send a conversational question |
| GET | `/conversations` | List recent conversations |
| GET | `/conversations/{session_id}` | Retrieve a conversation |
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
  "answer": "The weather in Hyderabad is ..."
}
```

For follow-up questions, send the returned `session_id` with the next request.

### List Conversations

**GET** `/conversations?limit=20`

Returns recent conversations, including their session IDs and titles.

### Retrieve Conversation

**GET** `/conversations/{session_id}`

Returns the selected conversation and its saved messages.

### Delete Conversation

**DELETE** `/sessions/{session_id}`

Deletes the specified conversation history.

## Testing

Run the complete backend test suite:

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

**Latest verified backend test results: 43 tests passing.**

| Test Module | Tests |
|---|---:|
| Weather tool | 14 |
| Assistant | 8 |
| FastAPI | 15 |
| GenAI evaluation | 6 |
| **Total** | **43** |

The GenAI evaluation tests use mocked Gemini responses to verify application behavior without requiring live API calls.

### Frontend Production Build

From the frontend directory:

```bash
npm run build
```

The production build generates optimized static assets in the `frontend/dist` directory.

Latest verified frontend build: successful.

## Security and Reliability

- API keys are stored in environment variables.
- `.env`, SQLite database files, and virtual environments are excluded through `.gitignore`.
- Input validation prevents invalid requests.
- Rate limiting protects the chat endpoint.
- Session-level locks protect concurrent conversation updates.
- SQLite connections are properly managed.
- Application logs include request IDs and execution details.
- API errors are handled with appropriate HTTP responses.
- CORS is configured for local frontend development.

## Future Improvements

- Docker containerization.
- Cloud deployment.
- Additional AI evaluation scenarios.
- Enhanced weather visualizations and forecast comparisons.

## APIs and Documentation

- [Google Gemini API](https://ai.google.dev/gemini-api/docs)
- [Open-Meteo Weather API](https://open-meteo.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)

## Author

**Yedupati Rohan**

- GitHub: https://github.com/yedupatirohan
- LinkedIn: https://www.linkedin.com/in/yedupatirohan/