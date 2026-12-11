import os
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()
mail = Mail()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    active = db.Column(db.Boolean, default=True)
    verified = db.Column(db.Boolean, default=False)


class Problem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    statement = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(20), default="Easy")
    published = db.Column(db.Boolean, default=False)
    scoring_mode = db.Column(db.String(20), default="partial")
    execution_weight = db.Column(db.Integer, default=70)
    ai_weight = db.Column(db.Integer, default=30)
    reference_solution = db.Column(db.Text, nullable=False)
    starter_code = db.Column(db.JSON, nullable=False, default=dict)
    creator_id = db.Column(db.Integer, db.ForeignKey("user.id"))


class TestCase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    problem_id = db.Column(db.Integer, db.ForeignKey("problem.id"), nullable=False)
    input_data = db.Column(db.Text, nullable=False, default="")
    expected_output = db.Column(db.Text, nullable=False)
    is_hidden = db.Column(db.Boolean, default=False)
    approved = db.Column(db.Boolean, default=True)


class Test(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    access_code = db.Column(db.String(50), nullable=False)
    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    problem_ids = db.Column(db.JSON, nullable=False)
    released = db.Column(db.Boolean, default=False)


class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    problem_id = db.Column(db.Integer, db.ForeignKey("problem.id"), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey("test.id"))
    language = db.Column(db.String(20), nullable=False)
    code = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="Queued")
    verdict = db.Column(db.String(50))
    passed = db.Column(db.Integer, default=0)
    total = db.Column(db.Integer, default=0)
    score = db.Column(db.Float, default=0)
    execution_score = db.Column(db.Float, default=0)
    ai_score = db.Column(db.Float, default=0)
    ai_assessment = db.Column(db.JSON)
    override_score = db.Column(db.Float)
    is_run = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class ResetToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    token = db.Column(db.String(100), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def send_email(subject, recipient, body):
    with mail.record_messages() as messages:
        msg = Message(subject=subject, sender=os.getenv("MAIL_FROM"), recipients=[recipient], body=body)
        mail.send(msg)
        if messages:
            return messages
    return []


def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            user = db.session.get(User, session["user_id"])
            if not user or not user.active:
                session.clear()
                return redirect(url_for("login"))
            if role and user.role not in (role if isinstance(role, (tuple, list)) else (role,)):
                return "Forbidden", 403
            return fn(*args, **kwargs)
        return wrapped
    return decorator


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "development-only")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///codejudge.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAIL_SERVER"] = os.getenv("MAIL_HOST", "mailpit")
    app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", "1025"))
    app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_FROM", "codejudge@example.com")

    db.init_app(app)
    mail.init_app(app)
    import redis
    app.config["QUEUE"] = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"))

    @app.route("/")
    def index():
        if "user_id" in session:
            user = db.session.get(User, session["user_id"])
            if user:
                return redirect(url_for({"admin": "admin_dashboard", "teacher": "teacher_dashboard", "student": "student_dashboard"}[user.role]))
        return redirect(url_for("login"))

    @app.route("/health")
    def health():
        db_status = queue_status = runner_status = "ok"
        try:
            db.session.execute(db.text("SELECT 1"))
        except Exception:
            db_status = "error"
        try:
            import redis
            redis.Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0")).ping()
        except Exception:
            queue_status = "error"
        try:
            import docker
            docker.DockerClient(base_url="unix://var/run/docker.sock").ping()
        except Exception:
            runner_status = "error"
        overall = "ok" if all(v == "ok" for v in (db_status, queue_status, runner_status)) else "degraded"
        return jsonify(database=db_status, queue=queue_status, runner=runner_status, status=overall)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form["email"].strip().lower()
            password = request.form["password"]
            user = User.query.filter_by(email=email).first()
            if user and user.active and check_password_hash(user.password_hash, password):
                session["user_id"] = user.id
                session["role"] = user.role
                return redirect(url_for({"admin": "admin_dashboard", "teacher": "teacher_dashboard", "student": "student_dashboard"}[user.role]))
            return render_template("login.html", error="Invalid email or password")
        return render_template("login.html")

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            user = User.query.filter_by(email=request.form["email"].strip().lower(), role="admin").first()
            if user and check_password_hash(user.password_hash, request.form["password"]):
                session["user_id"] = user.id
                session["role"] = "admin"
                return redirect(url_for("admin_dashboard"))
            return render_template("admin_login.html", error="Invalid admin credentials")
        return render_template("admin_login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/forgot", methods=["GET", "POST"])
    def forgot():
        message = None
        if request.method == "POST":
            user = User.query.filter_by(email=request.form["email"].strip().lower()).first()
            if user:
                token = secrets.token_urlsafe(32)
                db.session.add(ResetToken(user_id=user.id, token=token, expires_at=utcnow() + timedelta(hours=1)))
                db.session.commit()
                send_email("Password reset", user.email, f"{os.getenv('APP_BASE_URL')}/reset/{token}")
            message = "If the account exists, a reset email has been sent."
        return render_template("forgot.html", message=message)

    @app.route("/reset/<token>", methods=["GET", "POST"])
    def reset(token):
        reset_row = ResetToken.query.filter_by(token=token).first()
        if not reset_row or reset_row.expires_at < utcnow():
            return "Invalid or expired reset link", 400
        if request.method == "POST":
            user = db.session.get(User, reset_row.user_id)
            user.password_hash = generate_password_hash(request.form["password"])
            db.session.delete(reset_row)
            db.session.commit()
            return redirect(url_for("login"))
        return render_template("reset.html", token=token)

    from routes import register_routes
    register_routes(app)
    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000)
