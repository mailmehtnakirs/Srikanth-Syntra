
from pathlib import Path
from typing import Type, Literal
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


SANDBOX_DIR = Path("sandbox").resolve()
SANDBOX_DIR.mkdir(parents=True, exist_ok=True)


class FileToolInput(BaseModel):
    action: Literal["write", "read", "append"] = Field(
        description="Operation: write, read, or append"
    )
    filename: str = Field(
        description="File name relative to the sandbox directory"
    )
    content: str = Field(
        default="",
        description="Content to write or append. Leave empty for read."
    )


class FileManagerTool(BaseTool):
    name: str = "Sandbox File Manager"
    description: str = (
        "Create, overwrite, append to, or read files inside the "
        "sandbox directory. Use this tool to manage project source code."
    )
    args_schema: Type[BaseModel] = FileToolInput

    def _run(
        self,
        action: str,
        filename: str,
        content: str = ""
    ) -> str:
        try:
            path = (SANDBOX_DIR / filename).resolve()

            if not path.is_relative_to(SANDBOX_DIR):
                return "Error: Access outside sandbox is not allowed."

            if action == "read":
                if not path.is_file():
                    return f"Error: File not found: {filename}"
                return path.read_text(encoding="utf-8")

            path.parent.mkdir(parents=True, exist_ok=True)

            if action == "write":
                path.write_text(content, encoding="utf-8")
            elif action == "append":
                with path.open("a", encoding="utf-8") as file:
                    file.write(content)
            else:
                return "Error: Unsupported operation."

            return f"Successfully {action}ed {filename}"

        except Exception as e:
            return f"File operation failed: {e}"
