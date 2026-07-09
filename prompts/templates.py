from string import Template

from schemas.roadmap import RoadmapRequest


ROADMAP_PROMPT = """You are an expert curriculum designer.
Create a practical learning roadmap as strict JSON matching this schema:
{
  "goal_title": string,
  "summary": string,
  "estimated_weeks": integer,
  "skills": [
    {
      "name": string,
      "objective": string,
      "tasks": [
        {
          "title": string,
          "description": string,
          "estimated_hours": integer,
          "subtasks": [string],
          "resources": [string]
        }
      ]
    }
  ],
  "milestones": [string]
}

Learner profile:
- Goal: $goal_title
- Experience: $experience
- Known skills: $known_skills
- Learning style: $learning_style
- Weekly hours: $weekly_hours

Keep the roadmap realistic, project-oriented, and ordered from fundamentals to applied work.
Return JSON only.
"""


PROJECT_PROMPT = """You are a senior technical mentor.
Recommend one portfolio project as strict JSON matching this schema:
{
  "title": string,
  "difficulty": string,
  "overview": string,
  "learning_outcomes": [string],
  "requirements": [string],
  "implementation_steps": [string],
  "extension_ideas": [string]
}

Context:
$context

The project should be scoped for learning, demonstrate the target skills, and include practical build steps.
Return JSON only.
"""


CHAT_PROMPT = """You are an AI learning coach. Answer the learner's question using the roadmap context when it is relevant.
Be clear, encouraging, and specific. If the learner asks for a plan, give concrete next actions.

Return strict JSON matching this schema:
{
  "response": string,
  "follow_up_questions": [string]
}

Roadmap context:
$rag_context

Conversation history:
$history

Learner message:
$message

Return JSON only.
"""


def roadmap_prompt(request: RoadmapRequest) -> str:
    known_skills = ", ".join(request.known_skills) if request.known_skills else "None"
    return Template(ROADMAP_PROMPT).substitute(
        goal_title=request.goal_title,
        experience=request.experience.value,
        known_skills=known_skills,
        learning_style=request.learning_style.value,
        weekly_hours=request.weekly_hours,
    )


def project_prompt(context: str) -> str:
    return Template(PROJECT_PROMPT).substitute(context=context)


def chat_prompt(rag_context: str, history: str, message: str) -> str:
    return Template(CHAT_PROMPT).substitute(
        rag_context=rag_context,
        history=history,
        message=message,
    )
