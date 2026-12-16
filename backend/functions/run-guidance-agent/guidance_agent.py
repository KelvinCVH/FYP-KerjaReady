# The global model receives no raw resume text through tools and only redacted evidence for insights.

import json
import os
from dataclasses import dataclass
from typing import Callable

from botocore.config import Config
from strands import Agent
from strands.hooks import AfterToolCallEvent, BeforeInvocationEvent, BeforeToolCallEvent, HookProvider, HookRegistry
from strands.models import BedrockModel

MAX_TOOL_CALLS = 10
MAX_CORRECTIONS = 2
MAX_TOKENS = 8000
# The Lambda timeout bounds the full run even when one Bedrock request takes a while.
BEDROCK_CONFIG = Config(read_timeout=120, retries={"max_attempts": 3, "mode": "standard"})


@dataclass
class TaskRun:

    prompt: str
    output_model: type
    finish: Callable[[dict], dict] = lambda output: output


class ToolCallLimit(HookProvider):
    # Limit tool calls while allowing structured output and tracking corrections.

    def __init__(self, output_tool, max_calls=MAX_TOOL_CALLS):
        self.output_tool = output_tool
        self.max_calls = max_calls
        self.calls = 0
        self.corrections = 0
        self.last_rejection = None

    def register_hooks(self, registry: HookRegistry, **kwargs) -> None:
        registry.add_callback(BeforeInvocationEvent, self.reset)
        registry.add_callback(BeforeToolCallEvent, self.count)
        registry.add_callback(AfterToolCallEvent, self.record_rejection)

    def reset(self, event: BeforeInvocationEvent) -> None:
        self.calls = 0
        self.corrections = 0
        self.last_rejection = None

    def count(self, event: BeforeToolCallEvent) -> None:
        if event.tool_use["name"] == self.output_tool:
            return
        self.calls += 1
        if self.calls > self.max_calls:
            event.cancel_tool = (
                f"Tool call limit reached: a run may make at most {self.max_calls} tool calls. "
                "Finish with the information you already have."
            )

    def record_rejection(self, event: AfterToolCallEvent) -> None:
        if event.tool_use["name"] == self.output_tool and event.result.get("status") == "error":
            self.corrections += 1
            self.last_rejection = " ".join(block.get("text", "") for block in event.result.get("content", []))
            # Record validation rules without including model text.
            print(json.dumps({"output_rejected": self.corrections, "errors": self.last_rejection}))


def model_id():
    return os.environ["GUIDANCE_MODEL_ID"]


def build_agent(system_prompt, tools, limit):
    model = BedrockModel(
        model_id=model_id(),
        region_name=os.environ.get("AWS_REGION", "ap-southeast-5"),
        max_tokens=MAX_TOKENS,
        # Use non-streaming Converse so the role needs only bedrock:InvokeModel.
        streaming=False,
        boto_client_config=BEDROCK_CONFIG,
    )
    # Disable the default callback to keep model text out of logs.
    return Agent(model=model, system_prompt=system_prompt, tools=tools, hooks=[limit], callback_handler=None)


def run_agent(agent, prompt, output_model, limit):
    result = agent(prompt, structured_output_model=output_model,
                   limits={"structured_output_attempts": MAX_CORRECTIONS + 1})
    if result.structured_output is None:
        if result.stop_reason == "limit_structured_output_attempts":
            raise ValueError(f"The output failed its checks {limit.corrections} times. {limit.last_rejection}")
        raise ValueError("The agent returned no structured output")
    usage = result.metrics.accumulated_usage
    return result.structured_output.model_dump(), usage.get("inputTokens"), usage.get("outputTokens")