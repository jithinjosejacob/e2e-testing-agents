"""Shell MCP Tool - Run Playwright tests."""

import asyncio
import json
import re
from pathlib import Path
from langchain_core.tools import tool


class ShellTool:
    """Tool for running shell commands, specifically Playwright."""

    def __init__(self, base_dir: str | Path | None = None):
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()

    async def run_playwright(
        self,
        test_file: str | None = None,
        reporter: str = "json",
        headed: bool = False,
        timeout: int = 60000,
    ) -> dict:
        """
        Run Playwright tests.

        Args:
            test_file: Specific test file to run (optional)
            reporter: Reporter to use (json, html, list)
            headed: Whether to run in headed mode
            timeout: Test timeout in milliseconds

        Returns:
            Dictionary with test results
        """
        # Build command
        cmd = ["npx", "playwright", "test"]

        if test_file:
            cmd.append(test_file)

        cmd.extend([f"--reporter={reporter}"])

        if headed:
            cmd.append("--headed")

        cmd.extend([f"--timeout={timeout}"])

        # Run command
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=self.base_dir,
        )

        stdout, stderr = await process.communicate()

        stdout_text = stdout.decode("utf-8")
        stderr_text = stderr.decode("utf-8")

        # Parse results
        results = {
            "exit_code": process.returncode,
            "success": process.returncode == 0,
            "stdout": stdout_text,
            "stderr": stderr_text,
            "tests": [],
        }

        # Try to parse JSON reporter output
        if reporter == "json":
            try:
                # Find JSON in output
                json_match = re.search(r"\{[\s\S]*\}", stdout_text)
                if json_match:
                    json_data = json.loads(json_match.group())
                    results["parsed_results"] = self._parse_playwright_json(json_data)
            except json.JSONDecodeError:
                pass

        return results

    def _parse_playwright_json(self, json_data: dict) -> dict:
        """Parse Playwright JSON reporter output."""
        parsed = {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "tests": [],
        }

        suites = json_data.get("suites", [])

        def process_suite(suite: dict) -> None:
            for spec in suite.get("specs", []):
                for test in spec.get("tests", []):
                    parsed["total"] += 1

                    test_result = {
                        "title": spec.get("title", ""),
                        "file": spec.get("file", ""),
                        "status": "PASS",
                        "duration": 0,
                        "error": None,
                    }

                    results = test.get("results", [])
                    if results:
                        result = results[0]
                        status = result.get("status", "passed")
                        test_result["duration"] = result.get("duration", 0)

                        if status == "passed":
                            parsed["passed"] += 1
                            test_result["status"] = "PASS"
                        elif status == "failed":
                            parsed["failed"] += 1
                            test_result["status"] = "FAIL"
                            # Extract error message
                            error = result.get("error", {})
                            if error:
                                test_result["error"] = error.get("message", str(error))
                        elif status == "skipped":
                            parsed["skipped"] += 1
                            test_result["status"] = "SKIP"

                    parsed["tests"].append(test_result)

            # Process nested suites
            for child in suite.get("suites", []):
                process_suite(child)

        for suite in suites:
            process_suite(suite)

        return parsed

    async def install_playwright(self) -> dict:
        """Install Playwright browsers."""
        process = await asyncio.create_subprocess_exec(
            "npx", "playwright", "install",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=self.base_dir,
        )

        stdout, stderr = await process.communicate()

        return {
            "success": process.returncode == 0,
            "stdout": stdout.decode("utf-8"),
            "stderr": stderr.decode("utf-8"),
        }


# Create tool function for LangGraph
def create_shell_tools(base_dir: str | Path | None = None):
    """Create LangGraph-compatible shell tools."""
    shell_tool = ShellTool(base_dir)

    @tool
    async def shell_run_playwright(
        test_file: str | None = None,
        headed: bool = False,
    ) -> dict:
        """
        Run Playwright tests and return results.

        Args:
            test_file: Specific test file to run (optional, runs all if not specified)
            headed: Whether to run in headed mode (visible browser)

        Returns:
            Dictionary with test execution results including pass/fail counts
        """
        return await shell_tool.run_playwright(
            test_file=test_file,
            headed=headed,
        )

    @tool
    async def shell_install_playwright() -> dict:
        """
        Install Playwright browsers.

        Returns:
            Dictionary with installation status
        """
        return await shell_tool.install_playwright()

    return shell_run_playwright, shell_install_playwright
