
import os
import time
import queue
import truststore

from dotenv import load_dotenv

load_dotenv()
truststore.inject_into_ssl()

import engineeringteam.patch

from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent

from .tools.sandbox_tools import sandbox_tools


# --------------------------------------------------
# LLM configuration
# --------------------------------------------------

groq_api_key = os.environ["GROQ_API_KEY"]

# Architecture and technical design
groq_llm = LLM(
    model="groq/openai/gpt-oss-120b",
    api_key=groq_api_key,
    temperature=0.2,
    max_tokens=500,
    max_retries=5,
)

# Backend, frontend, and testing
engineering_llm = LLM(
    model="groq/openai/gpt-oss-20b",
    api_key=groq_api_key,
    temperature=0.1,
    max_tokens=1500,
    max_retries=2,
)


# --------------------------------------------------
# Progress reporting
# --------------------------------------------------

_PROGRESS_QUEUE = None


def set_progress_queue(progress_queue):
    global _PROGRESS_QUEUE
    _PROGRESS_QUEUE = progress_queue


def report_progress(value, message):
    if _PROGRESS_QUEUE is not None:
        try:
            _PROGRESS_QUEUE.put(("progress", value, message))
        except Exception:
            pass


# --------------------------------------------------
# Wait between sequential tasks
# --------------------------------------------------

def wait_between_tasks(output, next_task, progress_value):

    report_progress(
        progress_value,
        f"Task completed. Waiting 60 seconds before {next_task}..."
    )

    print(f"\nWaiting 60 seconds before {next_task}...")

    time.sleep(60)

    report_progress(
        progress_value,
        f"60-second wait completed. Starting {next_task}..."
    )

    print(f"\nStarting {next_task}...")

    return output


# --------------------------------------------------
# Task completion callbacks
# --------------------------------------------------

def design_completed(output):
    report_progress(25, "Design completed.")

    return wait_between_tasks(
        output,
        "Backend Development",
        30
    )


def backend_completed(output):
    report_progress(55, "Backend development completed.")

    return wait_between_tasks(
        output,
        "Frontend Development",
        60
    )


def frontend_completed(output):
    report_progress(75, "Frontend development completed.")

    return wait_between_tasks(
        output,
        "Testing",
        80
    )


def testing_completed(output):
    report_progress(
        95,
        "Testing completed. Preparing your project..."
    )

    return output


# --------------------------------------------------
# Engineering Team
# --------------------------------------------------

@CrewBase
class EngineeringTeam:

    agents: list[BaseAgent]
    tasks: list[Task]

    # --------------------------------------------------
    # Agents
    # --------------------------------------------------

    @agent
    def engineering_lead(self):

        return Agent(
            config=self.agents_config["engineering_lead"],
            llm=groq_llm,
            verbose=True,
            mcps=["https://mcp.context7.com/mcp"],
            max_iter=3,
        )

    @agent
    def backend_engineer(self):

        return Agent(
            config=self.agents_config["backend_engineer"],
            llm=engineering_llm,
            verbose=True,
            tools=sandbox_tools,
            max_iter=4,
        )

    @agent
    def frontend_engineer(self):

        return Agent(
            config=self.agents_config["frontend_engineer"],
            llm=engineering_llm,
            verbose=True,
            tools=sandbox_tools,
            mcps=["https://mcp.context7.com/mcp"],
            max_iter=3,
        )

    @agent
    def test_engineer(self):

        return Agent(
            config=self.agents_config["test_engineer"],
            llm=engineering_llm,
            verbose=True,
            tools=sandbox_tools,
            max_iter=3,
        )

    # --------------------------------------------------
    # Tasks
    # --------------------------------------------------

    @task
    def design_task(self):

        return Task(
            config=self.tasks_config["design_task"],
            callback=design_completed,
        )

    @task
    def code_task(self):

        return Task(
            config=self.tasks_config["code_task"],
            callback=backend_completed,
        )

    @task
    def frontend_task(self):

        return Task(
            config=self.tasks_config["frontend_task"],
            callback=frontend_completed,
        )

    @task
    def test_task(self):

        return Task(
            config=self.tasks_config["test_task"],
            callback=testing_completed,
        )

    # --------------------------------------------------
    # Crew
    # --------------------------------------------------

    @crew
    def crew(self):

        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            tracing=True,
        )
