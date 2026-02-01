"""Xray Results Upload Agent - Uploads execution results to Xray."""

from typing import Any
from datetime import datetime

from ..tools.xray_tool import XrayTool
from ..config import get_settings


class XrayResultsAgent:
    """
    Agent responsible for uploading test execution results to Xray.

    Creates a test execution in Xray and uploads individual test results
    with status, comments, and error messages.
    """

    def __init__(self):
        self.xray_tool = XrayTool()
        self.settings = get_settings()
        self.name = "XrayResultsAgent"

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Upload execution results to Xray.

        Args:
            state: Current agent state containing execution_result and xray_test_keys

        Returns:
            Updated state dictionary with execution_key populated
        """
        execution_result = state.get("execution_result")
        xray_test_keys = state.get("xray_test_keys", [])
        xray_test_ids = state.get("xray_test_ids", {})
        jira_issue = state.get("jira_issue")

        if not execution_result:
            return {
                "errors": ["XrayResultsAgent: No execution results available"],
                "current_step": "xray_upload_failed",
            }

        if not xray_test_keys:
            return {
                "errors": ["XrayResultsAgent: No Xray test keys available"],
                "current_step": "xray_upload_failed",
            }

        try:
            # Build test results payload with test keys and statuses
            results_payload = []
            for test_result in execution_result.test_results:
                if test_result.test_key:
                    results_payload.append(test_result.to_xray_dict())

            if not results_payload:
                return {
                    "errors": ["XrayResultsAgent: No test results to upload"],
                    "current_step": "xray_upload_failed",
                }

            # Create test execution and upload results in one call using REST API
            execution_summary = (
                f"Automated E2E Test Execution - "
                f"{jira_issue.issue_key if jira_issue else 'Tests'} - "
                f"{datetime.now().strftime('%Y-%m-%d %H:%M')}"
            )

            upload_result = await self.xray_tool.upload_execution_results(
                execution_key=None,  # Create new execution
                results=results_payload,
                project_key=self.settings.jira_project_key,
                summary=execution_summary,
            )

            execution_key = upload_result.get("executionKey")

            if execution_key:
                # Update execution result with key
                execution_result.execution_key = execution_key

            return {
                "execution_key": execution_key,
                "execution_result": execution_result,
                "current_step": "xray_upload_complete",
                "completed_steps": ["xray_upload"],
            }

        except Exception as e:
            return {
                "errors": [f"XrayResultsAgent error: {str(e)}"],
                "current_step": "xray_upload_failed",
            }


def create_xray_results_node():
    """Create a LangGraph node function for Xray results upload."""
    agent = XrayResultsAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
