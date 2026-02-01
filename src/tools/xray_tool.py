"""Xray MCP Tool - Create tests and upload execution results."""

import httpx
from langchain_core.tools import tool

from ..config import get_settings


class XrayTool:
    """Tool for interacting with Xray API."""

    def __init__(self):
        self.settings = get_settings()
        self.base_url = self.settings.xray_base_url.rstrip("/")
        self.xray_cloud_url = "https://xray.cloud.getxray.app"
        self._token: str | None = None

    async def _authenticate(self) -> str:
        """Authenticate with Xray and get JWT token."""
        if self._token:
            return self._token

        url = f"{self.xray_cloud_url}/api/v2/authenticate"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json={
                    "client_id": self.settings.xray_client_id,
                    "client_secret": self.settings.xray_client_secret,
                },
                headers={"Content-Type": "application/json"},
                timeout=30.0,
            )
            response.raise_for_status()
            self._token = response.text.strip('"')

        return self._token

    async def create_test(
        self,
        project_key: str,
        summary: str,
        description: str = "",
        test_type: str = "Manual",
        steps: list[dict] | None = None,
        labels: list[str] | None = None,
    ) -> dict:
        """
        Create a test in Xray.

        Args:
            project_key: Jira project key
            summary: Test summary
            description: Test description
            test_type: Type of test (Manual, Cucumber, Generic)
            steps: List of test steps with action and expected result
            labels: Labels to apply to the test

        Returns:
            Dictionary with created test information including key
        """
        token = await self._authenticate()

        # Create test via Xray GraphQL API
        url = f"{self.xray_cloud_url}/api/v2/graphql"

        # Build test steps in Xray format
        xray_steps = []
        if steps:
            for i, step in enumerate(steps, 1):
                xray_steps.append({
                    "action": step.get("action", step.get("step", "")),
                    "result": step.get("expected", step.get("result", "")),
                })

        mutation = """
        mutation CreateTest($testType: UpdateTestTypeInput!, $projectKey: String!, $summary: String!, $description: String, $steps: [CreateStepInput]) {
            createTest(
                testType: $testType,
                jira: {
                    fields: {
                        project: {key: $projectKey},
                        summary: $summary,
                        description: $description
                    }
                },
                steps: $steps
            ) {
                test {
                    issueId
                    jira(fields: ["key"])
                }
                warnings
            }
        }
        """

        variables = {
            "testType": {"name": test_type},
            "projectKey": project_key,
            "summary": summary,
            "description": description,
            "steps": xray_steps if xray_steps else None,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json={"query": mutation, "variables": variables},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()

        if "errors" in data:
            raise Exception(f"Xray API error: {data['errors']}")

        test_data = data.get("data", {}).get("createTest", {}).get("test", {})
        jira_data = test_data.get("jira", {})

        return {
            "issueId": test_data.get("issueId"),
            "key": jira_data.get("key"),
            "summary": summary,
        }

    async def create_test_execution(
        self,
        project_key: str,
        summary: str,
        test_issue_ids: list[str],
        description: str = "",
    ) -> dict:
        """
        Create a test execution in Xray.

        Args:
            project_key: Jira project key
            summary: Execution summary
            test_keys: List of test keys to include
            description: Execution description

        Returns:
            Dictionary with execution key
        """
        token = await self._authenticate()
        url = f"{self.xray_cloud_url}/api/v2/graphql"

        mutation = """
        mutation CreateTestExecution($projectKey: String!, $summary: String!, $description: String, $tests: [TestWithVersionInput]) {
            createTestExecution(
                jira: {
                    fields: {
                        project: {key: $projectKey},
                        summary: $summary,
                        description: $description
                    }
                },
                tests: $tests
            ) {
                testExecution {
                    issueId
                    jira(fields: ["key"])
                }
                warnings
            }
        }
        """

        # Convert test issue IDs to TestWithVersionInput format
        tests_input = [{"issueId": issue_id} for issue_id in test_issue_ids]

        variables = {
            "projectKey": project_key,
            "summary": summary,
            "description": description,
            "tests": tests_input,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json={"query": mutation, "variables": variables},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                timeout=30.0,
            )
            # Get response text before checking status
            if response.status_code != 200:
                raise Exception(f"Xray API HTTP {response.status_code}: {response.text}")
            data = response.json()

        if "errors" in data:
            raise Exception(f"Xray API error: {data['errors']}")

        exec_data = data.get("data", {}).get("createTestExecution", {}).get("testExecution", {})
        jira_data = exec_data.get("jira", {})

        return {
            "issueId": exec_data.get("issueId"),
            "key": jira_data.get("key"),
        }

    async def upload_execution_results(
        self,
        execution_key: str,
        results: list[dict],
        project_key: str,
        summary: str = "",
    ) -> dict:
        """
        Upload test execution results to Xray using REST API.

        Args:
            execution_key: Test execution key (e.g., "XT-123") or None to create new
            results: List of test results with testKey, status, and comment
            project_key: Jira project key for new execution
            summary: Summary for new test execution (if execution_key is None)

        Returns:
            Dictionary with upload status
        """
        token = await self._authenticate()
        url = f"{self.xray_cloud_url}/api/v2/import/execution"

        # Build Xray JSON format payload
        tests_payload = []
        for result in results:
            test_key = result.get("testKey")
            if not test_key:
                continue

            test_entry = {
                "testKey": test_key,
                "status": result["status"],
            }
            if result.get("comment"):
                test_entry["comment"] = result["comment"]

            tests_payload.append(test_entry)

        payload = {
            "tests": tests_payload,
        }

        # If we have an execution key, update that execution
        if execution_key:
            payload["testExecutionKey"] = execution_key
        else:
            # Create new execution with info
            payload["info"] = {
                "project": project_key,
                "summary": summary or f"Automated Test Execution - {project_key}",
            }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                timeout=60.0,
            )
            if response.status_code not in (200, 201):
                raise Exception(f"Xray API HTTP {response.status_code}: {response.text}")
            data = response.json()

        return {
            "executionKey": data.get("key") or execution_key,
            "updatedTests": [r.get("testKey") for r in tests_payload],
            "totalResults": len(tests_payload),
        }


