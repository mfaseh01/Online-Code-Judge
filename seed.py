import os
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash
from app import create_app, db, User, Problem, TestCase, Test, Submission


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            db.session.add(User(name="System Admin", email=admin_email,
                                password_hash=generate_password_hash(os.getenv("ADMIN_PASSWORD", "Admin@123")),
                                role="admin", active=True, verified=True))

        for index in (1, 2):
            email = os.getenv(f"JUDGE{index}_EMAIL", f"judge{index}@example.com")
            password = os.getenv(f"JUDGE{index}_PASSWORD", "Judge@123")
            if not User.query.filter_by(email=email).first():
                db.session.add(User(name=f"Judge {index}", email=email,
                                    password_hash=generate_password_hash(password),
                                    role="teacher", active=True, verified=True))

        student_password = os.getenv("STUDENT_PASSWORD", "Student@123")
        for index in range(1, 11):
            email = f"student{index}@example.com"
            if not User.query.filter_by(email=email).first():
                db.session.add(User(name=f"Student {index}", email=email,
                                    password_hash=generate_password_hash(student_password),
                                    role="student", active=True, verified=True))
        db.session.commit()

        judge = User.query.filter_by(role="teacher").first()
        problem_templates = [
            ("Add Two Numbers", "Read two integers and print their sum.", "5 7"),
            ("Multiply Two Numbers", "Read two integers and print their product.", "5 7"),
            ("Absolute Difference", "Read two integers and print their absolute difference.", "5 7"),
            ("Maximum of Two", "Read two integers and print the larger value.", "5 7"),
            ("Minimum of Two", "Read two integers and print the smaller value.", "5 7"),
            ("Count to N", "Read N and print the integers from 1 to N separated by spaces.", "5"),
            ("Sum 1 to N", "Read N and print the sum of integers from 1 to N.", "5"),
            ("Even or Odd", "Read an integer and print EVEN or ODD.", "7"),
            ("Reverse a String", "Read a line of text and print it reversed.", "hello"),
            ("String Length", "Read a line of text and print its length.", "judge"),
        ]

        for index, (title, statement, sample) in enumerate(problem_templates, 1):
            problem = Problem.query.filter_by(title=title).first()
            if problem:
                continue
            problem = Problem(
                title=title, statement=f"{statement}\n\nSample input: {sample}",
                difficulty=["Easy", "Medium"][index % 2],
                published=True, scoring_mode="partial" if index % 2 else "all-or-nothing",
                execution_weight=70, ai_weight=30,
                reference_solution=_seed_reference(index),
                starter_code={
                    "python": _seed_starter(index, "python"),
                    "cpp": _seed_starter(index, "cpp"),
                },
                creator_id=judge.id)
            db.session.add(problem)
            db.session.flush()
            cases = _seed_cases(index)
            for case_index, (inp, out) in enumerate(cases):
                db.session.add(TestCase(problem_id=problem.id, input_data=inp,
                                        expected_output=out, is_hidden=case_index >= 2,
                                        approved=True))

        db.session.commit()

        if not Test.query.first():
            first_problem = Problem.query.filter_by(published=True).first()
            db.session.add(Test(
                title="Ready Practice Test",
                access_code="DEMO2026",
                start_at=datetime.utcnow() - timedelta(days=1),
                end_at=datetime.utcnow() + timedelta(days=30),
                duration_minutes=90,
                problem_ids=[first_problem.id]))
            db.session.commit()

        test = Test.query.first()
        sample_users = User.query.filter_by(role="student").limit(3).all()
        problems = Problem.query.limit(3).all()
        if Submission.query.count() == 0:
            for user in sample_users:
                for problem in problems[:2]:
                    db.session.add(Submission(
                        user_id=user.id, problem_id=problem.id, test_id=test.id,
                        language="python",
                        code=_seed_starter(1, "python"),
                        status="Completed", verdict="Wrong Answer",
                        passed=1, total=10, score=25.0, execution_score=10.0,
                        ai_score=60.0,
                        ai_assessment={"score": 60, "reason": "Seeded sample.",
                                       "hard_coded": False, "suspicious": False,
                                       "confidence": 0.8}))
            db.session.commit()

        print("Seed completed: 1 admin, 2 judges, 10 students, 10 problems.")
        print("Demo login: admin@example.com / Admin@123")
        print("Judge login: judge1@example.com / Judge@123")
        print("Student login: student1@example.com / Student@123")
        print("Test access code: DEMO2026")


def _seed_reference(index):
    if index == 1:
        return "a,b=map(int,input().split())\nprint(a+b)"
    if index == 2:
        return "a,b=map(int,input().split())\nprint(a*b)"
    if index == 3:
        return "a,b=map(int,input().split())\nprint(abs(a-b))"
    if index == 4:
        return "a,b=map(int,input().split())\nprint(max(a,b))"
    if index == 5:
        return "a,b=map(int,input().split())\nprint(min(a,b))"
    if index == 6:
        return "n=int(input())\nprint(*range(1,n+1))"
    if index == 7:
        return "n=int(input())\nprint(n*(n+1)//2)"
    if index == 8:
        return "n=int(input())\nprint('EVEN' if n%2==0 else 'ODD')"
    if index == 9:
        return "print(input().strip()[::-1])"
    return "print(len(input().strip()))"


def _seed_starter(index, language):
    if language == "cpp":
        return "#include <iostream>\nusing namespace std;\nint main() {\n    // Write solution\n    return 0;\n}"
    if index == 6:
        return "n = int(input())\n"
    if index in (7, 8):
        return "n = int(input())\n"
    if index in (9, 10):
        return "text = input()\n"
    return "a, b = map(int, input().split())\n"


def _seed_cases(index):
    if index == 1:
        public = [("1 2", "3"), ("10 20", "30")]
    elif index == 2:
        public = [("1 2", "2"), ("10 20", "200")]
    elif index == 3:
        public = [("1 2", "1"), ("10 20", "10")]
    elif index == 4:
        public = [("1 2", "2"), ("10 20", "20")]
    elif index == 5:
        public = [("1 2", "1"), ("10 20", "10")]
    elif index == 6:
        public = [("3", "1 2 3"), ("5", "1 2 3 4 5")]
    elif index == 7:
        public = [("3", "6"), ("5", "15")]
    elif index == 8:
        public = [("7", "ODD"), ("8", "EVEN")]
    elif index == 9:
        public = [("hello", "olleh"), ("judge", "egd uj".replace(" ", ""))]
    else:
        public = [("hello", "5"), ("judge", "5")]
    hidden = []
    for value in range(1, 9):
        if index == 1:
            hidden.append((f"{value} {value+1}", str(value * 2 + 1)))
        elif index == 2:
            hidden.append((f"{value} {value+1}", str(value * (value + 1))))
        elif index == 3:
            hidden.append((f"{value} {value+5}", str(5)))
        elif index == 4:
            hidden.append((f"{value} {value+5}", str(value + 5)))
        elif index == 5:
            hidden.append((f"{value} {value+5}", str(value)))
        elif index == 6:
            hidden.append((str(value), " ".join(str(i) for i in range(1, value + 1))))
        elif index == 7:
            hidden.append((str(value), str(value * (value + 1) // 2)))
        elif index == 8:
            hidden.append((str(value), "EVEN" if value % 2 == 0 else "ODD"))
        elif index == 9:
            hidden.append((f"s{value}", f"{value}s"[::-1]))
        else:
            hidden.append((f"word{value}", str(5 + len(str(value)))))
    return public + hidden


if __name__ == "__main__":
    seed()
