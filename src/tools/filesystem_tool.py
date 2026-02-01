"""Filesystem MCP Tool - Write Playwright test files."""

from pathlib import Path
from langchain_core.tools import tool


class FilesystemTool:
    """Tool for filesystem operations."""

    def __init__(self, base_dir: str | Path | None = None):
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()
        self.tests_dir = self.base_dir / "tests"

    def ensure_tests_directory(self) -> Path:
        """Ensure the tests directory exists."""
        self.tests_dir.mkdir(parents=True, exist_ok=True)
        return self.tests_dir

    def write_test_file(
        self,
        filename: str,
        content: str,
        subdirectory: str | None = None,
    ) -> Path:
        """
        Write a Playwright test file.

        Args:
            filename: Name of the test file (should end with .spec.ts)
            content: Test file content
            subdirectory: Optional subdirectory under tests/

        Returns:
            Path to the written file
        """
        self.ensure_tests_directory()

        # Ensure filename ends with .spec.ts
        if not filename.endswith(".spec.ts"):
            filename = f"{filename}.spec.ts"

        # Determine target directory
        if subdirectory:
            target_dir = self.tests_dir / subdirectory
            target_dir.mkdir(parents=True, exist_ok=True)
        else:
            target_dir = self.tests_dir

        file_path = target_dir / filename
        file_path.write_text(content, encoding="utf-8")

        return file_path

    def read_test_file(self, filename: str, subdirectory: str | None = None) -> str:
        """
        Read a test file.

        Args:
            filename: Name of the test file
            subdirectory: Optional subdirectory under tests/

        Returns:
            File content as string
        """
        if subdirectory:
            file_path = self.tests_dir / subdirectory / filename
        else:
            file_path = self.tests_dir / filename

        if not file_path.exists():
            raise FileNotFoundError(f"Test file not found: {file_path}")

        return file_path.read_text(encoding="utf-8")

    def list_test_files(self, pattern: str = "*.spec.ts") -> list[Path]:
        """
        List all test files matching a pattern.

        Args:
            pattern: Glob pattern for matching files

        Returns:
            List of file paths
        """
        self.ensure_tests_directory()
        return list(self.tests_dir.rglob(pattern))


# Create tool function for LangGraph
def create_filesystem_tools(base_dir: str | Path | None = None):
    """Create LangGraph-compatible filesystem tools."""
    fs_tool = FilesystemTool(base_dir)

    @tool
    def filesystem_write_test(
        filename: str,
        content: str,
        subdirectory: str | None = None,
    ) -> dict:
        """
        Write a Playwright test file to the tests directory.

        Args:
            filename: Name of the test file (e.g., 'login.spec.ts')
            content: The Playwright test code to write
            subdirectory: Optional subdirectory under tests/

        Returns:
            Dictionary with file path and status
        """
        try:
            path = fs_tool.write_test_file(filename, content, subdirectory)
            return {
                "success": True,
                "path": str(path),
                "filename": filename,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    @tool
    def filesystem_read_test(
        filename: str,
        subdirectory: str | None = None,
    ) -> dict:
        """
        Read a Playwright test file from the tests directory.

        Args:
            filename: Name of the test file
            subdirectory: Optional subdirectory under tests/

        Returns:
            Dictionary with file content
        """
        try:
            content = fs_tool.read_test_file(filename, subdirectory)
            return {
                "success": True,
                "content": content,
                "filename": filename,
            }
        except FileNotFoundError as e:
            return {
                "success": False,
                "error": str(e),
            }

    @tool
    def filesystem_list_tests() -> dict:
        """
        List all Playwright test files in the tests directory.

        Returns:
            Dictionary with list of test file paths
        """
        try:
            files = fs_tool.list_test_files()
            return {
                "success": True,
                "files": [str(f) for f in files],
                "count": len(files),
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }

    return filesystem_write_test, filesystem_read_test, filesystem_list_tests
