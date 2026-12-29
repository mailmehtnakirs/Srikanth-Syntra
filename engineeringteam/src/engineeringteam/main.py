
import os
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
# Conversation context for CrewAI
# --------------------------------------------------

def build_conversation_context(history):
    """
    Pass previous user and assistant messages to CrewAI.

    This allows Syntra to understand follow-up requirements
    and modify previously generated applications.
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
        "Use the complete previous conversation to understand "
        "the user's requirements and follow-up instructions.",
        "Preserve previously agreed technical decisions.",
        "When the user requests changes to an existing application, "
        "modify the existing project instead of recreating it.",
        "Do not delete existing project files unless explicitly requested.",
        "",
        *conversation
    ])


# --------------------------------------------------
# Sandbox management
# --------------------------------------------------

def prepare_sandbox():
    """
    Ensure the sandbox exists.

    IMPORTANT:
    Do not clean the sandbox between builds.

    Existing generated files must remain available so
    CrewAI can modify previously generated applications.
    """

    SANDBOX_DIR.mkdir(parents=True, exist_ok=True)

    protected_file = SANDBOX_DIR / "pyproject.toml"

    if protected_file.exists():
        print("Preserving sandbox/pyproject.toml")

    print(f"Existing project files retained in: {SANDBOX_DIR}")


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

            # Exclude virtual environments, caches and Git data.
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

    # Preserve the complete existing conversation.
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

    try:

        # --------------------------------------------------
        # Capture previous conversation.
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

        yield (
            history_snapshot(history),
            "",
            gr.update(visible=False),
            ""
        )

        # --------------------------------------------------
        # Preserve existing project files.
        # --------------------------------------------------

        prepare_sandbox()

        # --------------------------------------------------
        # Prepare CrewAI requirement.
        # --------------------------------------------------

        if previous_context:

            crew_requirement = f"""
{previous_context}

CURRENT REQUIREMENT
===================

{requirement}

IMPORTANT INSTRUCTIONS:

1. Treat the current requirement as the latest instruction.

2. Use previous conversation messages to understand
   follow-up requests and existing application decisions.

3. Inspect existing sandbox files before implementing changes.

4. If the user requests modifications to an existing application,
   update the existing files instead of creating a separate project.

5. Preserve existing functionality unless the user explicitly
   requests its removal.

6. Do not delete existing project files unnecessarily.

7. Run appropriate tests after implementing the changes.
"""

        else:

            crew_requirement = f"""
CURRENT REQUIREMENT
===================

{requirement}

Inspect the sandbox before creating files.
Preserve existing files and functionality unless
the user explicitly requests a fresh project.
"""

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

                        # Only update the current assistant message.
                        # Previous conversation remains untouched.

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
                    "\n\nYour complete project ZIP is available below."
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

            # Preserve and offer partial project files.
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
        # Submit button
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

        # --------------------------------------------------
        # Enter key submission
        # --------------------------------------------------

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
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 10000)),
        css=CSS,
        js=JS
    )


if __name__ == "__main__":
    run()
