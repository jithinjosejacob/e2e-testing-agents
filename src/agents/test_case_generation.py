"""Test Case Generation Agent - Converts user stories to test cases."""

import json
import re
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

from ..models.jira import JiraIssue
from ..models.test_case import TestCase, TestCaseSet, TestType


SYSTEM_PROMPT = """You are an expert QA engineer specializing in test case design.
Your task is to convert user stories and acceptance criteria into comprehensive test cases.

Rules:
1. Create at least one test case per acceptance criterion
2. Include positive, negative, and edge cases
3. Use Gherkin-style naming (e.g., "Login with valid credentials")
4. Each test case must have clear steps and expected results
5. Consider error scenarios and boundary conditions

Output Format:
Return a JSON object with the following structure:
{
  "testCases": [
    {
      "title": "Test case title",
      "preconditions": "Required preconditions",
      "steps": ["Step 1", "Step 2", "Step 3"],
      "expectedResult": "Expected outcome",
      "type": "E2E",
      "acceptanceCriterion": "Related AC"
    }
  ]
}

Important:
- Make test titles descriptive and action-oriented
- Steps should be atomic and verifiable
- Expected results should be specific and measurable
- Always include at least one negative test case
- Return ONLY valid JSON, no other text"""


class TestCaseGenerationAgent:
    """
    Agent responsible for converting user stories into test cases.

    Uses an LLM to analyze acceptance criteria and generate comprehensive
    test cases covering positive, negative, and edge cases.
    """

    def __init__(self, model_name: str = "claude-sonnet-4-20250514"):
        self.llm = ChatAnthropic(model=model_name, temperature=0)
        self.name = "TestCaseGenerationAgent"

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Generate test cases from Jira issue data.

        Args:
            state: Current agent state containing jira_issue

        Returns:
            Updated state dictionary with test_case_set populated
        """
        jira_issue = state.get("jira_issue")

        if not jira_issue:
            return {
                "errors": ["TestCaseGenerationAgent: No Jira issue data available"],
                "current_step": "test_case_generation_failed",
            }

        try:
            test_cases = await self._generate_test_cases(jira_issue)

            test_case_set = TestCaseSet(
                issue_key=jira_issue.issue_key,
                test_cases=test_cases,
            )

            return {
                "test_case_set": test_case_set,
                "current_step": "test_case_generation_complete",
                "completed_steps": ["test_case_generation"],
            }

        except Exception as e:
            return {
                "errors": [f"TestCaseGenerationAgent error: {str(e)}"],
                "current_step": "test_case_generation_failed",
            }

    async def _generate_test_cases(self, issue: JiraIssue) -> list[TestCase]:
        """Generate test cases using LLM."""
        prompt = f"""Generate test cases for the following user story:

Issue Key: {issue.issue_key}
Title: {issue.title}
Description: {issue.description}

Acceptance Criteria:
{chr(10).join(f'- {ac}' for ac in issue.acceptance_criteria)}

Priority: {issue.priority}
Labels: {', '.join(issue.labels) if issue.labels else 'None'}

Generate comprehensive E2E test cases covering all acceptance criteria.
Include positive tests, negative tests, and edge cases."""

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]

        response = await self.llm.ainvoke(messages)
        return self._parse_response(response.content)

    def _parse_response(self, content: str) -> list[TestCase]:
        """Parse LLM response into TestCase objects."""
        # Extract JSON from response
        json_match = re.search(r"\{[\s\S]*\}", content)
        if not json_match:
            raise ValueError("No valid JSON found in LLM response")

        data = json.loads(json_match.group())
        test_cases = []

        for tc_data in data.get("testCases", []):
            test_case = TestCase(
                title=tc_data.get("title", ""),
                preconditions=tc_data.get("preconditions", ""),
                steps=tc_data.get("steps", []),
                expected_result=tc_data.get("expectedResult", ""),
                test_type=TestType(tc_data.get("type", "E2E")),
                acceptance_criterion=tc_data.get("acceptanceCriterion", ""),
            )
            test_cases.append(test_case)

        return test_cases


def create_test_case_generation_node():
    """Create a LangGraph node function for test case generation."""
    agent = TestCaseGenerationAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
