import os, json, time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.5-flash"   # AI Studio model list eke thiyena wenas model ekak

def _call(**kwargs):
    """503 awoth 5s, 10s, 20s, 40s nawathila try karanawa. Anthimata fallback model eka."""
    wait = 5
    for attempt in range(5):
        if attempt == 4:
            kwargs["model"] = FALLBACK_MODEL
            print(f"Switching to {FALLBACK_MODEL}...")
        try:
            return _client.models.generate_content(**kwargs)
        except Exception as e:
            if "503" in str(e) and attempt < 4:
                print(f"Server busy, retrying in {wait}s...")
                time.sleep(wait)
                wait *= 2
            else:
                raise

def ask_json(system_prompt: str, user_input: str) -> dict:
    response = _call(
        model=MODEL,
        contents=user_input,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            response_mime_type="application/json",
        ),
    )
    return json.loads(response.text)

def ask_text(system_prompt: str, user_input: str) -> str:
    response = _call(
        model=MODEL,
        contents=user_input,
        config=types.GenerateContentConfig(system_instruction=system_prompt),
    )
    return response.text