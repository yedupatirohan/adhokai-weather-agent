**ADHOKAI WEATHER ASSISTANT**

An AI-powered weather assistant that understands natural-language questions, automatically selects and calls a weather tool, retrieves real-time weather information, and generates human-readable responses using Google's Gemini API.

---

**FEATURES**

1. Natural-language weather queries.
2. Automatic Gemini function/tool calling.
3. Current weather information for cities worldwide.
4. Weather forecasts for up to 7 days.
5. Temperature, humidity, wind speed, precipitation, and weather conditions.
6. Handles unrelated questions without unnecessarily calling the weather API.
7. Input validation and API error handling.
8. Interactive command-line interface.

---

**TECH STACK**

Python 3.12

Google Gemini API (google-genai)

Open-Meteo Weather API

Requests

python-dotenv

---

**ARCHITECTURE**

1. User enters a natural-language question.
2. Gemini understands the question and determines whether the weather tool is required.
3. Gemini calls `get_weather` with the appropriate location and forecast duration.
4. The weather tool uses Open-Meteo geocoding and forecast APIs to retrieve actual weather data.
5. The structured tool result is returned to Gemini.
6. Gemini generates a clear natural-language response.

---

**PROJECT STRUCTURE**

```text
adhokai-weather-agent/
│
├── main.py
├── weather_tool.py
├── test_weather_tool.py
├── requirements.txt
├── .gitignore
└── README.md
```

---

**SETUP INSTRUCTIONS**

**1. Clone the repository**

```bash
git clone https://github.com/yedupatirohan/adhokai-weather-agent.git
cd adhokai-weather-agent
```

**2. Create and activate a virtual environment**

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure the Gemini API key**

Create a `.env` file in the project root and add the following configuration:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
```

Get your API key from Google AI Studio:

https://aistudio.google.com/apikey

**5. Run the application**

```bash
python main.py
```

---

**EXAMPLE USAGE**

**Current Weather**

```text
You: What's the weather in Hyderabad?

Assistant:

[Tool call] get_weather
[Tool result] Success

The current weather in Hyderabad is ...
```

**Weather Forecast**

```text
You: What's the weather in London for the next 3 days?

Assistant:

[Tool call] get_weather
[Tool result] Success

Here is the 3-day weather forecast for London...
```

**Unrelated Question**

```text
You: Explain Python inheritance with an example.

Assistant:

Inheritance is one of the core concepts of Object-Oriented Programming...
```

---

**TESTING**

Run the automated unit tests using:

```bash
python -m unittest -v test_weather_tool
```

All 7 automated tests pass.

The test suite covers input validation, successful weather responses, invalid locations, API timeouts, and connection errors.

---

**APIS USED**

Google Gemini API

https://ai.google.dev/gemini-api/docs

Open-Meteo API

https://open-meteo.com/

---

**SECURITY**

API keys are stored in environment variables and must not be committed to the repository. The `.env` file is excluded through `.gitignore`.

---

**AUTHOR**

**YEDUPATI ROHAN**

GitHub: https://github.com/yedupatirohan

LinkedIn: https://www.linkedin.com/in/yedupatirohan/