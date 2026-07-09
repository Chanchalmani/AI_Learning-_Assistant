from pydantic import BaseModel, Field, model_validator


class ProjectRequest(BaseModel):
    roadmap_id: str | None = None
    goal_title: str | None = Field(default=None, min_length=3, max_length=200)
    skills: list[str] | None = None

    @model_validator(mode="after")
    def require_roadmap_or_goal(self) -> "ProjectRequest":
        has_roadmap = bool(self.roadmap_id)
        has_goal_and_skills = bool(self.goal_title and self.skills)
        if not has_roadmap and not has_goal_and_skills:
            raise ValueError("Provide either roadmap_id or both goal_title and skills.")
        return self


class ProjectResponse(BaseModel):
    title: str
    difficulty: str
    overview: str
    learning_outcomes: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)
    implementation_steps: list[str] = Field(default_factory=list)
    extension_ideas: list[str] = Field(default_factory=list)
