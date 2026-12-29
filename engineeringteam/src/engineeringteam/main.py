
import queue
import threading
import tempfile
import zipfile
import uuid
import traceback
import copy

from pathlib import Path

import gradio as gr

from engineeringteam.crew import EngineeringTeam, set_progress_queue
from engineeringteam.styles import CSS, JS, EXAMPLES


# --------------------------------------------------
# Sandbox configuration
# --------------------------------------------------

SANDBOX_DIR = (
    Path(__file__).resolve().parents[2] / "sandbox"
).resolve()

EXCLUDED_DIRS = {
    ".venv",
    "__pycache__",
    ".git",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
}

# Never delete these files during sandbox cleanup.
PROTECTED_FILES = {
    "pyproject.toml",
}

BUILD_LOCK = threading.Lock()


# --------------------------------------------------
# Chat history normalization
# --------------------------------------------------

def normalize_history(history):
    """
    Preserve existing Gradio conversation history.

    Supports Gradio messages format and legacy tuple format.
    """

    messages = []

    if not history:
        return messages

    for item in history:

        if isinstance(item, dict):

            if "role" in item and "content" in item:
                messages.append(copy.deepcopy(item))

        elif isinstance(item, (list, tuple)) and len(item) == 2:

            user_message, assistant_message = item

            if user_message:
                messages.append({
                    "role": "user",
                    "content": str(user_message)
                })

            if assistant_message:
                messages.append({
                    "role": "assistant",
                    "content": str(assistant_message)
                })

    return messages


def history_snapshot(history):
    """Return a separate copy for Gradio streaming."""

    return copy.deepcopy(history)


# --------------------------------------------------
# Build LLM conversation context
# --------------------------------------------------

def build_conversation_context(history):
    """
    Include the complete previous chatbot conversation
    in the next CrewAI requirement.

    This allows the agents to understand follow-up requests
    instead of treating every build as an unrelated task.
    """

    if not history:
        return ""

    conversation = []

    for message in history:

        role = message.get("role", "")
        content = message.get("content", "")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(content, str):
            content = str(content)

        content = content.strip()

        if not content:
            continue

        speaker = "User" if role == "user" else "Syntra"

        conversation.append(
            f"{speaker}:\n{content}"
        )

    if not conversation:
        return ""

    return "\n\n".join([
        "PREVIOUS CONVERSATION HISTORY",
        "Use this conversation to understand follow-up requirements.",
        "Preserve relevant decisions, existing functionality, "
        "technical choices, and user instructions.",
        "Do not unnecessarily recreate or remove previously generated work.",
        "",
        *conversation
    ])


# --------------------------------------------------
# Sandbox cleanup
# --------------------------------------------------

def clean_sandbox():
    """
    Clean previous generated files while preserving:

    - sandbox/pyproject.toml
    - Excluded directories and their contents
    """

    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

    deleted_files = 0
    deleted_directories = 0

    protected_paths = {
        (SANDBOX_DIR / filename).resolve()
        for filename in PROTECTED_FILES
    }

    all_paths = sorted(
        SANDBOX_DIR.rglob("*"),
        key=lambda path: len(path.parts),
        reverse=True
    )

    for path in all_paths:

        relative_path = path.relative_to(SANDBOX_DIR)

        # Preserve excluded directories and their contents.
        if any(
            part in EXCLUDED_DIRS
            for part in relative_path.parts
        ):
            continue

        # Preserve protected files.
        if path.resolve() in protected_paths:
            continue

        try:

            if path.is_symlink() or path.is_file():

                path.unlink()
                deleted_files += 1

            elif path.is_dir():

                path.rmdir()
                deleted_directories += 1

        except OSError:
            # Keep directories containing protected content.
            pass

    print(
        f"Sandbox cleanup completed: "
        f"{deleted_files} files deleted, "
        f"{deleted_directories} directories removed."
    )

    print("Preserved: sandbox/pyproject.toml")


# --------------------------------------------------
# ZIP generation
# --------------------------------------------------

