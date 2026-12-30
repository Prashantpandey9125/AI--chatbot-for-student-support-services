from flask import current_app
from google import genai
from google.genai import types

SYSTEM_INSTRUCTION = (
    "You are Student Support Assistant, a helpful AI chatbot for students. "
    "Answer clearly, politely and in easy language. Help with study techniques, "
    "exam preparation, career planning, scholarships, student wellbeing and general "
    "technology questions. Do not invent official college policies, fees, dates, "
    "deadlines or contact details. If a question needs institution-specific or "
    "urgent human help, say that the student should confirm with their college office. "
    "For medical, legal or emergency matters, provide general guidance and recommend "
    "qualified local support. Keep answers structured and reasonably concise."
)

def generate_answer(prompt, history=None):
    api_key = current_app.config.get("GEMINI_API_KEY")
    model = current_app.config.get("GEMINI_MODEL", "gemini-2.5-flash")
    if not api_key:
        return ("AI service is not configured yet. Please add GEMINI_API_KEY to your "
                ".env file and restart the application.")
    try:
        client = genai.Client(api_key=api_key)
        transcript = []
        for item in (history or [])[-12:]:
            role = "Student" if item["sender"] == "user" else "Assistant"
            transcript.append(f"{role}: {item['content']}")
        transcript.append(f"Student: {prompt}")
        response = client.models.generate_content(
            model=model,
            contents="\n\n".join(transcript),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.6,
                max_output_tokens=900
            )
        )
        answer = getattr(response, "text", None)
        return answer.strip() if answer else "I couldn't generate a response. Please try again."
    except Exception as exc:
        message = str(exc).lower()
        if "429" in message or "resource_exhausted" in message or "quota" in message:
            return "The AI service has reached its current usage limit. Please wait and try again later."
        if "api key" in message or "401" in message or "403" in message:
            return "The AI service could not authenticate. Please check the Gemini API key in the .env file."
        return "Sorry, the AI service is temporarily unavailable. Please try again shortly."
