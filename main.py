import asyncio
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from weather_tool import get_weather


# Load environment variables
load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is missing. Add your API key to the .env file."
    )

client = genai.Client(api_key=API_KEY)


# Define the weather function for Gemini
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


# Gemini generation configuration
generation_config = types.GenerateContentConfig(
    tools=[weather_tool],
    system_instruction=(
        "You are a helpful AI weather assistant. "
        "Use get_weather whenever the user asks about weather, temperature, "
        "rain, humidity, wind, or forecasts. "
        "Never invent weather information. "
        "For tomorrow, request 2 forecast days and use the second entry. "
        "For multi-day forecasts, use the returned daily forecast entries. "
        "If the tool returns an error, explain it clearly. "
        "For follow-up questions, use the previous conversation to understand "
        "references such as 'there', 'that city', or 'what about tomorrow'. "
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

    except Exception as error:
        return {
            "success": False,
            "error": f"Weather tool execution failed: {error}",
        }


async def ask_assistant(question: str, conversation_history: list) -> str:
    """Asynchronously send a question to Gemini and maintain conversation history."""

    history_start = len(conversation_history)

    try:
        conversation_history.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=question)],
            )
        )

        max_tool_rounds = 3

        for _ in range(max_tool_rounds + 1):

            response = await client.aio.models.generate_content(
                model=MODEL_NAME,
                contents=conversation_history,
                config=generation_config,
            )

            if not response.candidates:
                del conversation_history[history_start:]
                return "I couldn't generate a response. Please try again."

            model_content = response.candidates[0].content

            if model_content:
                conversation_history.append(model_content)

            function_calls = response.function_calls or []

            if not function_calls:
                return response.text or "I couldn't generate a text response."

            function_response_parts = []

            for function_call in function_calls:

                print(f"\n[Tool call] {function_call.name}")
                print(f"[Arguments] {dict(function_call.args or {})}")

                # Run synchronous weather requests outside the event loop.
                result = await asyncio.to_thread(
                    execute_tool,
                    function_call,
                )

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

            conversation_history.append(
                types.Content(
                    role="user",
                    parts=function_response_parts,
                )
            )

        del conversation_history[history_start:]
        return "Maximum tool-call limit reached. Please try again."

    except Exception:
        del conversation_history[history_start:]
        raise


async def main():
    print("=" * 58)
    print("               AI WEATHER ASSISTANT")
    print("=" * 58)
    print("Ask about current weather or forecasts in any city.")
    print("The assistant remembers your questions during this session.")
    print("Type 'reset' to clear conversation history.")
    print("Type 'exit' or 'quit' to close the assistant.")
    print("-" * 58)

    conversation_history = []

    while True:

        try:
            question = input("\nYou: ").strip()

            if not question:
                print("Please enter a question.")
                continue

            if question.lower() in {"exit", "quit"}:
                print("\nAssistant: Goodbye! Have a great day.")
                break

            if question.lower() == "reset":
                conversation_history.clear()
                print("\nAssistant: Conversation history cleared.")
                continue

            print("\nAssistant: ", end="", flush=True)

            answer = await ask_assistant(
                question,
                conversation_history,
            )

            print(answer)

        except KeyboardInterrupt:
            print("\n\nAssistant: Goodbye!")
            break

        except Exception as error:
            print("\nAn unexpected error occurred.")
            print(f"Technical details: {error}")
            print("Please try again.")


if __name__ == "__main__":
    asyncio.run(main())