from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    abort,
    redirect,
    url_for,
    flash,
)
from flask_login import login_required, current_user
from app import db
from app.models import ChatSession, Message
from app.services.gemini_service import generate_answer

chat_bp = Blueprint("chat", __name__)


# ==========================================
# CHAT HOME
# ==========================================


@chat_bp.route("/chat")
@login_required
def chat_home():
    sessions = (
        ChatSession.query.filter_by(user_id=current_user.id)
        .order_by(ChatSession.created_at.desc())
        .all()
    )

    return render_template("chat.html", sessions=sessions, active_session=None)


# ==========================================
# CREATE NEW CHAT
# ==========================================


@chat_bp.route("/chat/new", methods=["POST"])
@login_required
def new_chat():
    session = ChatSession(user_id=current_user.id, title="New conversation")

    db.session.add(session)
    db.session.commit()

    return jsonify({"session_id": session.id})


# ==========================================
# OPEN EXISTING CHAT
# ==========================================


@chat_bp.route("/chat/<int:session_id>")
@login_required
def open_chat(session_id):
    session = ChatSession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first_or_404()

    sessions = (
        ChatSession.query.filter_by(user_id=current_user.id)
        .order_by(ChatSession.created_at.desc())
        .all()
    )

    return render_template("chat.html", sessions=sessions, active_session=session)


# ==========================================
# DELETE CONVERSATION
# ==========================================


@chat_bp.route("/chat/<int:session_id>/delete", methods=["POST"])
@login_required
def delete_chat(session_id):

    session = ChatSession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first_or_404()

    try:
        # Delete all messages belonging to this conversation
        Message.query.filter_by(session_id=session.id).delete(synchronize_session=False)

        # Delete conversation
        db.session.delete(session)

        db.session.commit()

        flash("Conversation deleted successfully.", "success")

    except Exception:
        db.session.rollback()
        flash("Unable to delete conversation. Please try again.", "danger")

    return redirect(url_for("chat.chat_home"))


# ==========================================
# SEND MESSAGE TO AI
# ==========================================


@chat_bp.route("/api/chat/<int:session_id>", methods=["POST"])
@login_required
def send_message(session_id):

    session = ChatSession.query.filter_by(
        id=session_id, user_id=current_user.id
    ).first_or_404()

    data = request.get_json(silent=True) or {}

    prompt = (data.get("message") or "").strip()

    if not prompt:
        return jsonify({"error": "Please enter a message."}), 400

    if len(prompt) > 4000:
        return jsonify({"error": "Message is too long (maximum 4000 characters)."}), 400

    db.session.add(Message(session_id=session.id, sender="user", content=prompt))

    if session.title == "New conversation":
        session.title = prompt[:55]

    db.session.commit()

    history = [
        {"sender": m.sender, "content": m.content} for m in session.messages[-12:]
    ]

    answer = generate_answer(prompt, history)

    db.session.add(Message(session_id=session.id, sender="assistant", content=answer))

    db.session.commit()

    return jsonify({"answer": answer})
