"""Test execution data models."""

from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime


class TestStatus(str, Enum):
    """Test execution status for Xray Cloud."""

    PASS = "PASSED"
    FAIL = "FAILED"
    SKIP = "SKIPPED"
    TODO = "TODO"


class TestResult(BaseModel):
    """Result of a single test execution."""

    test_key: str = Field(..., description="Xray test key")
    test_title: str = Field(..., description="Test title")
    status: TestStatus = Field(..., description="Execution status")
    duration_ms: int = Field(default=0, description="Execution duration in ms")
    error_message: str | None = Field(default=None, description="Error message if failed")
    comment: str = Field(default="Executed via Playwright", description="Execution comment")

    def to_xray_dict(self) -> dict:
        """Convert to Xray API format."""
        result = {
            "testKey": self.test_key,
            "status": self.status.value,
            "comment": self.comment,
        }
        if self.error_message:
            result["comment"] = f"{self.comment}\n\nError: {self.error_message}"
        return result


class ExecutionResult(BaseModel):
    """Complete test execution result."""

    issue_key: str = Field(..., description="Related Jira issue key")
    execution_key: str | None = Field(default=None, description="Xray Test Execution key")
    test_results: list[TestResult] = Field(
        default_factory=list, description="Individual test results"
    )
    start_time: datetime = Field(default_factory=datetime.now, description="Execution start time")
    end_time: datetime | None = Field(default=None, description="Execution end time")

    @property
    def total_tests(self) -> int:
        """Total number of tests."""
        return len(self.test_results)

    @property
    def passed_tests(self) -> int:
        """Number of passed tests."""
        return sum(1 for r in self.test_results if r.status == TestStatus.PASS)

    @property
    def failed_tests(self) -> int:
        """Number of failed tests."""
        return sum(1 for r in self.test_results if r.status == TestStatus.FAIL)

    @property
    def skipped_tests(self) -> int:
        """Number of skipped tests."""
        return sum(1 for r in self.test_results if r.status == TestStatus.SKIP)

    def to_xray_payload(self) -> dict:
        """Convert to Xray execution upload format."""
        return {
            "testExecutionKey": self.execution_key,
            "tests": [r.to_xray_dict() for r in self.test_results],
        }
