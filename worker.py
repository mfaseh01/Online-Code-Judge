import os
import time
import redis
from app import create_app, db, Submission
from runner import run_submission
from judge import evaluate_ai, calculate_score


def main():
    app = create_app()
    redis_client = redis.Redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379/0"))
    app.config["QUEUE"] = redis_client
    with app.app_context():
        while True:
            item = redis_client.brpop("submissions", timeout=5)
            if not item:
                continue
            submission_id = int(item[1])
            submission = db.session.get(Submission, submission_id)
            if not submission:
                continue
            submission.status = "Running"
            db.session.commit()
            from app import Problem, TestCase
            problem = db.session.get(Problem, submission.problem_id)
            cases = TestCase.query.filter_by(problem_id=problem.id).all()
            if submission.is_run:
                cases = [case for case in cases if not case.is_hidden]
            passed, total, verdict, details = run_submission(submission.language, submission.code, cases)
            ai_assessment = evaluate_ai(problem, submission.code)
            problem_score = calculate_score(passed, total, ai_assessment,
                                            problem.execution_weight, problem.ai_weight,
                                            problem.scoring_mode)
            submission.status = "Completed"
            submission.verdict = verdict
            submission.passed = passed
            submission.total = total
            submission.ai_assessment = ai_assessment
            submission.score = problem_score
            submission.execution_score = round(passed / total * 100 if total else 0, 2)
            submission.ai_score = ai_assessment["score"]
            db.session.commit()


if __name__ == "__main__":
    main()
