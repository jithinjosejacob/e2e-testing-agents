"""Jira Ingestion Agent - Fetches user stories from Jira."""

from typing import Any

from ..tools.jira_tool import JiraTool
from ..models.jira import JiraIssue


class JiraIngestionAgent:
    """
    Agent responsible for retrieving user stories and acceptance criteria from Jira.

    This agent authenticates with the Jira REST API and fetches issue details
    including summary, description, acceptance criteria, and priority.
    """

    def __init__(self):
        self.jira_tool = JiraTool()
        self.name = "JiraIngestionAgent"

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Process the agent state and fetch Jira issue data.

        Args:
            state: Current agent state containing issue_key

        Returns:
            Updated state dictionary with jira_issue populated
        """
        issue_key = state.get("issue_key", "")

        try:
            jira_issue = await self.jira_tool.read_issue(issue_key)

            # Validate we have acceptance criteria
            if not jira_issue.acceptance_criteria:
                # Generate default AC from description if none found
                jira_issue = self._generate_default_criteria(jira_issue)

            return {
                "jira_issue": jira_issue,
                "current_step": "jira_ingestion_complete",
                "completed_steps": ["jira_ingestion"],
            }

        except Exception as e:
            return {
                "errors": [f"JiraIngestionAgent error: {str(e)}"],
                "current_step": "jira_ingestion_failed",
            }

    def _generate_default_criteria(self, issue: JiraIssue) -> JiraIssue:
        """Generate default acceptance criteria from issue details."""
        criteria = []

        # Extract potential criteria from title
        title_lower = issue.title.lower()
        if "can" in title_lower or "should" in title_lower:
            criteria.append(issue.title)

        # Add generic criteria based on issue type
        if not criteria:
            criteria.append(f"User can successfully complete {issue.title}")
            criteria.append(f"System displays appropriate feedback for {issue.title}")
            criteria.append(f"Error handling works correctly for {issue.title}")

        return JiraIssue(
            issue_key=issue.issue_key,
            title=issue.title,
            description=issue.description,
            acceptance_criteria=criteria,
            labels=issue.labels,
            priority=issue.priority,
            issue_type=issue.issue_type,
        )


def create_jira_ingestion_node():
    """Create a LangGraph node function for Jira ingestion."""
    agent = JiraIngestionAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
