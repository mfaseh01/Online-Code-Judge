from datetime import datetime, timedelta
from flask import jsonify, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash
from app import db, User, Problem, TestCase, Test, Submission, login_required, send_email
from judge import evaluate_ai, propose_test_cases


def register_routes(app):
    @app.route("/admin")
    @login_required("admin")
    def admin_dashboard():
        return render_template("admin.html",
                               users=User.query.order_by(User.role, User.name).all(),
                               submissions=Submission.query.order_by(Submission.created_at.desc()).limit(20).all())

    @app.route("/admin/users", methods=["POST"])
    @login_required("admin")
    def admin_user_create():
        role = request.form["role"]
        if role not in ("judge", "student"):
            return "Invalid role", 400
        email = request.form["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            return "Email already exists", 400
        user = User(name=request.form["name"], email=email,
                    password_hash=generate_password_hash(request.form["password"]),
                    role=role, active=True, verified=True)
        db.session.add(user)
        db.session.commit()
        send_email("Welcome to Online Code Judge", email,
                   f"Your account is ready. Login at {__import__('os').getenv('APP_BASE_URL')}")
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
    @login_required("admin")
    def admin_user_toggle(user_id):
        user = db.session.get(User, user_id)
        if not user or user.role == "admin":
            return "Forbidden", 403
        user.active = not user.active
        db.session.commit()
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/users/<int:user_id>/delete", methods=["POST"])
    @login_required("admin")
    def admin_user_delete(user_id):
        user = db.session.get(User, user_id)
        if not user or user.role == "admin":
            return "Forbidden", 403
        db.session.delete(user)
        db.session.commit()
        return redirect(url_for("admin_dashboard"))

    @app.route("/teacher")
    @login_required("teacher")
    def teacher_dashboard():
        return render_template("teacher.html",
                               problems=Problem.query.order_by(Problem.id.desc()).all(),
                               tests=Test.query.order_by(Test.id.desc()).all(),
                               submissions=Submission.query.order_by(Submission.created_at.desc()).all(),
                               users=User.query.filter_by(role="student").all())

    @app.route("/teacher/problems", methods=["POST"])
    @login_required("teacher")
    def teacher_problem_create():
        problem = Problem(
            title=request.form["title"],
            statement=request.form["statement"],
            difficulty=request.form.get("difficulty", "Easy"),
            reference_solution=request.form["reference_solution"],
            starter_code={"python": request.form.get("starter_python", ""),
                          "cpp": request.form.get("starter_cpp", "")},
            creator_id=session["user_id"],
            scoring_mode=request.form.get("scoring_mode", "partial"),
            execution_weight=int(request.form.get("execution_weight", 70)),
            ai_weight=int(request.form.get("ai_weight", 30)))
        db.session.add(problem)
        db.session.flush()
        _save_test_cases(problem)
        db.session.commit()
        return redirect(url_for("teacher_dashboard"))

    def _save_test_cases(problem):
        public_inputs = request.form.get("public_inputs", "").split("\n---\n")
        public_outputs = request.form.get("public_outputs", "").split("\n---\n")
        hidden_inputs = request.form.get("hidden_inputs", "").split("\n---\n")
        hidden_outputs = request.form.get("hidden_outputs", "").split("\n---\n")
        for inp, out in zip(public_inputs, public_outputs):
            if inp or out:
                db.session.add(TestCase(problem_id=problem.id, input_data=inp, expected_output=out, is_hidden=False, approved=True))
        for inp, out in zip(hidden_inputs, hidden_outputs):
            if inp or out:
                db.session.add(TestCase(problem_id=problem.id, input_data=inp, expected_output=out, is_hidden=True, approved=True))

    @app.route("/teacher/problems/<int:problem_id>/publish", methods=["POST"])
    @login_required("teacher")
    def teacher_publish(problem_id):
        problem = db.session.get(Problem, problem_id)
        if not problem:
            return "Not found", 404
        public = TestCase.query.filter_by(problem_id=problem.id, is_hidden=False).count()
        hidden = TestCase.query.filter_by(problem_id=problem.id, is_hidden=True).count()
        if public < 2 or hidden < 8:
            return "Reference check failed: at least 2 public and 8 hidden test cases are required", 400
        # Re-run reference solution against approved test cases.
        from runner import check_reference_solution
        cases = TestCase.query.filter_by(problem_id=problem.id, approved=True).all()
        if not check_reference_solution(problem.reference_solution, cases):
            return "Reference solution failed test cases", 400
        problem.published = True
        db.session.commit()
        return redirect(url_for("teacher_dashboard"))

    @app.route("/teacher/tests", methods=["POST"])
    @login_required("teacher")
    def teacher_test_create():
        start = datetime.fromisoformat(request.form["start_at"])
        end = datetime.fromisoformat(request.form["end_at"])
        problem_ids = [int(v) for v in request.form.getlist("problem_ids")]
        test = Test(title=request.form["title"], access_code=request.form["access_code"],
                    start_at=start, end_at=end,
                    duration_minutes=int(request.form["duration"]),
                    problem_ids=problem_ids)
        db.session.add(test)
        db.session.commit()
        return redirect(url_for("teacher_dashboard"))

    @app.route("/teacher/submissions/<int:submission_id>/rejudge", methods=["POST"])
    @login_required("teacher")
    def rejudge(submission_id):
        submission = db.session.get(Submission, submission_id)
        submission.status = "Queued"
        db.session.commit()
        app.config["QUEUE"].lpush("submissions", submission.id)
        return redirect(url_for("teacher_dashboard"))

    @app.route("/teacher/submissions/<int:submission_id>/override", methods=["POST"])
    @login_required("teacher")
    def override(submission_id):
        submission = db.session.get(Submission, submission_id)
        submission.override_score = float(request.form["score"])
        db.session.commit()
        return redirect(url_for("teacher_dashboard"))

    @app.route("/teacher/results/release", methods=["POST"])
    @login_required("teacher")
    def release_results():
        test_id = request.form.get("test_id")
        if test_id:
            test = db.session.get(Test, int(test_id))
            test.released = True
            db.session.commit()
            for submission in Submission.query.filter_by(test_id=test.id).all():
                user = db.session.get(User, submission.user_id)
                send_email("Results released", user.email,
                           f"Your score for {test.title}: {submission.override_score if submission.override_score is not None else submission.score}")
        return redirect(url_for("teacher_dashboard"))

    @app.route("/teacher/ai-cases", methods=["POST"])
    @login_required("teacher")
    def ai_cases():
        problem_id = int(request.form["problem_id"])
        problem = db.session.get(Problem, problem_id)
        proposals = propose_test_cases(problem)
        return jsonify(proposals)

    @app.route("/student")
    @login_required("student")
    def student_dashboard():
        tests = Test.query.filter(Test.end_at >= datetime.utcnow()).all()
        return render_template("student.html", tests=tests,
                               submissions=Submission.query.filter_by(user_id=session["user_id"]).order_by(Submission.created_at.desc()).all())

    @app.route("/student/tests/join", methods=["POST"])
    @login_required("student")
    def join_test():
        code = request.form["access_code"].strip()
        test = Test.query.filter_by(access_code=code).first()
        if not test:
            return "Invalid access code", 404
        if datetime.utcnow() < test.start_at or datetime.utcnow() > test.end_at:
            return "Test is outside its time window", 403
        session["test_id"] = test.id
        return redirect(url_for("solve", problem_id=test.problem_ids[0]))

    @app.route("/student/solve/<int:problem_id>")
    @login_required("student")
    def solve(problem_id):
        problem = db.session.get(Problem, problem_id)
        if not problem or not problem.published:
            return "Problem unavailable", 404
        test_id = session.get("test_id")
        test = db.session.get(Test, test_id) if test_id else None
        public_cases = TestCase.query.filter_by(problem_id=problem.id, is_hidden=False).all()
        return render_template("solve.html", problem=problem, test=test,
                               public_cases=public_cases,
                               starters=problem.starter_code or {})

    @app.route("/student/submissions", methods=["POST"])
    @login_required("student")
    def create_submission():
        problem_id = int(request.form["problem_id"])
        language = request.form["language"]
        code = request.form["code"]
        problem = db.session.get(Problem, problem_id)
        if not problem or not problem.published:
            return "Problem unavailable", 404
        if language not in ("python", "cpp"):
            return "Unsupported language", 400
        submission = Submission(user_id=session["user_id"], problem_id=problem_id,
                                test_id=session.get("test_id"), language=language, code=code,
                                status="Queued", is_run=request.form.get("is_run") == "true")
        db.session.add(submission)
        db.session.commit()
        app.config["QUEUE"].lpush("submissions", submission.id)
        if request.accept_mimetypes.best == "application/json":
            return jsonify(id=submission.id, status=submission.status)
        return redirect(url_for("submission_status", submission_id=submission.id))

    @app.route("/student/submissions/<int:submission_id>")
    @login_required("student")
    def submission_status(submission_id):
        submission = db.session.get(Submission, submission_id)
        if not submission or submission.user_id != session["user_id"]:
            return "Forbidden", 403
        return jsonify(id=submission.id, status=submission.status, verdict=submission.verdict,
                       passed=submission.passed, total=submission.total,
                       score=submission.override_score if submission.override_score is not None else submission.score,
                       ai_assessment=None if submission.is_run else submission.ai_assessment)
