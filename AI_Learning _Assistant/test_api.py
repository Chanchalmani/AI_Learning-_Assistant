import argparse
from dataclasses import dataclass
from typing import Any

import requests


BASE_URL = "http://127.0.0.1:8000"


@dataclass
class TestResult:
    name: str
    passed: bool
    detail: str = ""


def request_json(method: str, path: str, **kwargs: Any) -> requests.Response:
    timeout = kwargs.pop("timeout", 120)
    try:
        return requests.request(method, f"{BASE_URL}{path}", timeout=timeout, **kwargs)
    except requests.Timeout as exc:
        raise RuntimeError(
            f"{method} {path} timed out after {timeout} seconds. "
            "The local model may still be generating. Try --quick first, or wait longer for the full run."
        ) from exc
    except requests.ConnectionError as exc:
        raise RuntimeError(
            f"Could not connect to {BASE_URL}. Start the FastAPI server with: uvicorn main:app --reload"
        ) from exc


def expect_status(name: str, response: requests.Response, expected_status: int) -> TestResult:
    if response.status_code == expected_status:
        return TestResult(name=name, passed=True)

    return TestResult(
        name=name,
        passed=False,
        detail=f"Expected {expected_status}, got {response.status_code}. Body: {response.text}",
    )


def expect_keys(name: str, payload: dict[str, Any], keys: set[str]) -> TestResult:
    missing = keys - set(payload)
    if not missing:
        return TestResult(name=name, passed=True)
    return TestResult(name=name, passed=False, detail=f"Missing keys: {sorted(missing)}")


def print_result(result: TestResult) -> None:
    marker = "PASS" if result.passed else "FAIL"
    print(f"[{marker}] {result.name}")
    if result.detail:
        print(f"       {result.detail}")


def test_health() -> TestResult:
    response = request_json("GET", "/health", timeout=30)
    result = expect_status("health endpoint returns 200", response, 200)
    if not result.passed:
        return result
    payload = response.json()
    if payload != {"status": "ok"}:
        return TestResult("health endpoint returns status ok", False, f"Unexpected body: {payload}")
    return TestResult("health endpoint returns status ok", True)


def test_invalid_weekly_hours() -> TestResult:
    response = request_json(
        "POST",
        "/roadmap",
        json={
            "goal_title": "Invalid hours",
            "experience": "beginner",
            "known_skills": [],
            "learning_style": "mixed",
            "weekly_hours": -5,
        },
        timeout=30,
    )
    return expect_status("roadmap rejects negative weekly hours", response, 422)


def test_invalid_experience() -> TestResult:
    response = request_json(
        "POST",
        "/roadmap",
        json={
            "goal_title": "Learn machine learning",
            "experience": "expert",
            "known_skills": ["Python"],
            "learning_style": "mixed",
            "weekly_hours": 5,
        },
        timeout=30,
    )
    return expect_status("roadmap rejects invalid experience enum", response, 422)


def test_missing_project_inputs() -> TestResult:
    response = request_json("POST", "/project", json={}, timeout=30)
    return expect_status("project rejects missing roadmap or goal plus skills", response, 422)


def test_unknown_project_roadmap() -> TestResult:
    response = request_json("POST", "/project", json={"roadmap_id": "missing-roadmap-id"}, timeout=30)
    return expect_status("project returns 404 for unknown roadmap", response, 404)


def test_unknown_chat_roadmap() -> TestResult:
    response = request_json(
        "POST",
        "/chat",
        json={"roadmap_id": "missing-roadmap-id", "message": "What should I do?"},
        timeout=30,
    )
    return expect_status("chat returns 404 for unknown roadmap", response, 404)


def create_roadmap() -> tuple[TestResult, dict[str, Any] | None]:
    print("Running full test: generating roadmap with the local model. This can take a few minutes...")
    response = request_json(
        "POST",
        "/roadmap",
        json={
            "goal_title": "Become a backend AI engineer",
            "experience": "intermediate",
            "known_skills": ["Python", "REST APIs"],
            "learning_style": "hands_on",
            "weekly_hours": 8,
        },
        timeout=240,
    )
    status = expect_status("roadmap creates a learning plan", response, 201)
    if not status.passed:
        return status, None

    payload = response.json()
    keys = expect_keys(
        "roadmap response includes required fields",
        payload,
        {"roadmap_id", "goal_title", "summary", "estimated_weeks", "skills", "milestones"},
    )
    if not keys.passed:
        return keys, None

    if not payload["skills"]:
        return TestResult("roadmap includes at least one skill", False, "skills was empty"), None

    return TestResult("roadmap creates a learning plan", True), payload


