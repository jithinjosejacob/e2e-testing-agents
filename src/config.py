"""Configuration management for E2E Testing Agents."""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Jira Configuration
    jira_base_url: str = Field(..., alias="JIRA_BASE_URL")
    jira_email: str = Field(..., alias="JIRA_EMAIL")
    jira_api_token: str = Field(..., alias="JIRA_API_TOKEN")
    jira_project_key: str = Field(..., alias="JIRA_PROJECT_KEY")

    # Xray Configuration
    xray_base_url: str = Field(..., alias="XRAY_BASE_URL")
    xray_client_id: str = Field(..., alias="XRAY_CLIENT_ID")
    xray_client_secret: str = Field(..., alias="XRAY_CLIENT_SECRET")

    # Playwright Configuration
    base_url: str = Field(..., alias="BASE_URL")

    # MCP Configuration (optional)
    mcp_server_url: str | None = Field(None, alias="MCP_SERVER_URL")

    # Slack Configuration (optional)
    slack_webhook_url: str | None = Field(None, alias="SLACK_WEBHOOK_URL")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