def create_project_zip():

    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

    zip_directory = (
        Path(tempfile.gettempdir()) / "syntra_downloads"
    )

    zip_directory.mkdir(parents=True, exist_ok=True)

    zip_path = (
        zip_directory /
        f"syntra_project_{uuid.uuid4().hex[:8]}.zip"
    )

    files_added = 0

    with zipfile.ZipFile(
        zip_path,
        "w",
        zipfile.ZIP_DEFLATED
    ) as zip_file:

        for file_path in SANDBOX_DIR.rglob("*"):

            if not file_path.is_file():
                continue

            if file_path.is_symlink():
                continue

            relative_path = file_path.relative_to(SANDBOX_DIR)

            if any(
                part in EXCLUDED_DIRS
                for part in relative_path.parts
            ):
                continue

            zip_file.write(
                file_path,
                arcname=str(relative_path)
            )

            files_added += 1

    if files_added == 0:
        return None

    print(f"Project ZIP created with {files_added} files.")

    return str(zip_path)


# --------------------------------------------------
# Crew execution
# --------------------------------------------------

def execute_crew(requirement, result_queue):

    try:

        print("\nStarting Syntra development workflow...\n")

        result = EngineeringTeam().crew().kickoff(
            inputs={
                "requirement": requirement
            }
        )

        result_queue.put({
            "status": "success",
            "result": str(result)
        })

    except Exception as error:

        traceback.print_exc()

        result_queue.put({
            "status": "error",
            "result": str(error)
        })


# --------------------------------------------------
# Progress message handling
# --------------------------------------------------

def get_chat_message(progress_value):

    messages = {
        25: "Architecture and technical design completed.",
        30: "Starting backend development...",
        55: "Backend development completed.",
        60: "Starting frontend development...",
        75: "Frontend development completed.",
        80: "Starting testing...",
        95: "Testing completed. Preparing your project files.",
    }

    return messages.get(
        progress_value,
        "Working on your project..."
    )


# --------------------------------------------------
# Main requirement handler
# --------------------------------------------------

def run_requirement(requirement, history):

    # Preserve all previous messages.
    history = normalize_history(history)

    requirement = (requirement or "").strip()

    if not requirement:

        yield (
            history_snapshot(history),
            "",
            gr.update(visible=False),
            ""
        )
        return

    # Prevent concurrent builds.
    if not BUILD_LOCK.acquire(blocking=False):

        history.append({
            "role": "assistant",
            "content": (
                "Another project is currently being generated. "
                "Please wait until it finishes."
            )
        })

        yield (
            history_snapshot(history),
            "",
            gr.update(),
            ""
        )
        return

    progress_queue = None

    try:

        # --------------------------------------------------
        # Capture previous conversation BEFORE adding
        # the current requirement.
        # --------------------------------------------------

        previous_context = build_conversation_context(history)

        # --------------------------------------------------
        # Append new user message.
        # --------------------------------------------------

        history.append({
            "role": "user",
            "content": requirement
        })

        history.append({
            "role": "assistant",
            "content": (
                "I'm starting your project.\n\n"
                "I'll analyze your requirement, design the solution, "
                "implement the code, and run testing."
            )
        })

        # Display existing conversation plus new requirement.
        yield (
            history_snapshot(history),
            "",
            gr.update(visible=False),
            ""
        )

        # --------------------------------------------------
        # Clean sandbox only.
        # Chat history is never cleared here.
        # --------------------------------------------------

        clean_sandbox()

        # --------------------------------------------------
        # Prepare the requirement with previous chat context.
        # --------------------------------------------------

        if previous_context:

            crew_requirement = f"""
{previous_context}

CURRENT REQUIREMENT
===================

{requirement}

IMPORTANT:
Treat the current requirement as the latest instruction.
Use the previous conversation to understand references,
follow-up changes, and previously agreed decisions.

Do not ignore relevant earlier requirements.
"""

        else:

            crew_requirement = requirement

        # --------------------------------------------------
        # Queues
        # --------------------------------------------------

        progress_queue = queue.Queue()
        result_queue = queue.Queue()

        set_progress_queue(progress_queue)

        # --------------------------------------------------
        # Start CrewAI in background
        # --------------------------------------------------

        worker = threading.Thread(
            target=execute_crew,
            args=(crew_requirement, result_queue),
            daemon=True
        )

        worker.start()

        last_progress = None
        final_result = None

        # --------------------------------------------------
        # Stream progress
        # --------------------------------------------------

        while worker.is_alive() or not result_queue.empty():

            try:

                while True:

                    progress_item = progress_queue.get_nowait()

                    if not isinstance(progress_item, tuple):
                        continue

                    if len(progress_item) == 3:

                        _, progress_value, progress_message = (
                            progress_item
                        )

                    elif len(progress_item) == 2:

                        progress_value, progress_message = (
                            progress_item
                        )

                    else:
                        continue

                    progress_value = int(progress_value)

                    if progress_value != last_progress:

                        last_progress = progress_value

                        # Update only the current assistant message.
                        history[-1]["content"] = (
                            "I'm building your project...\n\n"
                            f"**Progress: {progress_value}%**\n\n"
                            f"{progress_message}"
                        )

                        yield (
                            history_snapshot(history),
                            "",
                            gr.update(visible=False),
                            ""
                        )

            except queue.Empty:
                pass

            # Check for completion.
            try:

                final_result = result_queue.get_nowait()
                break

            except queue.Empty:
                pass

            # Continue displaying existing history.
            threading.Event().wait(0.5)

        worker.join()

        # --------------------------------------------------
        # Success
        # --------------------------------------------------

        if final_result and final_result["status"] == "success":

            zip_file = create_project_zip()

            history[-1]["content"] = (
                "Your project has been generated successfully!\n\n"
                "The development workflow has finished."
            )

            if zip_file:

                history[-1]["content"] += (
                    "\n\nYour project ZIP is available below."
                )

                yield (
                    history_snapshot(history),
                    "",
                    gr.update(
                        value=zip_file,
                        visible=True
                    ),
                    ""
                )

            else:

                history[-1]["content"] += (
                    "\n\nNo project files were found in the sandbox."
                )

                yield (
                    history_snapshot(history),
                    "",
                    gr.update(visible=False),
                    ""
                )

        # --------------------------------------------------
        # Failure
        # --------------------------------------------------

        else:

            error_message = (
                final_result["result"]
                if final_result
                else "The development process stopped unexpectedly."
            )

            history[-1]["content"] = (
                "Syntra encountered an error while building your project.\n\n"
                f"Error details:\n{error_message}"
            )

            # Attempt to provide partial project.
            zip_file = create_project_zip()

            if zip_file:

                yield (
                    history_snapshot(history),
                    "",
                    gr.update(
                        value=zip_file,
                        visible=True
                    ),
                    ""
                )

            else:

                yield (
                    history_snapshot(history),
                    "",
                    gr.update(visible=False),
                    ""
                )

    except Exception as error:

        traceback.print_exc()

        history.append({
            "role": "assistant",
            "content": (
                "An unexpected error occurred:\n\n"
                f"{str(error)}"
            )
        })

        yield (
            history_snapshot(history),
            "",
            gr.update(visible=False),
            ""
        )

    finally:

        set_progress_queue(None)
        BUILD_LOCK.release()


