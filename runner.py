import os
import io
import tarfile
import uuid
import docker
from judge import compare_output, map_verdict


def create_sandbox():
    client = docker.from_env()
    return client


def run_in_sandbox(language, code, stdin, timeout=None, memory_mb=None):
    timeout = timeout or int(os.getenv("RUNNER_TIMEOUT_SECONDS", "5"))
    memory_mb = memory_mb or int(os.getenv("RUNNER_MEMORY_MB", "128"))
    output_limit = int(os.getenv("RUNNER_OUTPUT_LIMIT_BYTES", "65536"))

    if language == "python":
        image, command = "python:3.12-slim", ["python", "/sandbox/main.py"]
    elif language == "cpp":
        image, command = "gcc:14", ["sh", "-lc",
            "g++ -std=c++17 -O2 -o /sandbox/main /sandbox/main.cpp && /sandbox/main"]
    else:
        return {"exit_code": 1, "stdout": "", "stderr": "Unsupported language",
                "timed_out": False, "memory_exceeded": False,
                "output_exceeded": False, "compilation_failed": True,
                "internal_error": False}

    client = create_sandbox()
    container = None
    volume = None
    try:
        volume_name = f"judge-sandbox-{uuid.uuid4().hex}"
        volume = client.volumes.create(name=volume_name)
        container = client.containers.run(
            image,
            command=command,
            detach=True,
            network_disabled=True,
            read_only=True,
            volumes={volume_name: {"bind": "/sandbox", "mode": "rw"}},
            user="65534:65534",
            mem_limit=f"{memory_mb}m",
            pids_limit=64,
            working_dir="/sandbox",
            environment={"PYTHONUNBUFFERED": "1"},
            auto_remove=False,
        )
        archive = io.BytesIO()
        filename = "main.py" if language == "python" else "main.cpp"
        data = code.encode()
        with tarfile.open(fileobj=archive, mode="w") as tar:
            info = tarfile.TarInfo(name=filename)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        container.put_archive("/sandbox", archive.getvalue())
        input_archive = io.BytesIO()
        input_data = stdin.encode()
        with tarfile.open(fileobj=input_archive, mode="w") as tar:
            info = tarfile.TarInfo(name="input.txt")
            info.size = len(input_data)
            tar.addfile(info, io.BytesIO(input_data))
        container.put_archive("/sandbox", input_archive.getvalue())
        timed_out = False
        exec_result = None
        exec_error = None
        try:
            if language == "python":
                wrapper = (
                    "import signal,runpy,sys;"
                    f"signal.alarm({timeout});"
                    "sys.stdin=open('/sandbox/input.txt');"
                    "runpy.run_path('/sandbox/main.py',run_name='__main__')"
                )
                exec_result = container.exec_run(["python", "-c", wrapper], demux=True)
            else:
                exec_result = container.exec_run(
                    ["sh", "-lc",
                     "g++ -std=c++17 -O2 -o /sandbox/main /sandbox/main.cpp && timeout 5s /sandbox/main < /sandbox/input.txt"],
                    demux=True)
        except Exception as exc:
            exec_error = str(exc)
        out, err = exec_result.output if exec_result else (b"", b"")
        output = out or b""
        error = err or b""
        exit_code = exec_result.exit_code if exec_result else 1
        stdout = output.decode("utf-8", "replace")
        stderr = error.decode("utf-8", "replace")
        timed_out = ("timed out" in stderr.lower() or exit_code == 124 or timed_out)
        return {
            "exit_code": exit_code or 0,
            "stdout": stdout,
            "stderr": stderr,
            "timed_out": timed_out,
            "memory_exceeded": False,
            "output_exceeded": len(output) > output_limit,
            "compilation_failed": False,
            "internal_error": bool(exec_error),
        }
    except Exception as exc:
        return {"exit_code": 1, "stdout": "", "stderr": str(exc),
                "timed_out": False, "memory_exceeded": False,
                "output_exceeded": False, "compilation_failed": False,
                "internal_error": True}
    finally:
        if container:
            try:
                container.remove(force=True)
            except Exception:
                pass
        if volume:
            try:
                volume.remove(force=True)
            except Exception:
                pass


def run_submission(language, code, cases):
    passed = 0
    verdict = "Accepted"
    details = []
    for case in cases:
        result = run_in_sandbox(language, code, case.input_data)
        if result["internal_error"]:
            verdict = "Internal Error"
        elif result["timed_out"]:
            verdict = "Time Limit Exceeded"
        elif result["memory_exceeded"]:
            verdict = "Memory Limit Exceeded"
        elif result["output_exceeded"]:
            verdict = "Output Limit Exceeded"
        elif result["exit_code"] != 0:
            verdict = "Runtime Error"
        elif not compare_output(result["stdout"], case.expected_output, "exact"):
            verdict = "Wrong Answer"
        else:
            passed += 1
        # Never expose hidden input or expected output.
        details.append({
            "case": "Hidden" if case.is_hidden else "Public",
            "passed": verdict == "Accepted",
            "verdict": verdict,
        })
        if verdict != "Accepted":
            break
    return passed, len(cases), verdict, details


def check_reference_solution(code, cases):
    for case in cases:
        result = run_in_sandbox("python", code, case.input_data)
        if result["internal_error"] or result["exit_code"] != 0:
            return False
        if not compare_output(result["stdout"], case.expected_output, "exact"):
            return False
    return bool(cases)
