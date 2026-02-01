"""Jira MCP Tool - Read issues from Jira."""

import httpx
import re
from base64 import b64encode
from langchain_core.tools import tool

from ..config import get_settings
from ..models.jira import JiraIssue


class JiraTool:
    """Tool for interacting with Jira API."""

    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.jira_base_url.rstrip("/")
        self.auth = self._get_auth_header()

    def _get_auth_header(self) -> str:
        """Generate Basic Auth header."""
        credentials = f"{self.settings.jira_email}:{self.settings.jira_api_token}"
        encoded = b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"

    def _extract_acceptance_criteria(self, description: str) -> list[str]:
        """Extract acceptance criteria from description."""
        criteria = []
        if not description:
            return criteria

        # Look for common AC patterns
        patterns = [
            r"acceptance criteria[:\s]*\n((?:[-*]\s*.+\n?)+)",
            r"ac[:\s]*\n((?:[-*]\s*.+\n?)+)",
            r"given.+when.+then.+",
            r"[-*]\s*(?:user can|should be able to|must|shall).+",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, description.lower(), re.IGNORECASE | re.MULTILINE)
            for match in matches:
                if isinstance(match, str):
                    lines = match.strip().split("\n")
                    for line in lines:
                        clean = re.sub(r"^[-*]\s*", "", line.strip())
                        if clean and len(clean) > 5:
                            criteria.append(clean)

        # If no AC found, try to extract bullet points
        if not criteria:
            lines = description.split("\n")
            for line in lines:
                line = line.strip()
                if line.startswith(("-", "*", "•")) and len(line) > 10:
                    clean = re.sub(r"^[-*•]\s*", "", line)
                    criteria.append(clean)

        return criteria[:10]  # Limit to 10 criteria

    async def read_issue(self, issue_key: str) -> JiraIssue:
        """
        Read a Jira issue by its key.

        Args:
            issue_key: The Jira issue key (e.g., PROJ-123)

        Returns:
            JiraIssue: The parsed issue data
        """
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"

        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                headers={
                    "Authorization": self.auth,
                    "Accept": "application/json",
                },
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()

        fields = data.get("fields", {})

        # Extract description (handle Atlassian Document Format)
        description = ""
        desc_field = fields.get("description")
        if desc_field:
            if isinstance(desc_field, str):
                description = desc_field
            elif isinstance(desc_field, dict):
                # Parse ADF content
                description = self._parse_adf_content(desc_field)

        # Extract acceptance criteria
        acceptance_criteria = self._extract_acceptance_criteria(description)

        # Check for custom AC field
        for field_key, field_value in fields.items():
            if "acceptance" in field_key.lower() and field_value:
                if isinstance(field_value, str):
                    acceptance_criteria.extend(
                        [ac.strip() for ac in field_value.split("\n") if ac.strip()]
                    )

        return JiraIssue(
            issue_key=data.get("key", issue_key),
            title=fields.get("summary", ""),
            description=description,
            acceptance_criteria=acceptance_criteria,
            labels=fields.get("labels", []),
            priority=fields.get("priority", {}).get("name", "Medium"),
            issue_type=fields.get("issuetype", {}).get("name", "Story"),
        )

    def _parse_adf_content(self, adf: dict) -> str:
        """Parse Atlassian Document Format to plain text."""
        text_parts = []

        def extract_text(node: dict) -> None:
            if node.get("type") == "text":
                text_parts.append(node.get("text", ""))
            elif node.get("type") == "hardBreak":
                text_parts.append("\n")
            elif node.get("type") in ("paragraph", "heading"):
                for child in node.get("content", []):
                    extract_text(child)
                text_parts.append("\n")
            elif node.get("type") == "bulletList":
                for item in node.get("content", []):
                    text_parts.append("- ")
                    extract_text(item)
            elif node.get("type") == "listItem":
                for child in node.get("content", []):
                    extract_text(child)
            elif "content" in node:
                for child in node.get("content", []):
                    extract_text(child)

        extract_text(adf)
        return "".join(text_parts).strip()


# Create tool function for LangGraph
def create_jira_read_tool():
    """Create a LangGraph-compatible Jira read tool."""
    jira_tool = JiraTool()

    @tool
    async def jira_read_issue(issue_key: str) -> dict:
        """
        Read a Jira issue by its key.

        Args:
            issue_key: The Jira issue key (e.g., XT-123)

        Returns:
            Dictionary containing issue data including title, description,
            acceptance criteria, labels, and priority.
        """
        issue = await jira_tool.read_issue(issue_key)
        return issue.to_dict()

    return jira_read_issue
