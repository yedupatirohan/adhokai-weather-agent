import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from weather_tool import get_weather


load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Add your API key to the .env file."
    )

client = genai.Client(api_key=API_KEY)


weather_declaration = types.FunctionDeclaration(
    name="get_weather",
    description=(
        "Fetch real current weather and daily forecast information for a city. "
        "Use this tool when the user asks about current weather, temperature, "
        "rain, humidity, wind, or weather forecasts."
    ),
    parameters_json_schema={
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "City name, such as Hyderabad, Vijayawada, or London.",
            },
            "forecast_days": {
                "type": "integer",
                "description": (
                    "Number of forecast days from 1 to 7. "
                    "Use 1 for current weather and 2 for today and tomorrow."
                ),
            },
        },
        "required": ["location"],
    },
)

weather_tool = types.Tool(
    function_declarations=[weather_declaration]
)

generation_config = types.GenerateContentConfig(
    tools=[weather_tool],
    system_instruction=(
        "You are a helpful weather assistant. "
        "Use get_weather whenever the user asks about weather, temperature, "
        "rain, humidity, wind, or forecasts. "
        "Never invent weather information. "
        "For tomorrow, request 2 forecast days and use the second entry. "
        "For multi-day forecasts, use the returned daily forecast entries. "
        "If the tool returns an error, explain it clearly. "
        "For unrelated questions, answer normally without calling the tool. "
        "Keep responses clear, friendly, and concise. "
        "Include locations and units in weather answers."
    ),
)


def execute_tool(function_call):
    """Validate and execute a model-requested function."""

    if function_call.name != "get_weather":
        return {
            "success": False,
            "error": f"Unknown tool: {function_call.name}",
        }

    arguments = dict(function_call.args or {})

    try:
        return get_weather(**arguments)
    except TypeError:
        return {
            "success": False,
            "error": "Invalid arguments provided to the weather tool.",
        }


def ask_assistant(question: str) -> str:
    """Send a question to Gemini and handle function calls."""

    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)],
        )
    ]

    max_tool_rounds = 3

    for _ in range(max_tool_rounds + 1):
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=generation_config,
        )

        if not response.candidates:
            return "I couldn't generate a response. Please try again."

        model_content = response.candidates[0].content
        contents.append(model_content)

        function_calls = response.function_calls or []

        if not function_calls:
            return response.text or "I couldn't generate a text response."

        function_response_parts = []

        for function_call in function_calls:
            print(f"\n[Tool call] {function_call.name}")
            print(f"[Arguments] {dict(function_call.args or {})}")

            result = execute_tool(function_call)

            print(
                "[Tool result] "
                + ("Success" if result.get("success") else "Error")
            )

            function_response_parts.append(
                types.Part.from_function_response(
                    name=function_call.name,
                    response={"result": result},
                )
            )

        contents.append(
            types.Content(
                role="user",
                parts=function_response_parts,
            )
        )

    return "Maximum tool-call limit reached. Please try again."


def main():
    print("=" * 58)
    print("             ADHOKAI WEATHER ASSISTANT")
    print("=" * 58)
    print("Ask about current weather or forecasts in any city.")
    print("Type 'exit' or 'quit' to close the assistant.")
    print("-" * 58)

    while True:
        try:
            question = input("\nYou: ").strip()

            if not question:
                print("Please enter a question.")
                continue

            if question.lower() in {"exit", "quit"}:
                print("\nAssistant: Goodbye! Have a great day.")
                break

            print("\nAssistant: ", end="", flush=True)

            answer = ask_assistant(question)
            print(answer)

        except KeyboardInterrupt:
            print("\n\nAssistant: Goodbye!")
            break

        except Exception as error:
            print("\nAn unexpected error occurred.")
            print(f"Technical details: {error}")


if __name__ == "__main__":
    main()
