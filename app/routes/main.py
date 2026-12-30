
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

from app.models import ChatSession, FAQ, User

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return render_template("index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "admin":
        return redirect(url_for("main.admin"))

    sessions = (
        ChatSession.query
        .filter_by(user_id=current_user.id)
        .order_by(ChatSession.created_at.desc())
        .limit(6)
        .all()
    )

    faqs = (
        FAQ.query
        .order_by(FAQ.id.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        sessions=sessions,
        faqs=faqs
    )


@main_bp.route("/admin")
@login_required
def admin():

    if current_user.role != "admin":
        return redirect(url_for("main.dashboard"))

    users = (
        User.query
        .order_by(User.created_at.desc())
        .all()
    )

    return render_template(
        "admin.html",
        users=users,
        faq_count=FAQ.query.count()
    )