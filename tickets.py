from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import SupportTicket

tickets_bp = Blueprint("tickets", __name__)

@tickets_bp.route("/tickets", methods=["GET", "POST"])
@login_required
def tickets():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        description = request.form.get("description", "").strip()
        if not subject or not description:
            flash("Please fill in both fields.", "danger")
        else:
            db.session.add(SupportTicket(subject=subject, description=description, user_id=current_user.id))
            db.session.commit()
            flash("Your support ticket has been submitted.", "success")
            return redirect(url_for("tickets.tickets"))
    items = SupportTicket.query.filter_by(user_id=current_user.id).order_by(SupportTicket.created_at.desc()).all()
    return render_template("tickets.html", tickets=items)

@tickets_bp.route("/tickets/<int:ticket_id>/status", methods=["POST"])
@login_required
def update_ticket(ticket_id):
    if current_user.role != "admin":
        flash("Admin access required.", "danger")
        return redirect(url_for("main.dashboard"))
    ticket = SupportTicket.query.get_or_404(ticket_id)
    ticket.status = request.form.get("status", "Open")
    db.session.commit()
    flash("Ticket status updated.", "success")
    return redirect(url_for("main.admin"))
