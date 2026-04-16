from __future__ import annotations

import secrets
from functools import wraps
from pathlib import Path
from typing import Callable

from flask import Flask, flash, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_

db = SQLAlchemy()

DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "admin"
AVAILABLE_LICENSES = ("basic", "pro", "enterprise")


class User(db.Model):
    __tablename__ = "users"

    email = db.Column(db.String(255), primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    password = db.Column(db.String(120), nullable=False)
    licenses = db.relationship(
        "License",
        back_populates="user",
        lazy="selectin",
        cascade="all, delete-orphan",
    )


class License(db.Model):
    __tablename__ = "licenses"

    email = db.Column(db.String(255), db.ForeignKey("users.email"), primary_key=True)
    license_type = db.Column(db.String(50), primary_key=True)
    user = db.relationship("User", back_populates="licenses")


def login_required(view: Callable) -> Callable:
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("logged_in"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def generate_password(prefix: str = "Temp") -> str:
    return f"{prefix}{secrets.token_hex(3)}!"


def create_user_record(email: str, name: str) -> tuple[bool, str]:
    normalized_email = email.strip().lower()
    normalized_name = name.strip()

    if not normalized_email or not normalized_name:
        return False, "Email and name are required."

    existing_user = User.query.filter_by(email=normalized_email).first()
    if existing_user:
        return False, f"User {normalized_email} already exists."

    user = User(email=normalized_email, name=normalized_name, password=generate_password("Welcome"))
    db.session.add(user)
    db.session.commit()
    return True, f"User {normalized_email} created successfully."


def reset_user_password(email: str) -> tuple[bool, str]:
    normalized_email = email.strip().lower()
    user = User.query.filter_by(email=normalized_email).first()

    if user is None:
        return False, f"User {normalized_email} was not found."

    user.password = generate_password("Reset")
    db.session.commit()
    return True, f"Password reset for {normalized_email}. New password: {user.password}"


def assign_user_license(email: str, license_type: str) -> tuple[bool, str]:
    normalized_email = email.strip().lower()
    normalized_license = license_type.strip().lower()

    if normalized_license not in AVAILABLE_LICENSES:
        return False, f"Unsupported license type: {normalized_license}"

    user = User.query.filter_by(email=normalized_email).first()
    if user is None:
        return False, f"User {normalized_email} was not found."

    existing_license = License.query.filter_by(
        email=normalized_email,
        license_type=normalized_license,
    ).first()
    if existing_license:
        return False, f"{normalized_email} already has the {normalized_license} license."

    db.session.add(License(email=normalized_email, license_type=normalized_license))
    db.session.commit()
    return True, f"{normalized_license.title()} license assigned to {normalized_email}."


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    instance_dir = Path(app.instance_path)
    instance_dir.mkdir(parents=True, exist_ok=True)

    database_path = instance_dir / "mock_it_admin.sqlite3"
    app.config.update(
        SECRET_KEY="mock-it-admin-secret",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{database_path.as_posix()}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    db.init_app(app)

    with app.app_context():
        db.create_all()

    register_routes(app)
    return app


def register_routes(app: Flask) -> None:
    @app.get("/")
    def index():
        return redirect(url_for("dashboard" if session.get("logged_in") else "login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            if username == DEFAULT_ADMIN_USERNAME and password == DEFAULT_ADMIN_PASSWORD:
                session.clear()
                session["logged_in"] = True
                session["username"] = username
                flash("Login successful.", "success")
                return redirect(url_for("dashboard"))

            flash("Invalid credentials. Use admin / admin.", "danger")

        return render_template("login.html")

    @app.post("/logout")
    @login_required
    def logout():
        session.clear()
        flash("Logged out successfully.", "info")
        return redirect(url_for("login"))

    @app.get("/dashboard")
    @login_required
    def dashboard():
        user_count = User.query.count()
        license_count = License.query.count()
        recent_users = User.query.order_by(User.email.asc()).limit(5).all()

        return render_template(
            "dashboard.html",
            user_count=user_count,
            license_count=license_count,
            recent_users=recent_users,
        )

    @app.route("/users", methods=["GET", "POST"])
    @login_required
    def users():
        if request.method == "POST":
            email = request.form.get("email", "")
            name = request.form.get("name", "")
            success, message = create_user_record(email=email, name=name)
            flash(message, "success" if success else "danger")
            return redirect(url_for("users", q=email.strip().lower()))

        query = request.args.get("q", "").strip()
        users_query = User.query.order_by(User.email.asc())
        if query:
            pattern = f"%{query}%"
            users_query = users_query.filter(
                or_(User.email.ilike(pattern), User.name.ilike(pattern))
            )
        users_list = users_query.all()

        return render_template("users.html", users=users_list, query=query)

    @app.post("/users/reset-password")
    @login_required
    def reset_password():
        email = request.form.get("email", "")
        success, message = reset_user_password(email=email)
        flash(message, "success" if success else "danger")
        return redirect(url_for("users", q=email.strip().lower()))

    @app.route("/licenses", methods=["GET", "POST"])
    @login_required
    def licenses():
        if request.method == "POST":
            email = request.form.get("email", "")
            license_type = request.form.get("license_type", "")
            success, message = assign_user_license(email=email, license_type=license_type)
            flash(message, "success" if success else "danger")
            return redirect(url_for("licenses", q=email.strip().lower()))

        query = request.args.get("q", "").strip()
        assignments_query = License.query.join(User).order_by(User.email.asc(), License.license_type.asc())
        if query:
            pattern = f"%{query}%"
            assignments_query = assignments_query.filter(
                or_(
                    User.email.ilike(pattern),
                    User.name.ilike(pattern),
                    License.license_type.ilike(pattern),
                )
            )
        assignments = assignments_query.all()

        return render_template(
            "licenses.html",
            assignments=assignments,
            query=query,
            available_licenses=AVAILABLE_LICENSES,
        )


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
