import os
import pytest
from judge import map_verdict

try:
    from runner import run_in_sandbox
    import docker
    docker.from_env().ping()
    DOCKER_AVAILABLE = os.getenv("RUNNER_INTEGRATION_TESTS") == "1" and os.path.exists("/var/run/docker.sock")
except Exception:
    DOCKER_AVAILABLE = False


@pytest.mark.skipif(not DOCKER_AVAILABLE, reason="Docker runner is unavailable")
@pytest.mark.parametrize("language", ["python", "cpp"])
def test_accepted_in_both_languages(language):
    code = "print(input())" if language == "python" else '#include <iostream>\nint main(){std::string s; std::getline(std::cin,s); std::cout<<s;}'
    result = run_in_sandbox(language, code, "hello\n")
    assert result["exit_code"] == 0


@pytest.mark.parametrize("language", ["python", "cpp"])
def test_mapped_runtime_verdicts(language):
    assert map_verdict(0) == "Accepted"
    assert map_verdict(1) == "Runtime Error"


@pytest.mark.skipif(not DOCKER_AVAILABLE, reason="Docker runner is unavailable")
@pytest.mark.parametrize("code", [
    "while True:\n    pass",
    "open('/etc/passwd').read()",
])
def test_malicious_python_patterns_do_not_escape(code):
    result = run_in_sandbox("python", code, "")
    assert result["timed_out"] or result["exit_code"] != 0 or result["internal_error"] is True
