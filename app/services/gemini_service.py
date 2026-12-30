
import logging
import socket
import time

from flask import current_app
from google import genai
from google.genai import types


SYSTEM_INSTRUCTION = """
You are EduConnect AI, a fast student support assistant.

Help students with exams, programming, college questions,
career guidance and interview preparation.

Keep answers simple, direct and concise.
Avoid unnecessary introductions and repetition.
Use bullet points only when useful.
"""


# Prefer IPv4 for Google API connections.
_original_getaddrinfo = socket.getaddrinfo


def ipv4_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    results = _original_getaddrinfo(
        host, port, family, type, proto, flags
    )

    ipv4_results = [
        result for result in results
        if result[0] == socket.AF_INET
    ]

    return ipv4_results + [
        result for result in results
        if result[0] != socket.AF_INET
    ]


socket.getaddrinfo = ipv4_getaddrinfo


def generate_answer(prompt, history=None):
    api_key = current_app.config.get("GEMINI_API_KEY")
    model = current_app.config.get(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    if not api_key:
        return "Gemini API key is missing. Check your .env file."

    start_time = time.time()

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=20000)
        )

        transcript = []

        for item in (history or [])[-6:]:
            role = (
                "Student"
                if item.get("sender") == "user"
                else "Assistant"
            )
            transcript.append(
                f"{role}: {item.get('content', '')}"
            )

        if not (
            history
            and history[-1].get("sender") == "user"
            and history[-1].get("content") == prompt
        ):
            transcript.append(f"Student: {prompt}")

        response = client.models.generate_content(
            model=model,
            contents="\n\n".join(transcript),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                max_output_tokens=300,
                temperature=0.5
            )
        )

        print(
            "GEMINI RESPONSE TIME:",
            round(time.time() - start_time, 2),
            "seconds",
            flush=True
        )

        if response.text:
            return response.text.strip()

        return "I could not generate an answer. Please try again."

    except Exception as exc:
        logging.exception("Gemini API error")

        print(
            "GEMINI ERROR DETAILS:",
            repr(exc),
            flush=True
        )

        error = str(exc).lower()

        if "429" in error or "resource_exhausted" in error:
            return "Gemini API quota exhausted. Please try again later."

        if "503" in error or "unavailable" in error:
            return "Gemini AI is busy. Please try again shortly."

        if "timeout" in error or "deadline" in error:
            return "Gemini response timed out. Please try again."

        if "404" in error or "not_found" in error:
            return "Gemini model unavailable. Check your GEMINI_MODEL setting."

        return f"Gemini connection error: {str(exc)[:250]}"
