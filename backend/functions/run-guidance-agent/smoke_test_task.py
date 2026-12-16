# Exercise the agent's tools and structured output on real data.

import guidance_agent
import guidance_tools
from pydantic import BaseModel, Field

PROMPT_VERSION = "smoke-test-v3"
SYSTEM_PROMPT = (
    "You check that a career guidance service is working. Use the tools to look up the facts you need, and "
    "report only what they return. A skill that is not evidenced is one the resume does not show, not one the "
    "candidate lacks."
)
PROMPT = (
    "Find the candidate's target role, their lowest-rated assessment criterion and the three skills not "
    "evidenced in their resume that most postings ask for. Then say why the role asks for the first of "
    "those skills, citing the posting lines you used."
)


class OutputModel(BaseModel):
    """The smoke test's result."""

    role_title: str = Field(description="The candidate's target role")
    lowest_criterion: str = Field(description="The name of the lowest-rated assessment criterion")
    top_skills_not_evidenced: list[str] = Field(
        max_length=3, description="The three skills not evidenced in the resume that most postings ask for"
    )
    top_skill_reason: str = Field(description="Why the role asks for the first of those skills, in one sentence")
    source_posting_ids: list[int] = Field(description="The posting_id values of the posting lines that reason uses")
    summary: str = Field(description="One short sentence that states these facts")


def make_tools(resume_id, role_id):
    return guidance_tools.make_tools(resume_id, role_id)


def prepare(resume_id, role_id, application_id=None):
    return guidance_agent.TaskRun(PROMPT, OutputModel)