"""Jira data models."""

from pydantic import BaseModel, Field


class JiraIssue(BaseModel):
    """Represents a Jira issue/user story."""

    issue_key: str = Field(..., description="Jira issue key (e.g., PROJ-123)")
    title: str = Field(..., description="Issue summary/title")
    description: str = Field(default="", description="Issue description")
    acceptance_criteria: list[str] = Field(
        default_factory=list, description="List of acceptance criteria"
    )
    labels: list[str] = Field(default_factory=list, description="Issue labels")
    priority: str = Field(default="Medium", description="Issue priority")
    issue_type: str = Field(default="Story", description="Issue type")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "issueKey": self.issue_key,
            "title": self.title,
            "description": self.description,
            "acceptanceCriteria": self.acceptance_criteria,
            "labels": self.labels,
            "priority": self.priority,
            "issueType": self.issue_type,
        }
