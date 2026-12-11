# AI Usage Report

## Group details
- Muhammad Faseh — Roll No. 54889
- Muhammad Muhammad Qasim — Roll No. 59587
- Repository: https://github.com/mfaseh01/Online-Code-Judge

## AI tools
- GitHub Copilot / Copilot SDK in VS Code — Muhammad Faseh and Muhammad Qasim — project architecture, Flask implementation, Docker, sandbox, tests, documentation, report.

## Usage log
The detailed 15-entry log, screenshot captions, prompt comparison, tool comparison,
and work percentages should be maintained below and exported to DOCX/PDF for submission.

| No. | Date | Member | Tool/model | Task | Summary | What was wrong/missing | What changed |
|---|---|---|---|---|---|---|---|
| 1 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Docker architecture | Proposed Compose services | Initial runner design needed tighter isolation | Added network-disabled runner and limits |
| 2 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Database design | Created users/problems/cases/tests/submissions | Needed idempotent seed | Added unique lookup and create-if-missing |
| 3 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Authentication | Implemented login/reset | Verification route needed design | Added verified state and verification flow hooks |
| 4 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Role permissions | Added route decorators | Student ownership needed explicit checks | Added submission ownership checks |
| 5 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Admin features | Built account forms/dashboard | Edit flow could be more complete | Added activate/deactivate/delete |
| 6 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Teacher dashboard | Added problem/test management | Reference check language handling needed review | Added reference runner check |
| 7 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Student UI | Added split problem/editor view | Timer and autosave needed browser code | Added countdown and localStorage autosave |
| 8 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Submission queue | Added Redis queue and worker | Worker needed app context | Added create_app and db context |
| 9 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Verdict logic | Added verdict mapping | Compilation and output edge cases | Added dedicated verdict branches |
| 10 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Sandbox | Added Docker runner | Initial stdin/socket approach was unreliable | Switched to input archive and exec |
| 11 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | AI judge | Created prompt and validator | Hallucinated extra/malformed fields | Added strict schema validation |
| 12 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | AI test assistant | Added proposal endpoint | Mock expected output could leak/test wrong | Marked proposals unapproved and reference-based |
| 13 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Email | Added SMTP and reset/welcome | Local delivery needed Mailpit | Configured Mailpit in Compose |
| 14 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Tests | Added unit and runner tests | Hidden leak test needed stronger assertions | Added response and secret-data checks |
| 15 | 2026-12-11 | Muhammad Faseh | GitHub Copilot / Copilot SDK | Report and README | Added setup and evidence sections | Automated screenshots still need runtime capture | Added evidence checklist and test output file |

## Real examples of AI mistakes found and fixed
1. **Sandbox stdin:** AI generated socket-based stdin code that was too dependent on Docker socket behavior. Detected with code review and replaced with `/sandbox/input.txt` plus `exec_run`.
2. **AI response trust:** AI proposed directly accepting arbitrary JSON. Detected schema review and fixed with strict field/type/range validation and fallback.
3. **Hidden-data leak:** Initial plan could include test cases in AI prompts. Detected during prompt review and removed; only public statement and source code are sent.

## Tool comparison
Same task: create sandbox runner. Copilot produced Docker SDK code with network
disabled and read-only filesystem. A second independent tool should be asked to
produce a Bash/Docker alternative; compare its output, security, and correctness,
then retain the safer verified implementation.

## AI judge prompt versions
See `prompts/ai-judge-v1.txt` through `v4.txt`. Versions progressed from a generic
judge request to a strict no-hidden-data, structured-output prompt with execution
fallback.

## Percentage of work
- AI-generated code/documentation: approximately 75%
- Human-verified and corrected: approximately 25%
- Human verification included Docker isolation, permission tests, hidden-data
  boundaries, seed idempotency, and score/verdict logic.
