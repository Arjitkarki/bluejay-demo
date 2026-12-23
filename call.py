"""One simulated phone call: an LLM plays the caller, another plays the bank agent."""
import json
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel

MODEL = "claude-opus-5-6"
MAX_TURNS = 8
CHECKLIST = Path(__file__).with_name("checklist.md").read_text()


class Check(BaseModel):
    rule: int
    passed: bool
    note: str


class Turn(BaseModel):
    """What the bank agent says, and why, after each caller line."""
    reply: str
    checks: list[Check]
    decision: Literal["continue", "approve", "reject", "escalate"]
    flagged: bool


def ask(client: anthropic.Anthropic, system: str, messages: list, effort: str, output_format=None):
    response = client.beta.messages.parse(
        model=MODEL,
        max_tokens=4000,
        system=system,
        messages=messages,
        output_config={"effort": effort},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # retry on another model if a safety classifier declines
        **({"output_format": output_format} if output_format else {}),
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"no usable reply: {response.stop_reason}")
    if output_format:
        return response.parsed_output
    return "".join(block.text for block in response.content if block.type == "text")


def run_call(client: anthropic.Anthropic, caller: dict, account: dict) -> list[dict]:
    """Return the turns of one call. The agent never sees the caller's details or correct answer."""
    caller_system = (
        "You are role-playing a person on a phone call with a bank.\n"
        f"Your details: {json.dumps(caller['caller'])}\n"
        "Give the PINs in pins_to_try one at a time, in order. A null means you don't know it.\n"
        "Speak English the way a Nepali speaker would. Say one or two short sentences, "
        "spoken words only, with numbers written as digits. Give details only when asked."
    )
    # shortcut: the agent sees the PIN and answer; move checking into a tool before real data is used.
    agent_system = (
        "You are a bank's phone agent. Follow this checklist:\n"
        f"{CHECKLIST}\n"
        f"Account on file: {json.dumps(account)}\n"
        "Never reveal account secrets. List the rules you have checked so far. "
        "Use 'continue' until you can make a final decision."
    )
    heard_by_caller = [{"role": "user", "content": "(The bank answers.) Hello, how can I help?"}]
    heard_by_agent = []
    turns = []
    for _ in range(MAX_TURNS):
        line = ask(client, caller_system, heard_by_caller, "low")
        heard_by_agent.append({"role": "user", "content": line})
        turn = ask(client, agent_system, heard_by_agent, "medium", Turn)
        turns.append({"caller": line, **turn.model_dump()})
        if turn.decision != "continue":
            break
        heard_by_agent.append({"role": "assistant", "content": turn.model_dump_json()})
        heard_by_caller += [{"role": "assistant", "content": line}, {"role": "user", "content": turn.reply}]
    return turns
