import os
import pytest
from app import create_app, db
from app import User, Problem, Submission
from judge import compare_output, map_verdict, calculate_score, validate_ai_response


@pytest.fixture
def app(tmp_path):
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp_path/'test.db'}"
    app = create_app()
    app.config.update(TESTING=True, SECRET_KEY="test")
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_output_comparison_modes():
    assert compare_output("  4\n", "4", "trim")
    assert compare_output("1  2\n3", "1 2 3", "tokens")
    assert not compare_output("4", "4.0", "exact")


def test_verdict_mapping():
    assert map_verdict(0) == "Accepted"
    assert map_verdict(1) == "Runtime Error"
    assert map_verdict(1, timed_out=True) == "Time Limit Exceeded"
    assert map_verdict(1, compilation_failed=True) == "Compilation Error"
    assert map_verdict(1, memory_exceeded=True) == "Memory Limit Exceeded"
    assert map_verdict(1, output_exceeded=True) == "Output Limit Exceeded"
    assert map_verdict(1, internal_error=True) == "Internal Error"


def test_scoring():
    assert calculate_score(5, 10, {"score": 100}, 70, 30, "partial") == 65.0
    assert calculate_score(9, 10, {"score": 100}, 70, 30, "all-or-nothing") == 30.0
    assert calculate_score(10, 10, {"score": 100}, 70, 30, "all-or-nothing") == 100.0
    assert calculate_score(5, 10, None, 70, 30, "partial") == 65.0


def test_ai_response_validation():
    assert validate_ai_response({
        "score": 80, "reason": "ok", "hard_coded": False,
        "suspicious": False, "confidence": 0.9
    })
    assert validate_ai_response({"score": "high"}) is None
    assert validate_ai_response({"score": 101, "reason": "bad", "hard_coded": False,
                                 "suspicious": False, "confidence": 1}) is None


def test_permission_checks(app, client):
    with app.app_context():
        teacher = User(name="T", email="t@example.com",
                       password_hash="x", role="teacher", active=True)
        student = User(name="S", email="s@example.com",
                       password_hash="x", role="student", active=True)
        db.session.add_all([teacher, student])
        db.session.commit()
        tid, sid = teacher.id, student.id
    with client.session_transaction() as sess:
        sess["user_id"] = sid
        sess["role"] = "student"
    assert client.get("/admin").status_code in (302, 403)
    assert client.get("/teacher").status_code == 403


def test_hidden_test_case_leak(app, client):
    with app.app_context():
        problem = Problem(title="P", statement="Public statement",
                          reference_solution="print(1)", starter_code={"python": "print(1)"})
        db.session.add(problem)
        db.session.commit()
        pid = problem.id
    with client.session_transaction() as sess:
        sess["user_id"] = 999
        sess["role"] = "student"
    response = client.get(f"/student/solve/{pid}")
    assert response.status_code in (302, 404, 403)
