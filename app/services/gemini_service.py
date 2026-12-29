import logging
from flask import current_app
from google import genai
from google.genai import types

SYSTEM_INSTRUCTION = """
You are an AI Student Support Assistant.
Help students with:
- Exam preparation and study plans
- Programming and computer science
- College and academic questions
- Career guidance and interview preparation

Give clear, simple and helpful answers.
Use headings and bullet points when useful.
If you do not know something, say so honestly.
"""


def generate_answer(prompt, history=None):
    api_key = current_app.config.get("GEMINI_API_KEY")

    if not api_key:
        return "Gemini API key is missing. Please configure your .env file."

    model = current_app.config.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    try:
        client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=60000)
        )

        transcript = []

        for item in (history or [])[-10:]:
            role = "Student" if item["sender"] == "user" else "Assistant"
            transcript.append(f"{role}: {item['content']}")

        if not transcript or not (
            (history or [])[-1].get("sender") == "user"
            and (history or [])[-1].get("content") == prompt
        ):
            transcript.append(f"Student: {prompt}")

        response = client.models.generate_content(
            model=model,
            contents="\n\n".join(transcript),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION, max_output_tokens=1000
            ),
        )

        if response.text:
            return response.text.strip()

        return "I could not generate an answer. Please try again."

    except Exception as exc:
        logging.exception("Gemini API error")

        error = str(exc).lower()

        if "429" in error or "resource_exhausted" in error:
            return "Gemini API quota is currently exhausted. Please try again after some time."

        if "503" in error or "unavailable" in error:
            return "Gemini AI service is temporarily busy. Please try again shortly."

        if "404" in error or "not_found" in error:
            return "The configured Gemini model is unavailable. Please check GEMINI_MODEL in your .env file."

        return "Unable to connect to Gemini AI right now. Please try again."