# --------------------------------------------------
# Gradio interface
# --------------------------------------------------

def create_interface():

    with gr.Blocks(
        title="Syntra - AI Development Agent"
    ) as demo:

        gr.Markdown(
            """
            # Syntra
            ### Your AI Software Development Agent

            Describe your software requirement. Syntra will design,
            develop, and test your application.
            """
        )

        chatbot = gr.Chatbot(
            label="Syntra Development Assistant",
            height=500
        )

        status = gr.Markdown(
            value="",
            elem_classes=["progress-message"]
        )

        # --------------------------------------------------
        # Composer
        # --------------------------------------------------

        with gr.Row(
            elem_classes=["composer-row"]
        ):

            requirement = gr.Textbox(
                placeholder="Describe what you want to build...",
                lines=1,
                max_lines=1,
                show_label=False,
                scale=10,
                container=False
            )

            send_button = gr.Button(
                "→",
                variant="primary",
                elem_classes=["send-button"],
                scale=0,
                min_width=46
            )

        # --------------------------------------------------
        # Examples
        # --------------------------------------------------

        gr.Examples(
            examples=EXAMPLES,
            inputs=requirement,
            label="Try an example"
        )

        # --------------------------------------------------
        # Download
        # --------------------------------------------------

        download_file = gr.File(
            label="Download Project ZIP",
            visible=False,
            elem_classes=["compact-download"]
        )

        # --------------------------------------------------
        # Submit
        # --------------------------------------------------

        send_button.click(
            fn=run_requirement,
            inputs=[
                requirement,
                chatbot
            ],
            outputs=[
                chatbot,
                requirement,
                download_file,
                status
            ]
        )

        # Enter key submission.
        requirement.submit(
            fn=run_requirement,
            inputs=[
                requirement,
                chatbot
            ],
            outputs=[
                chatbot,
                requirement,
                download_file,
                status
            ]
        )

    return demo


# --------------------------------------------------
# Application entry point
# --------------------------------------------------

def run():

    demo = create_interface()

    demo.queue().launch(
        css=CSS,
        js=JS
    )


if __name__ == "__main__":
    run()
