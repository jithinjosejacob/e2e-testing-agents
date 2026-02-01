"""Slack Tool for sending notifications to Slack channels."""

import httpx
from typing import Any
from dataclasses import dataclass


@dataclass
class SlackMessage:
    """Represents a Slack message."""
    text: str
    blocks: list[dict[str, Any]] | None = None


class SlackTool:
    """
    Tool for sending notifications to Slack via webhook.

    This tool provides functionality to send formatted messages
    to Slack channels using incoming webhooks.
    """

    def __init__(self, webhook_url: str):
        """
        Initialize the Slack tool.

        Args:
            webhook_url: Slack incoming webhook URL
        """
        self.webhook_url = webhook_url

    async def send_message(self, text: str, blocks: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """
        Send a message to Slack.

        Args:
            text: The message text (fallback for notifications)
            blocks: Optional Block Kit blocks for rich formatting

        Returns:
            Response status dict
        """
        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30.0,
            )

            if response.status_code == 200 and response.text == "ok":
                return {"success": True, "message": "Message sent successfully"}
            else:
                return {
                    "success": False,
                    "message": f"Failed to send message: {response.text}",
                    "status_code": response.status_code,
                }

    async def send_test_report(
        self,
        issue_key: str,
        title: str,
        total_tests: int,
        passed: int,
        failed: int,
        skipped: int,
        pass_rate: float,
        execution_key: str | None = None,
        duration: float | None = None,
        failed_tests: list[dict[str, str]] | None = None,
        passed_tests: list[dict[str, str]] | None = None,
        jira_base_url: str | None = None,
        acceptance_criteria_count: int | None = None,
        test_cases_count: int | None = None,
        coverage_ratio: float | None = None,
    ) -> dict[str, Any]:
        """
        Send a formatted test execution report to Slack.

        Args:
            issue_key: Jira issue key
            title: User story title
            total_tests: Total number of tests
            passed: Number of passed tests
            failed: Number of failed tests
            skipped: Number of skipped tests
            pass_rate: Pass rate percentage
            execution_key: Xray execution key
            duration: Test execution duration in seconds
            failed_tests: List of failed test details
            passed_tests: List of passed test details
            jira_base_url: Jira base URL for creating links
            acceptance_criteria_count: Number of acceptance criteria
            test_cases_count: Number of test cases created
            coverage_ratio: Coverage ratio percentage

        Returns:
            Response status dict
        """
        # Build the message text
        lines = [
            f"*Test Execution Report: {issue_key}*",
            "",
            f"*User Story:* {title}",
            "",
            "*Summary*",
            f"• Total Tests: {total_tests}",
            f"• Passed: {passed} {'✅' if passed > 0 else ''}",
            f"• Failed: {failed} {'❌' if failed > 0 else ''}",
            f"• Skipped: {skipped}",
            f"• Pass Rate: {pass_rate:.1f}%",
        ]

        # Add execution key with link if base URL provided
        if execution_key:
            if jira_base_url:
                lines.append(f"• Xray Execution: <{jira_base_url}/browse/{execution_key}|{execution_key}>")
            else:
                lines.append(f"• Xray Execution: {execution_key}")

        if duration:
            lines.append(f"• Duration: {duration:.2f}s")

        # Add coverage information
        if acceptance_criteria_count is not None and test_cases_count is not None:
            lines.append("")
            lines.append("*Coverage*")
            lines.append(f"• Acceptance Criteria: {acceptance_criteria_count}")
            lines.append(f"• Test Cases Created: {test_cases_count}")
            if coverage_ratio is not None:
                coverage_emoji = "✅" if coverage_ratio >= 100 else "⚠️" if coverage_ratio >= 50 else "❌"
                lines.append(f"• Coverage Ratio: {coverage_ratio:.0f}% {coverage_emoji}")

        # Add failed tests
        if failed_tests:
            lines.append("")
            lines.append("*Failed Tests:*")
            for i, test in enumerate(failed_tests, 1):
                test_key = test.get("test_key", "")
                test_title = test.get("title", "Unknown")
                error = test.get("error", "")[:100]  # Truncate error

                if test_key and jira_base_url:
                    lines.append(f"{i}. {test_title} (<{jira_base_url}/browse/{test_key}|{test_key}>)")
                elif test_key:
                    lines.append(f"{i}. {test_title} ({test_key})")
                else:
                    lines.append(f"{i}. {test_title}")

                if error:
                    lines.append(f"   _Error: {error}_")

        # Add passed tests
        if passed_tests:
            lines.append("")
            lines.append("*Passed Tests:*")
            for test in passed_tests:
                test_key = test.get("test_key", "")
                test_title = test.get("title", "Unknown")

                if test_key and jira_base_url:
                    lines.append(f"• {test_title} (<{jira_base_url}/browse/{test_key}|{test_key}>)")
                elif test_key:
                    lines.append(f"• {test_title} ({test_key})")
                else:
                    lines.append(f"• {test_title}")

        lines.append("")
        lines.append("_Generated by E2E Testing Agent_")

        text = "\n".join(lines)

        return await self.send_message(text)

    def format_test_report_blocks(
        self,
        issue_key: str,
        title: str,
        total_tests: int,
        passed: int,
        failed: int,
        pass_rate: float,
        execution_key: str | None = None,
        jira_base_url: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Create Block Kit blocks for a test report.

        Args:
            issue_key: Jira issue key
            title: User story title
            total_tests: Total number of tests
            passed: Number of passed tests
            failed: Number of failed tests
            pass_rate: Pass rate percentage
            execution_key: Xray execution key
            jira_base_url: Jira base URL for creating links

        Returns:
            List of Block Kit blocks
        """
        # Status emoji based on results
        status_emoji = "✅" if failed == 0 else "❌" if pass_rate < 50 else "⚠️"

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{status_emoji} Test Report: {issue_key}",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*User Story:* {title}",
                },
            },
            {"type": "divider"},
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Total Tests:*\n{total_tests}"},
                    {"type": "mrkdwn", "text": f"*Pass Rate:*\n{pass_rate:.1f}%"},
                    {"type": "mrkdwn", "text": f"*Passed:*\n{passed} ✅"},
                    {"type": "mrkdwn", "text": f"*Failed:*\n{failed} ❌"},
                ],
            },
        ]

        # Add execution link if available
        if execution_key and jira_base_url:
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Xray Execution:* <{jira_base_url}/browse/{execution_key}|{execution_key}>",
                },
            })

        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": "_Generated by E2E Testing Agent_",
                },
            ],
        })

        return blocks
