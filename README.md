# AI Chatbot for Student Support Service

## Features
- Student registration, login and logout
- Gemini-powered student support chat
- Conversation history stored in SQLite
- Support ticket submission
- Admin dashboard for users and ticket status

## Setup (Windows CMD)
```cmd
cd /d "%USERPROFILE%\Downloads\AI_Student_Support_Chatbot"
py -3.14 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```
Edit `.env` and add your Gemini API key. Never share or commit this key.

## Run
```cmd
python app.py
```
Open http://127.0.0.1:5000

## Demo administrator
Email: admin@example.com
Password: Admin@123

Change the demo admin password before using this outside local testing. The app creates this account only on first database initialization.
