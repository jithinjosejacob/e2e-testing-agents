"""LangGraph agent state model."""

from typing import TypedDict, Any
from dataclasses import dataclass, field


@dataclass
class AgentState:
    """Shared state across all agents in the LangGraph workflow."""

    # Input
    issue_key: str = ""

    # Jira Ingestion Agent output
    jira_issue: Any = None

    # Test Case Generation Agent output
    test_case_set: Any = None

    # Xray Test Management Agent output
    xray_test_keys: list[str] = field(default_factory=list)
    xray_test_ids: dict[str, str] = field(default_factory=dict)  # key -> issueId mapping

    # Playwright Test Authoring Agent output
    test_file_path: str | None = None

    # Test Execution Agent output
    execution_result: Any = None

    # Xray Results Upload Agent output
    execution_key: str | None = None

    # Summary & Reporting Agent output
    summary: str = ""

    # Error handling
    errors: list[str] = field(default_factory=list)

    # Workflow control
    current_step: str = ""
    completed_steps: list[str] = field(default_factory=list)
