"""LangGraph workflow definition for E2E Testing Agents."""

from typing import Any, TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, END

from ..agents.jira_ingestion import create_jira_ingestion_node
from ..agents.test_case_generation import create_test_case_generation_node
from ..agents.xray_management import create_xray_management_node
from ..agents.playwright_authoring import create_playwright_authoring_node
from ..agents.test_execution import create_test_execution_node
from ..agents.xray_results import create_xray_results_node
from ..agents.summary_reporting import create_summary_reporting_node


class WorkflowState(TypedDict, total=False):
    """State type for the workflow."""

    issue_key: str
    jira_issue: Any
    test_case_set: Any
    xray_test_keys: list[str]
    xray_test_ids: dict[str, str]
    test_file_path: str | None
    execution_result: Any
    execution_key: str | None
    summary: str
    report_path: str | None
    errors: Annotated[list[str], add]
    current_step: str
    completed_steps: Annotated[list[str], add]


def should_continue_after_jira(state: WorkflowState) -> str:
    """Determine if we should continue after Jira ingestion."""
    if "failed" in state.get("current_step", ""):
        return "summary"
    return "test_case_generation"


def should_continue_after_test_gen(state: WorkflowState) -> str:
    """Determine if we should continue after test case generation."""
    if "failed" in state.get("current_step", ""):
        return "summary"
    return "xray_sync"


def should_continue_after_xray_sync(state: WorkflowState) -> str:
    """Determine if we should continue after Xray sync."""
    if "failed" in state.get("current_step", ""):
        return "summary"
    return "playwright_authoring"


def should_continue_after_playwright(state: WorkflowState) -> str:
    """Determine if we should continue after Playwright authoring."""
    if "failed" in state.get("current_step", ""):
        return "summary"
    return "test_execution"


def should_continue_after_execution(state: WorkflowState) -> str:
    """Determine if we should continue after test execution."""
    if "failed" in state.get("current_step", ""):
        return "summary"
    return "xray_upload"


def should_continue_after_xray_upload(state: WorkflowState) -> str:
    """Determine if we should continue after Xray upload."""
    return "summary"


def create_e2e_testing_workflow() -> StateGraph:
    """
    Create the E2E Testing workflow graph.

    The workflow follows this sequence:
    1. Jira Ingestion - Fetch user story
    2. Test Case Generation - Generate test cases from AC
    3. Xray Sync - Create tests in Xray
    4. Playwright Authoring - Generate test code
    5. Test Execution - Run tests
    6. Xray Upload - Upload results
    7. Summary - Generate report

    Returns:
        Compiled LangGraph workflow
    """
    # Create workflow builder
    workflow = StateGraph(WorkflowState)

    # Add nodes
    workflow.add_node("jira_ingestion", create_jira_ingestion_node())
    workflow.add_node("test_case_generation", create_test_case_generation_node())
    workflow.add_node("xray_sync", create_xray_management_node())
    workflow.add_node("playwright_authoring", create_playwright_authoring_node())
    workflow.add_node("test_execution", create_test_execution_node())
    workflow.add_node("xray_upload", create_xray_results_node())
    workflow.add_node("summary", create_summary_reporting_node())

    # Set entry point
    workflow.set_entry_point("jira_ingestion")

    # Add conditional edges
    workflow.add_conditional_edges(
        "jira_ingestion",
        should_continue_after_jira,
        {
            "test_case_generation": "test_case_generation",
            "summary": "summary",
        }
    )

    workflow.add_conditional_edges(
        "test_case_generation",
        should_continue_after_test_gen,
        {
            "xray_sync": "xray_sync",
            "summary": "summary",
        }
    )

    workflow.add_conditional_edges(
        "xray_sync",
        should_continue_after_xray_sync,
        {
            "playwright_authoring": "playwright_authoring",
            "summary": "summary",
        }
    )

    workflow.add_conditional_edges(
        "playwright_authoring",
        should_continue_after_playwright,
        {
            "test_execution": "test_execution",
            "summary": "summary",
        }
    )

    workflow.add_conditional_edges(
        "test_execution",
        should_continue_after_execution,
        {
            "xray_upload": "xray_upload",
            "summary": "summary",
        }
    )

    workflow.add_conditional_edges(
        "xray_upload",
        should_continue_after_xray_upload,
        {
            "summary": "summary",
        }
    )

    # Summary always ends the workflow
    workflow.add_edge("summary", END)

    return workflow.compile()


async def run_workflow(issue_key: str) -> dict[str, Any]:
    """
    Run the E2E testing workflow for a given Jira issue.

    Args:
        issue_key: The Jira issue key to process

    Returns:
        Final workflow state with results
    """
    workflow = create_e2e_testing_workflow()

    initial_state: WorkflowState = {
        "issue_key": issue_key,
        "errors": [],
        "completed_steps": [],
        "current_step": "starting",
    }

    # Run the workflow
    final_state = await workflow.ainvoke(initial_state)

    return dict(final_state)
