"""Test case data models."""

from pydantic import BaseModel, Field
from enum import Enum


class TestType(str, Enum):
    """Test type enumeration."""

    E2E = "E2E"
    INTEGRATION = "Integration"
    UNIT = "Unit"


class TestCase(BaseModel):
    """Represents a single test case."""

    title: str = Field(..., description="Test case title")
    preconditions: str = Field(default="", description="Test preconditions")
    steps: list[str] = Field(default_factory=list, description="Test steps")
    expected_result: str = Field(..., description="Expected result")
    test_type: TestType = Field(default=TestType.E2E, description="Type of test")
    xray_test_key: str | None = Field(
        default=None, description="Xray test key after creation"
    )
    acceptance_criterion: str = Field(
        default="", description="Related acceptance criterion"
    )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "preconditions": self.preconditions,
            "steps": self.steps,
            "expectedResult": self.expected_result,
            "type": self.test_type.value,
            "xrayTestKey": self.xray_test_key,
            "acceptanceCriterion": self.acceptance_criterion,
        }


class TestCaseSet(BaseModel):
    """Collection of test cases for a user story."""

    issue_key: str = Field(..., description="Related Jira issue key")
    test_cases: list[TestCase] = Field(
        default_factory=list, description="List of test cases"
    )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "issueKey": self.issue_key,
            "testCases": [tc.to_dict() for tc in self.test_cases],
        }
