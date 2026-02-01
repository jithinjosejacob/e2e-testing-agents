"""Playwright Test Authoring Agent - Generates Playwright test files."""

import json
import re
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

from ..tools.filesystem_tool import FilesystemTool
from ..config import get_settings


SYSTEM_PROMPT = """You are an expert Playwright test engineer.
Your task is to generate Playwright test code from test case definitions.

Rules:
1. Use TypeScript with @playwright/test
2. Use data-testid selectors when possible
3. Use page object patterns for maintainability
4. Include proper assertions with expect()
5. Handle async operations correctly
6. Add meaningful test descriptions

Template:
```typescript
import {{ test, expect }} from '@playwright/test';

test.describe('Feature Name', () => {{
  test.beforeEach(async ({{ page }}) => {{
    await page.goto('/');
  }});

  test('test title', async ({{ page }}) => {{
    // Test implementation
  }});
}});
```

Important:
- Use relative URLs (the base URL is configured in playwright.config.ts)
- Use stable selectors (data-testid, role, text)
- Add appropriate waits for dynamic content
- Include error handling where needed
- Return ONLY the TypeScript code, no explanations"""


class PlaywrightAuthoringAgent:
    """
    Agent responsible for generating Playwright test files.

    Uses an LLM to convert test case definitions into executable
    Playwright test code following best practices.
    """

    def __init__(self, model_name: str = "claude-sonnet-4-20250514"):
        self.llm = ChatAnthropic(model=model_name, temperature=0)
        self.fs_tool = FilesystemTool()
        self.settings = get_settings()
        self.name = "PlaywrightAuthoringAgent"

    async def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """
        Generate Playwright test file from test cases.

        Args:
            state: Current agent state containing test_case_set

        Returns:
            Updated state dictionary with test_file_path populated
        """
        test_case_set = state.get("test_case_set")
        jira_issue = state.get("jira_issue")

        if not test_case_set:
            return {
                "errors": ["PlaywrightAuthoringAgent: No test cases available"],
                "current_step": "playwright_authoring_failed",
            }

        try:
            # Generate test code
            test_code = await self._generate_test_code(test_case_set, jira_issue)

            # Write test file
            filename = self._generate_filename(jira_issue.issue_key if jira_issue else "tests")
            result = self.fs_tool.write_test_file(filename, test_code)

            return {
                "test_file_path": str(result),
                "current_step": "playwright_authoring_complete",
                "completed_steps": ["playwright_authoring"],
            }

        except Exception as e:
            return {
                "errors": [f"PlaywrightAuthoringAgent error: {str(e)}"],
                "current_step": "playwright_authoring_failed",
            }

    async def _generate_test_code(self, test_case_set, jira_issue) -> str:
        """Generate Playwright test code using LLM."""
        test_cases_json = json.dumps(
            [tc.to_dict() for tc in test_case_set.test_cases],
            indent=2,
        )

        prompt = f"""Generate a Playwright test file for the following test cases:

Issue: {jira_issue.issue_key if jira_issue else 'N/A'} - {jira_issue.title if jira_issue else 'Tests'}
Base URL: {self.settings.base_url}

Test Cases:
{test_cases_json}

Requirements:
1. Create a single .spec.ts file with all tests
2. Group tests under a describe block named after the feature
3. Implement each test case as a separate test
4. Use realistic selectors based on the steps described
5. Include proper assertions matching expected results
6. Add beforeEach hook if tests share setup steps

Generate the complete Playwright test file."""

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]

        response = await self.llm.ainvoke(messages)
        return self._extract_code(response.content)

    def _extract_code(self, content: str) -> str:
        """Extract TypeScript code from LLM response."""
        # Try to extract code block
        code_match = re.search(r"```(?:typescript|ts)?\n([\s\S]*?)```", content)
        if code_match:
            return code_match.group(1).strip()

        # If no code block, return cleaned content
        return content.strip()

    def _generate_filename(self, issue_key: str) -> str:
        """Generate test filename from issue key."""
        # Convert issue key to valid filename
        clean_key = issue_key.lower().replace("-", "_")
        return f"{clean_key}.spec.ts"


def create_playwright_authoring_node():
    """Create a LangGraph node function for Playwright authoring."""
    agent = PlaywrightAuthoringAgent()

    async def node(state: dict[str, Any]) -> dict[str, Any]:
        return await agent(state)

    return node
