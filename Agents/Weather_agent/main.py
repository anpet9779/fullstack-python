import os

import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("AI_API_KEY")
)  # This will use the API key from the .env file

def get_weather_info(location):
    url = f"https://wttr.in/{location}?format=%C+%t"
    response = requests.get(url)

    if response.status_code == 200:
        return f"The current weather in {location} is {response.text.strip()}."
    return "Sorry, I couldn't retrieve the weather information at the moment."



def weather():
    user_query = input("> ")
    response = client.interactions.create(
        model="gemini-3.8-flash",
        input = user_query,
       
    )

    print(f"Assistant: {response.output_text}")

if __name__ == "__main__":
    weather()