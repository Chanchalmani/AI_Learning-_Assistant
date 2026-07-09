import json
from typing import Any

import requests


BASE_URL = "http://127.0.0.1:8000"


def print_section(title: str) -> None:
    print(f"\n{'=' * 72}")
    print(title)
    print("=" * 72)


def print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2))


def request_json(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    response = requests.request(
        method,
        f"{BASE_URL}{path}",
        json=payload,
        timeout=240,
    )

    if response.status_code >= 400:
        print(f"Request failed: {response.status_code}")
        print(response.text)
        response.raise_for_status()

    return response.json()


def main() -> None:
    print_section("AI Learning Assistant Use Case")
    print(
        "Scenario: An intermediate backend developer wants to become an AI "
        "engineer by learning LLM APIs, RAG, vector databases, and practical "
        "AI application design."
    )

    learner_profile = {
        "goal_title": "Become a backend AI engineer",
        "experience": "intermediate",
        "known_skills": ["Python", "REST APIs", "SQL"],
        "learning_style": "hands_on",
        "weekly_hours": 8,
    }

    print_section("1. Learner Profile")
    print_json(learner_profile)

    print_section("2. Generate Roadmap")
    roadmap = request_json("POST", "/roadmap", learner_profile)
    print_json(roadmap)

    roadmap_id = roadmap["roadmap_id"]

    print_section("3. Recommend Portfolio Project")
    project = request_json("POST", "/project", {"roadmap_id": roadmap_id})
    print_json(project)

    print_section("4. Ask First Follow-Up Question")
    first_chat = request_json(
        "POST",
        "/chat",
        {
            "roadmap_id": roadmap_id,
            "message": "What should I study first this week?",
        },
    )
    print_json(first_chat)

    print_section("5. Continue Same Chat Session")
    second_chat = request_json(
        "POST",
        "/chat",
        {
            "roadmap_id": roadmap_id,
            "session_id": first_chat["session_id"],
            "message": "Turn that into a two-day checklist.",
        },
    )
    print_json(second_chat)

    print_section("Demo Complete")
    print("The assistant created a roadmap, recommended a project, and continued a context-aware chat session.")


if __name__ == "__main__":
    main()
