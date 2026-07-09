from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class ExperienceLevel(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"


class LearningStyle(str, Enum):
    visual = "visual"
    reading = "reading"
    hands_on = "hands_on"
    mixed = "mixed"


class RoadmapRequest(BaseModel):
    goal_title: str = Field(..., min_length=3, max_length=200)
    experience: ExperienceLevel
    known_skills: list[str] = Field(default_factory=list)
    learning_style: LearningStyle = LearningStyle.mixed
    weekly_hours: int = Field(..., gt=0, le=80)

    @field_validator("known_skills")
    @classmethod
    def normalize_known_skills(cls, value: list[str]) -> list[str]:
        return [skill.strip() for skill in value if skill.strip()]


class Task(BaseModel):
    title: str
    description: str
    estimated_hours: int = Field(..., gt=0)
    subtasks: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)


class SkillPlan(BaseModel):
    name: str
    objective: str
    tasks: list[Task] = Field(default_factory=list)


class RoadmapResponse(BaseModel):
    roadmap_id: str = Field(default_factory=lambda: str(uuid4()))
    goal_title: str
    summary: str
    estimated_weeks: int = Field(..., gt=0)
    skills: list[SkillPlan]
    milestones: list[str] = Field(default_factory=list)