# Create tool functions for LangGraph
def create_xray_tools():
    """Create LangGraph-compatible Xray tools."""
    xray_tool = XrayTool()

    @tool
    async def xray_create_test(
        project_key: str,
        summary: str,
        description: str = "",
        test_type: str = "Manual",
        steps: list[dict] | None = None,
    ) -> dict:
        """
        Create a test case in Xray.

        Args:
            project_key: Jira project key (e.g., XT)
            summary: Test case title/summary
            description: Detailed test description
            test_type: Type of test (Manual, Cucumber, Generic)
            steps: List of test steps with 'action' and 'expected' keys

        Returns:
            Dictionary with created test key and details
        """
        return await xray_tool.create_test(
            project_key=project_key,
            summary=summary,
            description=description,
            test_type=test_type,
            steps=steps,
        )

    @tool
    async def xray_upload_execution(
        execution_issue_id: str,
        results: list[dict],
    ) -> dict:
        """
        Upload test execution results to Xray.

        Args:
            execution_issue_id: The test execution issue ID (numeric)
            results: List of results with testIssueId, testKey, status (PASS/FAIL/SKIP), and comment

        Returns:
            Dictionary with upload status and updated test count
        """
        return await xray_tool.upload_execution_results(
            execution_issue_id=execution_issue_id,
            results=results,
        )

    @tool
    async def xray_create_execution(
        project_key: str,
        summary: str,
        test_issue_ids: list[str],
        description: str = "",
    ) -> dict:
        """
        Create a test execution in Xray.

        Args:
            project_key: Jira project key
            summary: Execution summary
            test_issue_ids: List of test issue IDs to include
            description: Execution description

        Returns:
            Dictionary with created execution key
        """
        return await xray_tool.create_test_execution(
            project_key=project_key,
            summary=summary,
            test_issue_ids=test_issue_ids,
            description=description,
        )

    return xray_create_test, xray_upload_execution, xray_create_execution
