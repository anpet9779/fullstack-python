import json
import os
from urllib.parse import quote

import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()


def get_weather_info(location):
    url = f"https://wttr.in/{quote(location, safe='')}?format=%C+%t"
    response = requests.get(url, timeout=10)

    if response.status_code == 200:
        return f"The current weather in {location} is {response.text.strip()}."
    return "Sorry, I couldn't retrieve the weather information at the moment."


available_tools = {
    "get_weather_info": get_weather_info,
}


SYSTEM_PROMPT = """
You are an assistant that answers weather questions.
Return exactly one valid JSON object per response. Do not include markdown or text outside the JSON.
Every object must have a "step" field and a string "content" field.
"step" must be one of "START", "PLAN", "TOOL", or "OUTPUT".
For a "TOOL" step, also include string fields "tool" and "input".
Use the get_weather_info tool only when current weather is requested.
After a tool result is provided in an OBSERVE message, use it to produce the next step.

Available tool:
- get_weather_info(location): returns current weather for a location.

Example tool request:
{"step":"TOOL","content":"Fetching current weather.","tool":"get_weather_info","input":"New York"}

"""


def main():
    api_key = os.getenv("AI_API_KEY")
    if not api_key:
        raise RuntimeError("AI_API_KEY is missing. Add it to the .env file.")

    client = genai.Client(api_key=api_key)
    user_query = input("How can I help you? >  ")
    message_history = [f"User: {user_query}"]

    while True:
        response = client.interactions.create(
            model="gemini-3.8-flash",
            system_instruction=SYSTEM_PROMPT,
            input="\n\n".join(message_history),
        )

        raw_result = response.output_text
        if not raw_result:
            raise RuntimeError("The model returned an empty response.")

        try:
            parsed_result = json.loads(raw_result)
        except json.JSONDecodeError as error:
            raise ValueError(f"The model returned invalid JSON: {raw_result}") from error

        if not isinstance(parsed_result, dict):
            raise TypeError("The model response must be a JSON object.")

        step = parsed_result.get("step")
        content = parsed_result.get("content")

        message_history.append(f"Assistant: {raw_result}")

        if step in {"START", "PLAN"}:
            print(f"Assistant: {content}")
            continue

        if step == "TOOL":
            tool_name = parsed_result.get("tool")
            tool_input = parsed_result.get("input")
            if not isinstance(tool_name, str):
                raise ValueError("The tool request must include string field 'tool'.")
            if not isinstance(tool_input, str):
                raise ValueError("The tool request must include string field 'input'.")
            tool = available_tools.get(tool_name)
            if tool is None:
                raise ValueError(f"The model requested an unknown tool: {tool_name!r}")
        

            tool_response = tool(tool_input)
            print(f"Assistant: Calling {tool_name} for {tool_input}: {tool_response}")
            observation = {
                "step": "OBSERVE",
                "tool": tool_name,
                "input": tool_input,
                "output": tool_response,
            }
            message_history.append(
                f"Tool observation: {json.dumps(observation)}"
            )
            continue

        if step == "OUTPUT":
            print(f"Assistant: {content}")
            break

        raise ValueError(f"The model returned an unsupported step: {step!r}")


if __name__ == "__main__":
    main()