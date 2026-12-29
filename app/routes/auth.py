
import os
import secrets
import hashlib
import hmac
import smtplib

from datetime import datetime, timedelta
from email.message import EmailMessage

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, current_app, session
)

from flask_login import (
    login_user, logout_user, login_required, current_user
)

from app import db
from app.models import User, PasswordResetOTP


auth_bp = Blueprint("auth", __name__)


def hash_otp(email, otp):
    value = f"{email}:{otp}:{current_app.secret_key}"
    return hashlib.sha256(value.encode()).hexdigest()


def send_otp_email(email, otp):
    smtp_email = os.getenv("SMTP_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD")

    if not smtp_email or not smtp_password:
        raise RuntimeError("SMTP_EMAIL or SMTP_PASSWORD missing in .env")

    message = EmailMessage()
    message["Subject"] = "EduConnect AI - Your Password Reset OTP"
    message["From"] = smtp_email
    message["To"] = email

    message.set_content(f"""
Hello,

Your EduConnect AI password reset OTP is:

{otp}

This OTP expires in 5 minutes.

Do not share this OTP with anyone.

Regards,
EduConnect AI Team
""")

    # Gmail secure SSL connection
    with smtplib.SMTP_SSL(
        "smtp.gmail.com", 465, timeout=30
    ) as server:
        server.login(smtp_email, smtp_password)
        server.send_message(message)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":

        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            flash("Enter your name, email and password of at least 8 characters.", "danger")

        elif User.query.filter_by(email=email).first():
            flash("This email is already registered.", "warning")

        else:
            user = User(full_name=name, email=email)
            user.set_password(password)

            db.session.add(user)
            db.session.commit()

            login_user(user)
            flash("Account created successfully!", "success")

            return redirect(url_for("main.dashboard"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("main.dashboard"))

        flash("Incorrect email or password.", "danger")

    return render_template("login.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()

        if not user:
            flash("No registered account found with this email.", "warning")
            return redirect(url_for("auth.forgot_password"))

        otp = f"{secrets.randbelow(1000000):06d}"

        try:
            send_otp_email(email, otp)

            PasswordResetOTP.query.filter_by(email=email).delete()

            record = PasswordResetOTP(
                email=email,
                otp_hash=hash_otp(email, otp),
                expires_at=datetime.utcnow() + timedelta(minutes=5),
                attempts=0,
                verified=False
            )

            db.session.add(record)
            db.session.commit()

            session["reset_email"] = email
            session.pop("otp_verified", None)

            flash("OTP sent successfully. Check your Gmail inbox and spam folder.", "success")
            return redirect(url_for("auth.verify_otp"))

        except Exception:
            db.session.rollback()
            current_app.logger.exception("OTP email sending failed.")
            flash("OTP could not be sent. Check SMTP configuration.", "danger")

    return render_template("forgot_password.html")


@auth_bp.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    email = session.get("reset_email")

    if not email:
        flash("Please request an OTP first.", "warning")
        return redirect(url_for("auth.forgot_password"))

    record = PasswordResetOTP.query.filter_by(email=email).first()

    if not record or datetime.utcnow() > record.expires_at:
        if record:
            db.session.delete(record)
            db.session.commit()

        session.pop("reset_email", None)
        flash("OTP expired. Please request a new OTP.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":

        otp = request.form.get("otp", "").strip()

        if record.attempts >= 5:
            db.session.delete(record)
            db.session.commit()
            session.pop("reset_email", None)

            flash("Too many wrong attempts. Request a new OTP.", "danger")
            return redirect(url_for("auth.forgot_password"))

        record.attempts += 1

        submitted_hash = hash_otp(email, otp)

        if (
            len(otp) == 6
            and otp.isdigit()
            and hmac.compare_digest(submitted_hash, record.otp_hash)
        ):
            record.verified = True
            db.session.commit()

            session["otp_verified"] = True

            flash("OTP verified. Create your new password.", "success")
            return redirect(url_for("auth.reset_password"))

        db.session.commit()
        flash("Incorrect OTP. Please try again.", "danger")

    return render_template("verify_otp.html")


@auth_bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():

    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    email = session.get("reset_email")

    if not email or not session.get("otp_verified"):
        flash("Verify your OTP first.", "warning")
        return redirect(url_for("auth.forgot_password"))

    record = PasswordResetOTP.query.filter_by(
        email=email,
        verified=True
    ).first()

    if not record or datetime.utcnow() > record.expires_at:
        if record:
            db.session.delete(record)
            db.session.commit()

        session.pop("reset_email", None)
        session.pop("otp_verified", None)

        flash("Verification expired. Request a new OTP.", "danger")
        return redirect(url_for("auth.forgot_password"))

    user = User.query.filter_by(email=email).first()

    if not user:
        flash("Account not found.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":

        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")

        elif password != confirm_password:
            flash("Passwords do not match.", "danger")

        else:
            user.set_password(password)

            db.session.delete(record)
            db.session.commit()

            session.pop("reset_email", None)
            session.pop("otp_verified", None)

            flash("Password changed successfully. Login with your new password.", "success")
            return redirect(url_for("auth.login"))

    return render_template("reset_password.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()
    flash("You have been logged out.", "success")

    return redirect(url_for("main.index"))
