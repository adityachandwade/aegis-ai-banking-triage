from google import genai
from google.genai import types

from app.config import GEMINI_API_KEY

client = genai.Client(
    api_key=GEMINI_API_KEY,
    http_options=types.HttpOptions(
        retry_options=types.HttpRetryOptions(
            attempts=4,
            initial_delay=2,
            http_status_codes=[500, 502, 503, 504],
        )
    ),
)