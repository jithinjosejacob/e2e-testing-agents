"""Base agent class for E2E Testing Agents."""

from abc import ABC, abstractmethod
from typing import Any
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

from ..config import get_settings


class BaseAgent(ABC):
    """Base class for all E2E testing agents."""

    def __init__(self, model_name: str = "claude-sonnet-4-20250514"):
        self.settings = get_settings()
        self.llm = ChatAnthropic(model=model_name, temperature=0)

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the agent name."""
        pass

    async def invoke(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """
        Invoke the agent with input data.

        Args:
            input_data: Dictionary containing input for the agent

        Returns:
            Dictionary containing agent output
        """
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=self._format_input(input_data)),
        ]

        response = await self.llm.ainvoke(messages)
        return self._parse_output(response.content)

    @abstractmethod
    def _format_input(self, input_data: dict[str, Any]) -> str:
        """Format input data for the LLM."""
        pass

    @abstractmethod
    def _parse_output(self, output: str) -> dict[str, Any]:
        """Parse LLM output into structured data."""
        pass
