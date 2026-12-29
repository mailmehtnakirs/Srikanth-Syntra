
from crewai.tools import tool
from pathlib import Path
import shutil
import subprocess


# --------------------------------------------------
# Sandbox configuration
# --------------------------------------------------

SANDBOX_DIR = (Path(__file__).resolve().parents[3] / "sandbox").resolve()
SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

DOCKER_IMAGE = "ghcr.io/astral-sh/uv:python3.13-bookworm-slim"


def _safe_path(filename: str) -> Path:
    """Resolve a filename and prevent access outside the sandbox."""

    if not filename or Path(filename).is_absolute():
        raise ValueError("Please provide a valid relative filename.")

    path = (SANDBOX_DIR / filename).resolve()

    if not path.is_relative_to(SANDBOX_DIR):
        raise ValueError("Access outside the sandbox is not allowed.")

    return path


def _docker_command(command: list[str], timeout: int = 300):
    """Run a command inside the isolated Docker container."""

    return subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{SANDBOX_DIR}:/workspace",
            "-w",
            "/workspace",
            DOCKER_IMAGE,
            *command,
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _format_result(result) -> str:
    """Format subprocess output."""

    return (
        f"Exit code: {result.returncode}\n\n"
        f"--- STDOUT ---\n"
        f"{result.stdout or '(empty)'}\n\n"
        f"--- STDERR ---\n"
        f"{result.stderr or '(empty)'}"
    )


# --------------------------------------------------
# Sandbox initialization
# --------------------------------------------------

def reset_sandbox() -> None:
    """Reset the sandbox and initialize a fresh uv project."""

    if SANDBOX_DIR.exists():
        shutil.rmtree(SANDBOX_DIR)

    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        ["uv", "init", "--bare", "--python", "3.13"],
        cwd=SANDBOX_DIR,
        check=True,
    )

    subprocess.run(
        ["uv", "--system-certs", "add", "gradio"],
        cwd=SANDBOX_DIR,
        check=True,
    )


# --------------------------------------------------
# List sandbox files
# --------------------------------------------------

@tool("List Sandbox Files")
def list_sandbox_files() -> str:
    """List all files currently available in the sandbox."""

    files = sorted(
        str(path.relative_to(SANDBOX_DIR))
        for path in SANDBOX_DIR.rglob("*")
        if path.is_file()
    )

    return "\n".join(files) if files else "The sandbox is empty."


# --------------------------------------------------
# Read sandbox file
# --------------------------------------------------

@tool("Read Sandbox File")
def read_sandbox_file(filename: str) -> str:
    """
    Read a UTF-8 text file from the sandbox.

    Args:
        filename: Relative path of the file to read.
    """

    try:
        path = _safe_path(filename)

        if not path.is_file():
            return f"File not found: {filename}"

        return path.read_text(encoding="utf-8")

    except (ValueError, OSError) as error:
        return f"Unable to read file: {error}"


# --------------------------------------------------
# Write sandbox file
# --------------------------------------------------

@tool("Write Sandbox File")
def write_sandbox_file(filename: str, content: str) -> str:
    """
    Create or overwrite a UTF-8 text file in the sandbox.

    Use this tool to create the initial file.
    For additional sections, use Append Sandbox File.

    Args:
        filename: Relative path of the file.
        content: Initial file content.
    """

    try:
        path = _safe_path(filename)

        if not isinstance(content, str):
            return "Error: File content must be a string."

        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(
            content,
            encoding="utf-8",
            newline="\n",
        )

        return (
            f"Successfully wrote {filename}. "
            f"Characters written: {len(content)}"
        )

    except (ValueError, OSError) as error:
        return f"Unable to write file: {error}"


# --------------------------------------------------
# Append to sandbox file
# --------------------------------------------------

@tool("Append Sandbox File")
def append_sandbox_file(filename: str, content: str) -> str:
    """
    Append a section of text to an existing sandbox file.

    Do not use this tool to overwrite existing content.
    Include appropriate newlines between code sections.

    Args:
        filename: Relative path of the file.
        content: Additional content to append.
    """

    try:
        path = _safe_path(filename)

        if not isinstance(content, str):
            return "Error: File content must be a string."

        if not path.is_file():
            return (
                f"File not found: {filename}. "
                "Create it first using Write Sandbox File."
            )

        with path.open(
            "a",
            encoding="utf-8",
            newline="\n",
        ) as file:
            file.write(content)

        return (
            f"Successfully appended to {filename}. "
            f"Characters appended: {len(content)}"
        )

    except (ValueError, OSError) as error:
        return f"Unable to append to file: {error}"


# --------------------------------------------------
# Validate Python syntax
# --------------------------------------------------

@tool("Validate Sandbox Python File")
def validate_sandbox_python(filename: str) -> str:
    """
    Check Python syntax without executing the application.

    Args:
        filename: Relative path of a Python file.
    """

    try:
        path = _safe_path(filename)

        if not path.is_file():
            return f"Python file not found: {filename}"

        if path.suffix.lower() != ".py":
            return "Error: Only Python (.py) files can be validated."

        relative_filename = path.relative_to(SANDBOX_DIR).as_posix()

        result = _docker_command(
            [
                "python",
                "-m",
                "py_compile",
                relative_filename,
            ],
            timeout=60,
        )

        if result.returncode == 0:
            return f"Syntax validation passed: {filename}\n{_format_result(result)}"

        return f"Syntax validation failed: {filename}\n{_format_result(result)}"

    except subprocess.TimeoutExpired:
        return "Python syntax validation timed out."

    except (ValueError, OSError) as error:
        return f"Validation error: {error}"


# --------------------------------------------------
# Run Python file inside Docker
# --------------------------------------------------

@tool("Run Sandbox Python File")
def run_sandbox_python(filename: str) -> str:
    """
    Execute a Python file inside an isolated Docker container.

    Args:
        filename: Relative path of the Python file.
    """

    try:
        path = _safe_path(filename)

        if not path.is_file():
            return f"Python file not found: {filename}"

        if path.suffix.lower() != ".py":
            return "Error: Only Python (.py) files can be executed."

        relative_filename = path.relative_to(SANDBOX_DIR).as_posix()

        result = _docker_command(
            [
                "uv",
                "run",
                relative_filename,
            ],
            timeout=300,
        )

        return _format_result(result)

    except subprocess.TimeoutExpired as error:
        stdout = (
            error.stdout.decode(errors="replace")
            if isinstance(error.stdout, bytes)
            else (error.stdout or "")
        )

        stderr = (
            error.stderr.decode(errors="replace")
            if isinstance(error.stderr, bytes)
            else (error.stderr or "")
        )

        return (
            "Execution timed out after 300 seconds.\n\n"
            f"--- STDOUT ---\n{stdout or '(empty)'}\n\n"
            f"--- STDERR ---\n{stderr or '(empty)'}"
        )

    except (ValueError, OSError) as error:
        return f"Execution error: {error}"


# --------------------------------------------------
# Register CrewAI tools
# --------------------------------------------------

sandbox_tools = [
    list_sandbox_files,
    read_sandbox_file,
    write_sandbox_file,
    append_sandbox_file,
    validate_sandbox_python,
    run_sandbox_python,
]


# --------------------------------------------------
# Disable tool caching
# --------------------------------------------------

def _never_cache(*args, **kwargs) -> bool:
    return False


for sandbox_tool in sandbox_tools:
    sandbox_tool.cache_function = _never_cache
