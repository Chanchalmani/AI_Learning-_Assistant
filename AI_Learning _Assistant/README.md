"""
test_api.py — Verification script for the AI Learning Assistant backend.

Usage:
    python test_api.py            # full run (calls the local LLM, slower)
    python test_api.py --quick    # quick run: health + validation + missing-roadmap only

Requires the API server to already be running, e.g.:
    uvicorn main:app --reload
"""

import argparse
import sys
import uuid

import requests

BASE_URL = "http://127.0.0.1:8000"

PASS = "PASS"
FAIL = "FAIL"

results = []


def record(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    status = PASS if ok else FAIL
    line = f"[{status}] {name}"
    if detail and not ok:
        line += f" — {detail}"
    print(line)


def check(name, condition, detail=""):
    record(name, bool(condition), detail)
    return bool(condition)


def safe_get(name, url, **kwargs):
    """requests.get that turns network errors into a failed check instead of a crash."""
    try:
        return requests.get(url, **kwargs)
    except requests.exceptions.Timeout:
        check(name, False, f"request timed out after {kwargs.get('timeout')}s")
        return None
    except requests.exceptions.ConnectionError as e:
        check(name, False, f"connection error: {e}")
        return None


def safe_post(name, url, **kwargs):
    """requests.post that turns network errors into a failed check instead of a crash."""
    try:
        return requests.post(url, **kwargs)
    except requests.exceptions.Timeout:
        check(name, False, f"request timed out after {kwargs.get('timeout')}s (endpoint may be falling through to the LLM instead of failing validation first)")
        return None
    except requests.exceptions.ConnectionError as e:
        check(name, False, f"connection error: {e}")
        return None


# --------------------------------------------------------------------------
# Health check
# --------------------------------------------------------------------------

def test_health():
    print("\n=== Health check ===")
    resp = safe_get("GET /health returns 200", f"{BASE_URL}/health", timeout=10)
    if resp is None:
        print(f"Could not reach {BASE_URL}/health. Is the server running (uvicorn main:app --reload)?")
        sys.exit(1)

    check("GET /health returns 200", resp.status_code == 200, f"got {resp.status_code}")
    try:
        body = resp.json()
        check("GET /health returns status ok", body.get("status") == "ok", f"got {body}")
    except ValueError:
        check("GET /health returns JSON", False, "response was not valid JSON")


# --------------------------------------------------------------------------
# Payload matching the assignment brief's exact request example
# --------------------------------------------------------------------------

ROADMAP_PAYLOAD = {
    "goal_title": "Backend Developer",
    "experience": "intermediate",  # your API enforces beginner/intermediate/advanced
    "known_skills": ["Python", "SQL"],
    "learning_style": "hands_on",  # your API enforces visual/reading/hands_on/mixed
    "weekly_hours": 15,
}

# Keys the assignment's "Expected Response" shows for each endpoint.
ROADMAP_RESPONSE_KEYS = {"roadmap_id", "estimated_hours", "skills", "tasks"}
TASK_KEYS = {"title", "estimated_hours", "subtasks"}
PROJECT_RESPONSE_KEYS = {
    "title",
    "difficulty",
    "estimated_hours",
    "tech_stack",
    "features",
    "why_this_project",
}
CHAT_RESPONSE_KEYS = {"response", "follow_up_questions"}


# --------------------------------------------------------------------------
# Validation checks (no LLM calls — should fail fast on request validation)
# --------------------------------------------------------------------------

def test_validation():
    print("\n=== Validation checks ===")

    # weekly_hours must be a positive number
    name = "POST /roadmap rejects weekly_hours=0"
    bad_hours = dict(ROADMAP_PAYLOAD, weekly_hours=0)
    resp = safe_post(name, f"{BASE_URL}/roadmap", json=bad_hours, timeout=15)
    if resp is not None:
        check(name, resp.status_code == 422, f"got {resp.status_code}: {resp.text[:200]}")

    name = "POST /roadmap rejects negative weekly_hours"
    bad_hours_negative = dict(ROADMAP_PAYLOAD, weekly_hours=-5)
    resp = safe_post(name, f"{BASE_URL}/roadmap", json=bad_hours_negative, timeout=15)
    if resp is not None:
        check(name, resp.status_code == 422, f"got {resp.status_code}: {resp.text[:200]}")

    # weekly_hours must be numeric
    name = "POST /roadmap rejects non-numeric weekly_hours"
    bad_hours_type = dict(ROADMAP_PAYLOAD, weekly_hours="fifteen")
    resp = safe_post(name, f"{BASE_URL}/roadmap", json=bad_hours_type, timeout=15)
    if resp is not None:
        check(name, resp.status_code == 422, f"got {resp.status_code}: {resp.text[:200]}")

    # known_skills must be a list, not a bare string
    name = "POST /roadmap rejects known_skills that isn't a list"
    bad_skills_type = dict(ROADMAP_PAYLOAD, known_skills="Python")
    resp = safe_post(name, f"{BASE_URL}/roadmap", json=bad_skills_type, timeout=15)
    if resp is not None:
        check(name, resp.status_code == 422, f"got {resp.status_code}: {resp.text[:200]}")

    # missing required field
    name = "POST /roadmap rejects missing goal_title"
    missing_field = dict(ROADMAP_PAYLOAD)
    del missing_field["goal_title"]
    resp = safe_post(name, f"{BASE_URL}/roadmap", json=missing_field, timeout=15)
    if resp is not None:
        check(name, resp.status_code == 422, f"got {resp.status_code}: {resp.text[:200]}")


# --------------------------------------------------------------------------
# Missing-roadmap checks (no LLM calls needed — should 404 before any generation)
# --------------------------------------------------------------------------

def test_missing_roadmap():
    print("\n=== Missing-roadmap checks ===")
    fake_id = str(uuid.uuid4())

    name = "POST /project with unknown roadmap_id returns 404"
    resp = safe_post(name, f"{BASE_URL}/project", json={"roadmap_id": fake_id}, timeout=15)
    if resp is not None:
        check(name, resp.status_code == 404, f"got {resp.status_code}: {resp.text[:200]}")

    name = "POST /chat with unknown roadmap_id returns 404"
    resp = safe_post(
        name,
        f"{BASE_URL}/chat",
        json={"roadmap_id": fake_id, "message": "What should I do first?"},
        timeout=15,
    )
    if resp is not None:
        check(name, resp.status_code == 404, f"got {resp.status_code}: {resp.text[:200]}")


# --------------------------------------------------------------------------
# Full workflow (calls the local LLM — slower)
# --------------------------------------------------------------------------

def _check_keys_present(name, body, expected_keys):
    """Check that all expected_keys are present in body (extra keys are fine)."""
    missing = expected_keys - set(body.keys())
    check(name, not missing, f"missing keys: {sorted(missing)} — got keys: {sorted(body.keys())}")


def test_full_workflow():
    print("\n=== Full workflow (roadmap -> project -> chat) ===")

    print("Creating roadmap (this calls the local model, may take a while)...")
    name = "POST /roadmap returns 200"
    resp = safe_post(name, f"{BASE_URL}/roadmap", json=ROADMAP_PAYLOAD, timeout=180)
    if resp is None:
        return
    if not check(name, resp.status_code == 200, f"got {resp.status_code}: {resp.text[:300]}"):
        return

    try:
        roadmap_body = resp.json()
    except ValueError:
        check("POST /roadmap returns JSON", False, "response was not valid JSON")
        return

    _check_keys_present("POST /roadmap response has roadmap_id/estimated_hours/skills/tasks", roadmap_body, ROADMAP_RESPONSE_KEYS)

    roadmap_id = roadmap_body.get("roadmap_id")
    if not roadmap_id:
        print("No roadmap_id returned — skipping /project and /chat checks that depend on it.")
        return

    tasks = roadmap_body.get("tasks")
    if isinstance(tasks, list) and tasks:
        _check_keys_present("POST /roadmap task objects have title/estimated_hours/subtasks", tasks[0], TASK_KEYS)
        subtasks = tasks[0].get("subtasks")
        check(
            "POST /roadmap subtasks contain a title field",
            isinstance(subtasks, list) and subtasks and "title" in subtasks[0],
            f"got {subtasks}",
        )
    else:
        check("POST /roadmap tasks is a non-empty list", False, f"got {tasks}")

    # --- Project recommendation from a stored roadmap ---
    print("Requesting project recommendation from roadmap_id...")
    name = "POST /project with roadmap_id returns 200"
    resp = safe_post(name, f"{BASE_URL}/project", json={"roadmap_id": roadmap_id}, timeout=180)
    if resp is not None and check(name, resp.status_code == 200, f"got {resp.status_code}: {resp.text[:300]}"):
        try:
            project_body = resp.json()
            _check_keys_present(
                "POST /project (roadmap_id) response matches expected schema",
                project_body,
                PROJECT_RESPONSE_KEYS,
            )
        except ValueError:
            check("POST /project (roadmap_id) returns JSON", False, "response was not valid JSON")

    # --- Project recommendation from an ad hoc goal_title + skills (no roadmap) ---
    print("Requesting project recommendation from an ad hoc goal_title/skills list...")
    adhoc_payload = {
        "goal_title": "Backend Developer",
        "skills": ["Python", "FastAPI", "SQL"],
    }
    name = "POST /project with ad hoc goal_title/skills returns 200"
    resp = safe_post(name, f"{BASE_URL}/project", json=adhoc_payload, timeout=180)
    if resp is not None and check(name, resp.status_code == 200, f"got {resp.status_code}: {resp.text[:300]}"):
        try:
            adhoc_project_body = resp.json()
            _check_keys_present(
                "POST /project (ad hoc) response matches expected schema",
                adhoc_project_body,
                PROJECT_RESPONSE_KEYS,
            )
        except ValueError:
            check("POST /project (ad hoc) returns JSON", False, "response was not valid JSON")

    # --- Chat: single-turn request matching the assignment's exact example ---
    print("Sending chat message...")
    name = "POST /chat returns 200"
    resp = safe_post(
        name,
        f"{BASE_URL}/chat",
        json={"roadmap_id": roadmap_id, "message": "Can I learn Docker before PostgreSQL?"},
        timeout=180,
    )
    if resp is None:
        return
    if not check(name, resp.status_code == 200, f"got {resp.status_code}: {resp.text[:300]}"):
        return

    try:
        chat_body = resp.json()
    except ValueError:
        check("POST /chat returns JSON", False, "response was not valid JSON")
        return

    _check_keys_present("POST /chat response has response/follow_up_questions", chat_body, CHAT_RESPONSE_KEYS)
    check(
        "POST /chat follow_up_questions is a list",
        isinstance(chat_body.get("follow_up_questions"), list),
        f"got {chat_body.get('follow_up_questions')}",
    )

    # --- Chat: bonus conversation-history behavior (your implementation adds session_id) ---
    session_id = chat_body.get("session_id")
    if session_id:
        print("session_id present — verifying conversation continuity (bonus feature)...")
        name = "POST /chat (continued session) returns 200"
        resp = safe_post(
            name,
            f"{BASE_URL}/chat",
            json={
                "roadmap_id": roadmap_id,
                "session_id": session_id,
                "message": "Can you give me a resource for that?",
            },
            timeout=180,
        )
        if resp is not None and check(name, resp.status_code == 200, f"got {resp.status_code}: {resp.text[:300]}"):
            try:
                follow_up_body = resp.json()
                check(
                    "POST /chat (continued session) keeps same session_id",
                    follow_up_body.get("session_id") == session_id,
                    f"got {follow_up_body.get('session_id')}",
                )
            except ValueError:
                check("POST /chat (continued session) returns JSON", False, "response was not valid JSON")
    else:
        print("No session_id in chat response — skipping conversation-continuity check.")


# --------------------------------------------------------------------------
# Summary
# --------------------------------------------------------------------------

def print_summary():
    print("\n=== Summary ===")
    total = len(results)
    passed = sum(1 for _, ok, _ in results if ok)
    failed = total - passed
    print(f"{passed}/{total} checks passed")
    if failed:
        print(f"{failed} check(s) failed:")
        for name, ok, detail in results:
            if not ok:
                print(f"  - {name}" + (f" ({detail})" if detail else ""))
    return failed == 0


def main():
    parser = argparse.ArgumentParser(description="Verify the AI Learning Assistant backend API.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run only health, validation, and missing-roadmap checks (no calls to the local model).",
    )
    args = parser.parse_args()

    test_health()
    test_validation()
    test_missing_roadmap()

    if not args.quick:
        test_full_workflow()
    else:
        print("\n(Skipping full workflow — run without --quick to exercise roadmap/project/chat generation.)")

    ok = print_summary()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
