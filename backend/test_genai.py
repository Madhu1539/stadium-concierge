import os
import asyncio
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv(override=True)

client = genai.Client(api_key=os.environ.get('GEMINI_API_KEY'))

async def main():
    try:
        response = await client.aio.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents='Hello'
        )
        print(response.text)
    except Exception as e:
        print(f"Error: {e}")

asyncio.run(main())
