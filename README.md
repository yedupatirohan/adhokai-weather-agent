\# AdhokAI Weather Assistant



An AI-powered weather assistant that understands natural-language questions, automatically selects and calls a weather tool, retrieves real-time weather information, and generates human-readable responses using Google's Gemini API.



\## Features



\- Natural-language weather queries.

\- Automatic Gemini function/tool calling.

\- Current weather information for cities worldwide.

\- Weather forecasts for up to 7 days.

\- Temperature, humidity, wind speed, precipitation, and weather conditions.

\- Handles unrelated questions without unnecessarily calling the weather API.

\- Input validation and API error handling.

\- Interactive command-line interface.



\## Tech Stack



\- Python 3.12

\- Google Gemini API (`google-genai`)

\- Open-Meteo Weather API

\- Requests

\- python-dotenv



\## Architecture



1\. User enters a natural-language question.

2\. Gemini understands the question and determines whether the weather tool is required.

3\. Gemini calls `get\_weather` with the appropriate location and forecast duration.

4\. The weather tool uses Open-Meteo geocoding and forecast APIs to retrieve actual weather data.

5\. The structured tool result is returned to Gemini.

6\. Gemini generates a clear natural-language response.



\## Project Structure



```text

adhokai-weather-agent/

├── main.py

├── weather\_tool.py

├── requirements.txt

├── .env

├── .gitignore

└── README.md

```



\## Setup Instructions



\### 1. Clone the repository



```bash

git clone https://github.com/yedupatirohan/adhokai-weather-agent.git

cd adhokai-weather-agent

```



\### 2. Create and activate a virtual environment



```bash

python -m venv venv

```



Windows PowerShell:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



\### 3. Install dependencies



```bash

pip install -r requirements.txt

```



\### 4. Configure the Gemini API key



Create a `.env` file in the project root:



```env

GEMINI\_API\_KEY=your\_gemini\_api\_key

GEMINI\_MODEL=gemini-3.8-flash

```



Get an API key from \[Google AI Studio](https://aistudio.google.com/apikey).



\### 5. Run the application



```bash

python main.py

```



\## Example Usage



\*\*Current weather\*\*



```text

You: What's the weather in Hyderabad?



Assistant:

\[Tool call] get\_weather

\[Tool result] Success



The current weather in Hyderabad is ...

```



\*\*Weather forecast\*\*



```text

You: What's the weather in London for the next 3 days?



Assistant:

\[Tool call] get\_weather

\[Tool result] Success



Here is the 3-day weather forecast for London...

```



\*\*Unrelated question\*\*



```text

You: Explain Python inheritance with an example.



Assistant:

Inheritance is one of the core concepts of Object-Oriented Programming...

```



\## APIs Used



\- \[Google Gemini API](https://ai.google.dev/gemini-api/docs)

\- \[Open-Meteo API](https://open-meteo.com/)



\## Security



API keys are stored in environment variables and must not be committed to the repository. The `.env` file is excluded through `.gitignore`.



\## Author



\*\*Yedupati Rohan\*\*



\- GitHub: https://github.com/yedupatirohan

\- LinkedIn: https://www.linkedin.com/in/yedupatirohan/



