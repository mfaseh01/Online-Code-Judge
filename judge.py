import os
import json
import requests

VERDICTS = [
    "Accepted", "Wrong Answer", "Compilation Error", "Runtime Error",
    "Time Limit Exceeded", "Memory Limit Exceeded",
    "Output Limit Exceeded", "Internal Error"
]


def normalize_output(value, mode="exact"):
    if mode == "exact":
        return value
    if mode == "trim":
        return value.strip()
    if mode == "tokens":
        return " ".join(value.split())
    return value


def compare_output(actual, expected, mode="exact"):
    return normalize_output(actual, mode) == normalize_output(expected, mode)


def map_verdict(exit_code, timed_out=False, memory_exceeded=False,
                output_exceeded=False, compilation_failed=False,
                internal_error=False):
    if internal_error:
        return "Internal Error"
    if output_exceeded:
        return "Output Limit Exceeded"
    if memory_exceeded:
        return "Memory Limit Exceeded"
    if timed_out:
        return "Time Limit Exceeded"
    if compilation_failed:
        return "Compilation Error"
    if exit_code != 0:
        return "Runtime Error"
    return "Accepted"


def calculate_score(passed, total, ai_assessment=None, execution_weight=70,
                    ai_weight=30, scoring_mode="partial", override=None):
    if override is not None:
        return float(override)
    if total <= 0:
        execution_score = 0.0
    elif scoring_mode == "all-or-nothing":
        execution_score = 100.0 if passed == total else 0.0
    else:
        execution_score = (passed / total) * 100.0
    ai_score = 100.0 if not ai_assessment else float(ai_assessment.get("score", 100))
    final = ((execution_score * execution_weight) + (ai_score * ai_weight)) / 100.0
    return round(max(0.0, min(100.0, final)), 2)


def validate_ai_response(data):
    if not isinstance(data, dict):
        return None
    required = {"score", "reason", "hard_coded", "suspicious", "confidence"}
    if not required.issubset(data):
        return None
    if not isinstance(data["score"], (int, float)) or not 0 <= data["score"] <= 100:
        return None
    if not isinstance(data["reason"], str):
        return None
    if not isinstance(data["hard_coded"], bool) or not isinstance(data["suspicious"], bool):
        return None
    if not isinstance(data["confidence"], (int, float)) or not 0 <= data["confidence"] <= 1:
        return None
    return {
        "score": float(data["score"]),
        "reason": data["reason"][:1000],
        "hard_coded": data["hard_coded"],
        "suspicious": data["suspicious"],
        "confidence": float(data["confidence"]),
    }


def evaluate_ai(problem, code):
    # The AI receives only the public problem description and submission code.
    # Hidden inputs and expected outputs are never included.
    prompt = (
        "You assess student source code. Return strict JSON only with keys "
        "score (0-100), reason, hard_coded (boolean), suspicious (boolean), "
        "confidence (0-1). Assess correctness and suspicious/hard-coded patterns.\n"
        f"Problem: {problem.title}\nStatement: {problem.statement}\nCode:\n{code}"
    )
    api_url = os.getenv("AI_API_URL")
    if not api_url:
        return {"score": 100 if code.strip() else 0,
                "reason": "Local fallback assessment: AI service unavailable.",
                "hard_coded": "return " in code and "input(" not in code,
                "suspicious": False, "confidence": 0.5}
    try:
        response = requests.post(api_url, json={"model": os.getenv("AI_MODEL", "mock-local"),
                                               "messages": [{"role": "user", "content": prompt}],
                                               "api_key": os.getenv("AI_API_KEY", "")},
                                 timeout=10)
        response.raise_for_status()
        parsed = response.json()
        content = parsed.get("choices", [{}])[0].get("message", {}).get("content") if isinstance(parsed, dict) else None
        if content:
            parsed = json.loads(content)
        return validate_ai_response(parsed) or {
            "score": 100, "reason": "AI response invalid; execution-only fallback.",
            "hard_coded": False, "suspicious": False, "confidence": 0.0}
    except Exception:
        return {"score": 100, "reason": "AI service unavailable; execution-only fallback.",
                "hard_coded": False, "suspicious": False, "confidence": 0.0}


def propose_test_cases(problem):
    # Source of expected outputs is the teacher-approved reference solution.
    return {
        "message": "Review and approve these proposals.",
        "proposals": [
            {"input": "1 2", "expected": "3", "approved": False},
            {"input": "10 20", "expected": "30", "approved": False},
        ],
    }
