"""Test Execution Agent - Runs Playwright tests and collects results."""

from typing import Any
from datetime import datetime

from ..tools.shell_tool import ShellTool
from ..models.execution import TestResult, ExecutionResult, TestStatus


# Map Playwright status values to Xray Cloud status values
PLAYWRIGHT_TO_XRAY_STATUS = {
    "passed": TestStatus.PASS,
    "failed": TestStatus.FAIL,
    "skipped": TestStatus.SKIP,
    "timedOut": TestStatus.FAIL,
    "interrupted": TestStatus.SKIP,
    # Legacy uppercase values
    "PASS": TestStatus.PASS,
    "FAIL": TestStatus.FAIL,
    "SKIP": TestStatus.SKIP,
}


class TestExecutionAgent:
    """
    Agent responsible for executing Playwright tests and collecting results.

    Runs tests using the Playwright CLI, parses the JSON output,
    and maps results back to Xray test keys.
    """

    def __init__(self):
        self.shell_tool = ShellTool()
        self.name = "TestExecutionAgent"

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Execute Playwright tests and collect results.

        Args:
            state: Current agent state containing test_file_path and xray_test_keys

        Returns:
            Updated state dictionary with execution_result populated
        """
        test_file_path = state.get("test_file_path")
        test_case_set = state.get("test_case_set")
        jira_issue = state.get("jira_issue")

        if not test_file_path:
            return {
                "errors": ["TestExecutionAgent: No test file available"],
                "current_step": "test_execution_failed",
            }

        try:
            start_time = datetime.now()

            # Run Playwright tests
            result = await self.shell_tool.run_playwright(
                test_file=test_file_path,
                reporter="json",
            )

            end_time = datetime.now()

            # Parse results and map to test cases
            test_results = self._map_results_to_test_cases(
                result.get("parsed_results", {}),
                test_case_set,
            )

            execution_result = ExecutionResult(
                issue_key=jira_issue.issue_key if jira_issue else "",
                test_results=test_results,
                start_time=start_time,
                end_time=end_time,
            )

            return {
                "execution_result": execution_result,
                "current_step": "test_execution_complete",
                "completed_steps": ["test_execution"],
            }

        except Exception as e:
            return {
                "errors": [f"TestExecutionAgent error: {str(e)}"],
                "current_step": "test_execution_failed",
            }

    def _map_results_to_test_cases(
        self,
        parsed_results: dict,
        test_case_set,
    ) -> list[TestResult]:
        """Map Playwright results to test case definitions."""
        test_results = []
        playwright_tests = parsed_results.get("tests", [])

        if test_case_set and test_case_set.test_cases:
            # Try to match Playwright tests to test cases
            for test_case in test_case_set.test_cases:
                matched = False

                for pw_test in playwright_tests:
                    # Match by title similarity
                    if self._titles_match(test_case.title, pw_test.get("title", "")):
                        pw_status = pw_test.get("status", "passed")
                        status = PLAYWRIGHT_TO_XRAY_STATUS.get(pw_status, TestStatus.FAIL)
                        test_result = TestResult(
                            test_key=test_case.xray_test_key or "",
                            test_title=test_case.title,
                            status=status,
                            duration_ms=pw_test.get("duration", 0),
                            error_message=pw_test.get("error"),
                        )
                        test_results.append(test_result)
                        matched = True
                        break

                if not matched:
                    # Test case not executed (possibly skipped)
                    test_results.append(TestResult(
                        test_key=test_case.xray_test_key or "",
                        test_title=test_case.title,
                        status=TestStatus.SKIP,
                        comment="Test not found in execution results",
                    ))
        else:
            # No test case mapping, create results from Playwright output
            for pw_test in playwright_tests:
                pw_status = pw_test.get("status", "passed")
                status = PLAYWRIGHT_TO_XRAY_STATUS.get(pw_status, TestStatus.FAIL)
                test_results.append(TestResult(
                    test_key="",
                    test_title=pw_test.get("title", "Unknown"),
                    status=status,
                    duration_ms=pw_test.get("duration", 0),
                    error_message=pw_test.get("error"),
                ))

        return test_results

    def _titles_match(self, title1: str, title2: str) -> bool:
        """Check if two test titles match (fuzzy)."""
        # Normalize titles
        t1 = title1.lower().strip()
        t2 = title2.lower().strip()

        # Exact match
        if t1 == t2:
            return True

        # Check if one contains the other
        if t1 in t2 or t2 in t1:
            return True

        # Check word overlap
        words1 = set(t1.split())
        words2 = set(t2.split())
        overlap = len(words1 & words2)
        total = max(len(words1), len(words2))

        return overlap / total > 0.5 if total > 0 else False


def create_test_execution_node():
    """Create a LangGraph node function for test execution."""
    agent = TestExecutionAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