def test_project_from_roadmap(roadmap_id: str) -> TestResult:
    print("Running full test: generating project from saved roadmap...")
    response = request_json("POST", "/project", json={"roadmap_id": roadmap_id}, timeout=180)
    status = expect_status("project can be generated from roadmap_id", response, 200)
    if not status.passed:
        return status
    return expect_keys(
        "project response includes required fields",
        response.json(),
        {
            "title",
            "difficulty",
            "overview",
            "learning_outcomes",
            "requirements",
            "implementation_steps",
            "extension_ideas",
        },
    )


def test_project_from_goal_and_skills() -> TestResult:
    print("Running full test: generating project from direct goal and skills...")
    response = request_json(
        "POST",
        "/project",
        json={
            "goal_title": "Build practical AI APIs",
            "skills": ["FastAPI", "RAG", "SQLite", "prompt design"],
        },
        timeout=180,
    )
    status = expect_status("project can be generated from direct goal and skills", response, 200)
    if not status.passed:
        return status
    return expect_keys(
        "direct project response includes required fields",
        response.json(),
        {"title", "difficulty", "overview", "implementation_steps"},
    )


def test_chat_new_session(roadmap_id: str) -> tuple[TestResult, str | None]:
    print("Running full test: asking first chat question...")
    response = request_json(
        "POST",
        "/chat",
        json={
            "roadmap_id": roadmap_id,
            "message": "What should I study first this week?",
        },
        timeout=180,
    )
    status = expect_status("chat creates a new session", response, 200)
    if not status.passed:
        return status, None

    payload = response.json()
    keys = expect_keys("chat response includes required fields", payload, {"session_id", "response", "follow_up_questions"})
    if not keys.passed:
        return keys, None

    if not payload["response"]:
        return TestResult("chat response is non-empty", False, "response was empty"), None

    return TestResult("chat creates a new session", True), payload["session_id"]


def test_chat_existing_session(roadmap_id: str, session_id: str) -> TestResult:
    print("Running full test: continuing the same chat session...")
    response = request_json(
        "POST",
        "/chat",
        json={
            "roadmap_id": roadmap_id,
            "session_id": session_id,
            "message": "Can you turn that into a two-day checklist?",
        },
        timeout=180,
    )
    status = expect_status("chat accepts an existing session", response, 200)
    if not status.passed:
        return status

    payload = response.json()
    if payload.get("session_id") != session_id:
        return TestResult(
            "chat preserves the existing session_id",
            False,
            f"Expected {session_id}, got {payload.get('session_id')}",
        )
    return TestResult("chat preserves the existing session_id", True)


def run_quick_tests() -> list[TestResult]:
    return [
        test_health(),
        test_invalid_weekly_hours(),
        test_invalid_experience(),
        test_missing_project_inputs(),
        test_unknown_project_roadmap(),
        test_unknown_chat_roadmap(),
    ]


def run_full_tests() -> list[TestResult]:
    results = run_quick_tests()

    roadmap_result, roadmap = create_roadmap()
    results.append(roadmap_result)
    if not roadmap:
        return results

    roadmap_id = roadmap["roadmap_id"]
    results.append(test_project_from_roadmap(roadmap_id))
    results.append(test_project_from_goal_and_skills())

    chat_result, session_id = test_chat_new_session(roadmap_id)
    results.append(chat_result)
    if session_id:
        results.append(test_chat_existing_session(roadmap_id, session_id))

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run API checks against the AI Learning Assistant server.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run only validation and not-found checks that do not call the local model.",
    )
    args = parser.parse_args()

    try:
        results = run_quick_tests() if args.quick else run_full_tests()
    except KeyboardInterrupt:
        print("\nStopped by user. The API request was still waiting for the local model to respond.")
        print("Run `python test_api.py --quick` for fast checks, or wait longer during the full test.")
        raise SystemExit(130)
    except RuntimeError as exc:
        print(f"\n{exc}")
        raise SystemExit(1)
    for result in results:
        print_result(result)

    failed = [result for result in results if not result.passed]
    print(f"\n{len(results) - len(failed)} passed, {len(failed)} failed")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
