"""Main entry point for E2E Testing Agents."""

import asyncio
import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from .workflow import run_workflow
from .config import get_settings


# Load environment variables
load_dotenv()

console = Console()


async def run_e2e_agent(issue_key: str, verbose: bool = False) -> None:
    """
    Run the E2E testing agent for a given Jira issue.

    Args:
        issue_key: Jira issue key (e.g., XT-123)
        verbose: Whether to show detailed output
    """
    console.print(Panel.fit(
        f"[bold blue]E2E Testing Agent[/bold blue]\n"
        f"Processing: [green]{issue_key}[/green]",
        border_style="blue",
    ))

    # Validate settings
    try:
        settings = get_settings()
        if verbose:
            console.print(f"[dim]Jira URL: {settings.jira_base_url}[/dim]")
            console.print(f"[dim]Xray URL: {settings.xray_base_url}[/dim]")
            console.print(f"[dim]Target URL: {settings.base_url}[/dim]")
    except Exception as e:
        console.print(f"[red]Configuration error: {e}[/red]")
        console.print("[yellow]Please check your .env file[/yellow]")
        sys.exit(1)

    # Run workflow with progress indicator
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running E2E workflow...", total=None)

        try:
            result = await run_workflow(issue_key)
            progress.update(task, description="Workflow complete!")
        except Exception as e:
            progress.update(task, description="[red]Workflow failed![/red]")
            console.print(f"\n[red]Error: {e}[/red]")
            if verbose:
                import traceback
                console.print(traceback.format_exc())
            sys.exit(1)

    # Display results
    console.print()

    if result.get("summary"):
        console.print(Panel(
            result["summary"],
            title="[bold]Test Execution Summary[/bold]",
            border_style="green" if not result.get("errors") else "yellow",
        ))

    if result.get("errors") and verbose:
        console.print("\n[bold red]Errors encountered:[/bold red]")
        for error in result["errors"]:
            console.print(f"  [red]- {error}[/red]")

    # Show generated artifacts
    if result.get("test_file_path"):
        console.print(f"\n[bold]Generated test file:[/bold] {result['test_file_path']}")

    if result.get("xray_test_keys"):
        console.print(f"\n[bold]Xray tests created:[/bold] {len(result['xray_test_keys'])}")

    if result.get("execution_key"):
        console.print(f"[bold]Xray execution:[/bold] {result['execution_key']}")

    if result.get("report_path"):
        console.print(f"[bold]Summary report:[/bold] {result['report_path']}")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="E2E Testing Agent - Autonomous test generation and execution",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  e2e-agent XT-123           Process a single Jira issue
  e2e-agent XT-123 -v        Process with verbose output
  e2e-agent --setup          Initialize Playwright and dependencies
        """,
    )

    parser.add_argument(
        "issue_key",
        nargs="?",
        help="Jira issue key to process (e.g., XT-123)",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show detailed output",
    )

    parser.add_argument(
        "--setup",
        action="store_true",
        help="Initialize Playwright browsers and dependencies",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run without uploading to Xray",
    )

    args = parser.parse_args()

    if args.setup:
        console.print("[bold]Setting up Playwright...[/bold]")
        import subprocess
        subprocess.run(["npx", "playwright", "install"], check=True)
        console.print("[green]Setup complete![/green]")
        return

    if not args.issue_key:
        parser.print_help()
        sys.exit(1)

    # Run the async workflow
    asyncio.run(run_e2e_agent(args.issue_key, args.verbose))


if __name__ == "__main__":
    main()
