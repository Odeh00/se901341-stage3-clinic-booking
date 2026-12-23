"""Tier-1 (Presentation): Flask routes for screens UI-1 … UI-5.

The web tier only calls Tier-2 services; it never runs SQL itself.
"""
import os
import secrets
from datetime import timedelta
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

from src.data.db import Database
from src.services import Services
from src.services.errors import NotFound, PermissionDenied, ServiceError


def create_app(db_path="clinic.db", testing=False):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),  # NFR-3: 30 min idle timeout
        SESSION_REFRESH_EACH_REQUEST=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        TESTING=testing,
    )
    db = Database(db_path)
    if not os.path.exists(db_path):
        db.init_schema()
    services = Services(db)
    app.extensions["services"] = services

    # ------------------------------------------------------------------ helpers
    @app.before_request
    def load_user():
        g.user = None
        if "user_id" in session:
            g.user = services.auth.get_user(session["user_id"])
            if g.user is None:
                session.clear()
        if request.method == "POST":
            token = session.get("csrf")
            if not token or request.form.get("csrf") != token:
                abort(400, "Invalid form token. Please reload the page.")

    @app.context_processor
    def inject():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return {"user": g.user, "csrf": session["csrf"]}

    def role_required(*roles):
        def deco(view):
            @wraps(view)
            def wrapped(*a, **kw):
                if g.user is None:
                    flash("Please log in first.", "error")
                    return redirect(url_for("login"))
                if g.user["role"] not in roles:
                    abort(403)
                return view(*a, **kw)
            return wrapped
        return deco

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403,
                               message="You do not have permission to open this page."), 403

    @app.errorhandler(PermissionDenied)
    def denied(e):
        return render_template("error.html", code=403, message=str(e)), 403

    # Stage 4 polish (NFR-1): every error shows the clinic layout with a clear message
    @app.errorhandler(400)
    def bad_request(e):
        message = getattr(e, "description", None) or "The request could not be processed."
        return render_template("error.html", code=400, message=message), 400

    @app.errorhandler(404)
    def page_not_found(_):
        return render_template("error.html", code=404,
                               message="This page does not exist. Use the menu to continue."), 404

    @app.errorhandler(NotFound)
    def not_found(e):
        return render_template("error.html", code=404, message=str(e)), 404

    def home():
        return redirect(url_for(services.auth.home_page_for(g.user["role"])))

    # ------------------------------------------------------------ UI-1 (FR-1)
    @app.route("/")
    def index():
        return home() if g.user else redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            try:
                user = services.auth.login(request.form.get("email"), request.form.get("password"))
            except ServiceError as e:
                flash(str(e), "error")
                return render_template("login.html", email=request.form.get("email", "")), 401
            session.clear()
            session.permanent = True
            session["user_id"] = user["user_id"]
            g.user = user
            flash(f"Welcome, {user['full_name']}!", "success")
            return home()
        return render_template("login.html", email="")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            f = request.form
            try:
                services.auth.register_patient(f.get("full_name"), f.get("email"),
                                               f.get("phone"), f.get("password"))
            except ServiceError as e:
                flash(str(e), "error")
                return render_template("register.html", form=f), 400
            flash("Account created. You can log in now.", "success")
            return redirect(url_for("login"))
        return render_template("register.html", form={})

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear()
        flash("You have been logged out.", "success")
        return redirect(url_for("login"))

    # ------------------------------------------------------------ UI-2 (FR-2)
    @app.route("/slots", methods=["GET", "POST"])
    @role_required("doctor", "admin")
    def slots():
        doctor_filter = request.args.get("doctor_id", type=int)
        if request.method == "POST":
            f = request.form
            try:
                services.slots.create_slot(g.user, f.get("slot_date"), f.get("start_time"),
                                           f.get("end_time"), doctor_id=f.get("doctor_id") or None)
                flash("Time slot added.", "success")
            except ServiceError as e:
                flash(str(e), "error")
            return redirect(url_for("slots", doctor_id=doctor_filter))
        return render_template("slots.html",
                               slots=services.slots.list_slots(g.user, doctor_filter),
                               doctors=services.slots.list_doctors(),
                               doctor_filter=doctor_filter)

    @app.route("/slots/<int:slot_id>/edit", methods=["POST"])
    @role_required("doctor", "admin")
    def edit_slot(slot_id):
        f = request.form
        try:
            services.slots.update_slot(g.user, slot_id, f.get("slot_date"),
                                       f.get("start_time"), f.get("end_time"))
            flash("Time slot updated.", "success")
        except ServiceError as e:
            if isinstance(e, PermissionDenied):
                raise
            flash(str(e), "error")
        return redirect(url_for("slots"))

    @app.route("/slots/<int:slot_id>/delete", methods=["POST"])
    @role_required("doctor", "admin")
    def delete_slot(slot_id):
        try:
            services.slots.delete_slot(g.user, slot_id)
            flash("Time slot deleted.", "success")
        except ServiceError as e:
            if isinstance(e, PermissionDenied):
                raise
            flash(str(e), "error")
        return redirect(url_for("slots"))

    # ------------------------------------------------------------ UI-3 (FR-3)
    @app.route("/book", methods=["GET", "POST"])
    @role_required("patient")
    def book():
        if request.method == "POST":
            try:
                ref = services.booking.book(g.user, request.form.get("slot_id", type=int))
            except ServiceError as e:
                flash(str(e), "error")
                return redirect(url_for("book"))
            return render_template("booked.html", ref=ref)
        specialty = request.args.get("specialty") or None
        day = request.args.get("date") or None
        try:
            available = services.booking.list_available_slots(specialty=specialty, slot_date=day)
        except ServiceError as e:
            flash(str(e), "error")
            available = []
        return render_template("book.html", slots=available, specialty=specialty, day=day,
                               specialties=services.booking.list_specialties())

    # ------------------------------------------------------------ UI-4 (FR-4)
    @app.route("/appointments")
    @role_required("patient", "admin")
    def appointments():
        return render_template("appointments.html",
                               appointments=services.appointments.list_for_actor(g.user))

    @app.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
    @role_required("patient", "admin")
    def cancel(appointment_id):
        try:
            services.appointments.cancel(g.user, appointment_id)
            flash(f"Appointment #{appointment_id} cancelled. The time slot is free again.", "success")
        except ServiceError as e:
            if isinstance(e, PermissionDenied):
                raise
            flash(str(e), "error")
        return redirect(url_for("appointments"))

    @app.route("/appointments/<int:appointment_id>/reschedule", methods=["GET", "POST"])
    @role_required("patient", "admin")
    def reschedule(appointment_id):
        appt = services.appointments.get(g.user, appointment_id)
        if request.method == "POST":
            try:
                services.appointments.reschedule(g.user, appointment_id,
                                                 request.form.get("slot_id", type=int))
                flash(f"Appointment #{appointment_id} moved to the new time.", "success")
                return redirect(url_for("appointments"))
            except ServiceError as e:
                if isinstance(e, PermissionDenied):
                    raise
                flash(str(e), "error")
        options = services.booking.list_available_slots(doctor_id=appt["doctor_id"])
        return render_template("reschedule.html", appt=appt, slots=options)

    # ------------------------------------------------------------ UI-5 (FR-5)
    @app.route("/visits", methods=["GET", "POST"])
    @role_required("doctor")
    def visits():
        day = request.values.get("date") or None
        if request.method == "POST":
            f = request.form
            try:
                services.visits.record_visit(g.user, f.get("appointment_id", type=int),
                                             f.get("outcome"), f.get("notes"))
                flash("Visit recorded.", "success")
            except ServiceError as e:
                if isinstance(e, PermissionDenied):
                    raise
                flash(str(e), "error")
            return redirect(url_for("visits", date=day))
        try:
            rows = services.visits.day_appointments(g.user, day)
        except ServiceError as e:
            flash(str(e), "error")
            rows, day = [], None
        return render_template("visits.html", rows=rows, day=day)

    @app.route("/reports")
    @role_required("admin")
    def reports():
        return render_template("reports.html", r=services.reports.summary(g.user))

    @app.route("/history")
    @role_required("patient")
    def history():
        return render_template("history.html", rows=services.visits.history(g.user))

    return app
