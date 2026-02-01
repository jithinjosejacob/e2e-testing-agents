"""Summary & Reporting Agent - Produces human-readable test summaries."""

from typing import Any
from pathlib import Path
from datetime import datetime

from ..models.execution import TestStatus
from ..tools.slack_tool import SlackTool
from ..config import get_settings


class SummaryReportingAgent:
    """
    Agent responsible for producing human-readable test summaries.

    Generates a comprehensive summary including test counts, pass/fail
    status, failure details, and coverage analysis.
    """

    def __init__(self, slack_webhook_url: str | None = None):
        self.name = "SummaryReportingAgent"
        self.slack_tool = None

        # Try to get Slack webhook from settings if not provided
        if slack_webhook_url:
            self.slack_tool = SlackTool(slack_webhook_url)
        else:
            try:
                settings = get_settings()
                if settings.slack_webhook_url:
                    self.slack_tool = SlackTool(settings.slack_webhook_url)
            except Exception:
                pass  # Slack is optional

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Generate test execution summary.

        Args:
            state: Current agent state containing all execution data

        Returns:
            Updated state dictionary with summary populated
        """
        try:
            summary = self._generate_summary(state)
            markdown_summary = self._generate_markdown_summary(state)

            # Save markdown report
            report_path = self._save_markdown_report(state, markdown_summary)

            # Send Slack notification
            slack_result = await self._send_slack_notification(state)

            return {
                "summary": summary,
                "report_path": report_path,
                "slack_notification": slack_result,
                "current_step": "summary_complete",
                "completed_steps": ["summary"],
            }

        except Exception as e:
            return {
                "errors": [f"SummaryReportingAgent error: {str(e)}"],
                "current_step": "summary_failed",
            }

    def _generate_summary(self, state: dict[str, Any]) -> str:
        """Generate a human-readable summary."""
        lines = []

        # Header
        jira_issue = state.get("jira_issue")
        if jira_issue:
            lines.append(f"User Story: {jira_issue.issue_key} - {jira_issue.title}")
        else:
            lines.append("Test Execution Summary")

        lines.append("=" * 60)
        lines.append("")

        # Execution results
        execution_result = state.get("execution_result")
        if execution_result:
            # Test counts
            total = execution_result.total_tests
            passed = execution_result.passed_tests
            failed = execution_result.failed_tests
            skipped = execution_result.skipped_tests

            lines.append(f"Total Tests: {total}")
            lines.append(f"  Passed:  {passed} {'[OK]' if passed == total else ''}")
            lines.append(f"  Failed:  {failed} {'[ATTENTION REQUIRED]' if failed > 0 else ''}")
            lines.append(f"  Skipped: {skipped}")
            lines.append("")

            # Pass rate
            if total > 0:
                pass_rate = (passed / total) * 100
                lines.append(f"Pass Rate: {pass_rate:.1f}%")
                lines.append("")

            # Execution details
            if execution_result.execution_key:
                lines.append(f"Xray Execution: {execution_result.execution_key}")

            if execution_result.start_time and execution_result.end_time:
                duration = (execution_result.end_time - execution_result.start_time).total_seconds()
                lines.append(f"Duration: {duration:.2f} seconds")

            lines.append("")

            # Failed tests
            failed_tests = [
                r for r in execution_result.test_results
                if r.status == TestStatus.FAIL
            ]

            if failed_tests:
                lines.append("Failed Tests:")
                lines.append("-" * 40)
                for test in failed_tests:
                    lines.append(f"  [X] {test.test_title}")
                    if test.error_message:
                        # Truncate error message
                        error = test.error_message[:200]
                        if len(test.error_message) > 200:
                            error += "..."
                        lines.append(f"      Error: {error}")
                    if test.test_key:
                        lines.append(f"      Xray Key: {test.test_key}")
                lines.append("")

            # Passed tests
            passed_tests = [
                r for r in execution_result.test_results
                if r.status == TestStatus.PASS
            ]

            if passed_tests:
                lines.append("Passed Tests:")
                lines.append("-" * 40)
                for test in passed_tests:
                    lines.append(f"  [OK] {test.test_title}")
                lines.append("")

        # Coverage analysis
        test_case_set = state.get("test_case_set")
        if jira_issue and test_case_set:
            lines.append("Coverage Analysis:")
            lines.append("-" * 40)
            ac_count = len(jira_issue.acceptance_criteria)
            tc_count = len(test_case_set.test_cases)
            lines.append(f"  Acceptance Criteria: {ac_count}")
            lines.append(f"  Test Cases Created: {tc_count}")

            if ac_count > 0:
                coverage = (tc_count / ac_count) * 100
                lines.append(f"  Coverage Ratio: {coverage:.0f}%")
            lines.append("")

        # Xray integration
        xray_test_keys = state.get("xray_test_keys", [])
        if xray_test_keys:
            lines.append("Xray Integration:")
            lines.append("-" * 40)
            lines.append(f"  Tests Created: {len(xray_test_keys)}")
            for key in xray_test_keys[:5]:  # Show first 5
                lines.append(f"    - {key}")
            if len(xray_test_keys) > 5:
                lines.append(f"    ... and {len(xray_test_keys) - 5} more")
            lines.append("")

        # Errors
        errors = state.get("errors", [])
        if errors:
            lines.append("Errors Encountered:")
            lines.append("-" * 40)
            for error in errors:
                lines.append(f"  [!] {error}")
            lines.append("")

        # Footer
        lines.append("=" * 60)
        lines.append("Generated by E2E Testing Agent")

        return "\n".join(lines)

    def _generate_markdown_summary(self, state: dict[str, Any]) -> str:
        """Generate a markdown formatted summary."""
        lines = []

        # Header
        jira_issue = state.get("jira_issue")
        execution_result = state.get("execution_result")

        if jira_issue:
            lines.append(f"# Test Execution Report: {jira_issue.issue_key}")
            lines.append("")
            lines.append(f"**User Story:** {jira_issue.title}")
        else:
            lines.append("# Test Execution Report")

        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append("")

        # Summary section
        lines.append("## Summary")
        lines.append("")

        if execution_result:
            total = execution_result.total_tests
            passed = execution_result.passed_tests
            failed = execution_result.failed_tests
            skipped = execution_result.skipped_tests
            pass_rate = (passed / total) * 100 if total > 0 else 0

            lines.append("| Metric | Value |")
            lines.append("|--------|-------|")
            lines.append(f"| Total Tests | {total} |")
            lines.append(f"| Passed | {passed} |")
            lines.append(f"| Failed | {failed} |")
            lines.append(f"| Skipped | {skipped} |")
            lines.append(f"| Pass Rate | {pass_rate:.1f}% |")

            if execution_result.execution_key:
                lines.append(f"| Xray Execution | {execution_result.execution_key} |")

            if execution_result.start_time and execution_result.end_time:
                duration = (execution_result.end_time - execution_result.start_time).total_seconds()
                lines.append(f"| Duration | {duration:.2f}s |")

            lines.append("")

        # Test Results section
        if execution_result and execution_result.test_results:
            lines.append("## Test Results")
            lines.append("")

            # Failed tests
            failed_tests = [r for r in execution_result.test_results if r.status == TestStatus.FAIL]
            if failed_tests:
                lines.append("### Failed Tests")
                lines.append("")
                for test in failed_tests:
                    lines.append(f"#### {test.test_title}")
                    lines.append("")
                    if test.test_key:
                        lines.append(f"- **Xray Key:** {test.test_key}")
                    if test.error_message:
                        lines.append(f"- **Error:**")
                        lines.append("```")
                        lines.append(test.error_message[:500])
                        lines.append("```")
                    lines.append("")

            # Passed tests
            passed_tests = [r for r in execution_result.test_results if r.status == TestStatus.PASS]
            if passed_tests:
                lines.append("### Passed Tests")
                lines.append("")
                for test in passed_tests:
                    lines.append(f"- {test.test_title}" + (f" ({test.test_key})" if test.test_key else ""))
                lines.append("")

        # Coverage Analysis
        test_case_set = state.get("test_case_set")
        if jira_issue and test_case_set:
            lines.append("## Coverage Analysis")
            lines.append("")
            ac_count = len(jira_issue.acceptance_criteria)
            tc_count = len(test_case_set.test_cases)
            coverage = (tc_count / ac_count) * 100 if ac_count > 0 else 0

            lines.append("| Metric | Value |")
            lines.append("|--------|-------|")
            lines.append(f"| Acceptance Criteria | {ac_count} |")
            lines.append(f"| Test Cases Created | {tc_count} |")
            lines.append(f"| Coverage Ratio | {coverage:.0f}% |")
            lines.append("")

        # Xray Integration
        xray_test_keys = state.get("xray_test_keys", [])
        if xray_test_keys:
            lines.append("## Xray Integration")
            lines.append("")
            lines.append(f"**Tests Created:** {len(xray_test_keys)}")
            lines.append("")
            lines.append("| Test Key |")
            lines.append("|----------|")
            for key in xray_test_keys:
                lines.append(f"| {key} |")
            lines.append("")

        # Errors
        errors = state.get("errors", [])
        if errors:
            lines.append("## Errors Encountered")
            lines.append("")
            for error in errors:
                lines.append(f"- {error}")
            lines.append("")

        # Footer
        lines.append("---")
        lines.append("*Generated by E2E Testing Agent*")

        return "\n".join(lines)

    def _save_markdown_report(self, state: dict[str, Any], content: str) -> str:
        """Save the markdown report to a file."""
        # Create reports directory
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)

        # Generate filename
        jira_issue = state.get("jira_issue")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if jira_issue:
            filename = f"{jira_issue.issue_key.lower()}_{timestamp}.md"
        else:
            filename = f"test_report_{timestamp}.md"

        report_path = reports_dir / filename

        # Write report
        report_path.write_text(content)

        return str(report_path)

    async def _send_slack_notification(self, state: dict[str, Any]) -> dict[str, Any]:
        """Send test report notification to Slack."""
        if not self.slack_tool:
            return {"sent": False, "reason": "Slack not configured"}

        try:
            jira_issue = state.get("jira_issue")
            execution_result = state.get("execution_result")

            if not execution_result:
                return {"sent": False, "reason": "No execution results available"}

            # Get Jira base URL for links
            try:
                settings = get_settings()
                jira_base_url = settings.jira_base_url.rstrip("/")
            except Exception:
                jira_base_url = None

            # Prepare failed tests
            failed_tests = []
            passed_tests = []

            for result in execution_result.test_results:
                test_info = {
                    "title": result.test_title,
                    "test_key": result.test_key,
                    "error": result.error_message or "",
                }
                if result.status == TestStatus.FAIL:
                    failed_tests.append(test_info)
                elif result.status == TestStatus.PASS:
                    passed_tests.append(test_info)

            # Calculate duration
            duration = None
            if execution_result.start_time and execution_result.end_time:
                duration = (execution_result.end_time - execution_result.start_time).total_seconds()

            # Calculate coverage
            acceptance_criteria_count = None
            test_cases_count = None
            coverage_ratio = None

            test_case_set = state.get("test_case_set")
            if jira_issue and test_case_set:
                acceptance_criteria_count = len(jira_issue.acceptance_criteria)
                test_cases_count = len(test_case_set.test_cases)
                if acceptance_criteria_count > 0:
                    coverage_ratio = (test_cases_count / acceptance_criteria_count) * 100

            # Send the report
            result = await self.slack_tool.send_test_report(
                issue_key=jira_issue.issue_key if jira_issue else "Unknown",
                title=jira_issue.title if jira_issue else "Test Execution",
                total_tests=execution_result.total_tests,
                passed=execution_result.passed_tests,
                failed=execution_result.failed_tests,
                skipped=execution_result.skipped_tests,
                pass_rate=(execution_result.passed_tests / execution_result.total_tests * 100)
                if execution_result.total_tests > 0
                else 0,
                execution_key=execution_result.execution_key,
                duration=duration,
                failed_tests=failed_tests,
                passed_tests=passed_tests,
                jira_base_url=jira_base_url,
                acceptance_criteria_count=acceptance_criteria_count,
                test_cases_count=test_cases_count,
                coverage_ratio=coverage_ratio,
            )

            return {"sent": result.get("success", False), "details": result}

        except Exception as e:
            return {"sent": False, "error": str(e)}


def create_summary_reporting_node():
    """Create a LangGraph node function for summary reporting."""
    agent = SummaryReportingAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
