"""Xray Test Management Agent - Syncs test cases with Xray."""

from typing import Any

from ..tools.xray_tool import XrayTool
from ..config import get_settings


class XrayManagementAgent:
    """
    Agent responsible for syncing test cases with Xray.

    Creates or updates test cases in Xray and maintains the mapping
    between generated test cases and Xray test keys.
    """

    def __init__(self):
        self.xray_tool = XrayTool()
        self.settings = get_settings()
        self.name = "XrayManagementAgent"

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Sync test cases with Xray.

        Args:
            state: Current agent state containing test_case_set

        Returns:
            Updated state dictionary with xray_test_keys populated
        """
        test_case_set = state.get("test_case_set")

        if not test_case_set:
            return {
                "errors": ["XrayManagementAgent: No test cases available"],
                "current_step": "xray_sync_failed",
            }

        try:
            xray_test_keys = []
            xray_test_ids = {}  # key -> issueId mapping

            for test_case in test_case_set.test_cases:
                # Create test in Xray
                steps = [
                    {"action": step, "expected": ""}
                    for step in test_case.steps
                ]
                # Set expected result on last step
                if steps:
                    steps[-1]["expected"] = test_case.expected_result

                result = await self.xray_tool.create_test(
                    project_key=self.settings.jira_project_key,
                    summary=test_case.title,
                    description=f"Preconditions: {test_case.preconditions}\n\n"
                               f"Acceptance Criterion: {test_case.acceptance_criterion}",
                    test_type="Manual",
                    steps=steps,
                )

                test_key = result.get("key")
                issue_id = result.get("issueId")
                if test_key:
                    xray_test_keys.append(test_key)
                    # Store key -> issueId mapping for results upload
                    if issue_id:
                        xray_test_ids[test_key] = issue_id
                    # Update test case with Xray key
                    test_case.xray_test_key = test_key

            return {
                "xray_test_keys": xray_test_keys,
                "xray_test_ids": xray_test_ids,
                "test_case_set": test_case_set,
                "current_step": "xray_sync_complete",
                "completed_steps": ["xray_sync"],
            }

        except Exception as e:
            return {
                "errors": [f"XrayManagementAgent error: {str(e)}"],
                "current_step": "xray_sync_failed",
            }


def create_xray_management_node():
    """Create a LangGraph node function for Xray management."""
    agent = XrayManagementAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
