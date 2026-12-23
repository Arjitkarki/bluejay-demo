"""One simulated phone call: an LLM plays the caller, another plays the bank agent."""
import json
import os
from pathlib import Path
from typing import Literal

import anthropic
import openai
from pydantic import BaseModel

# With LLM_API_KEY set, use Groq or Gemini (both speak the OpenAI API). Without it, use Claude.
KEY = os.getenv("LLM_API_KEY")
if not KEY:
    BASE_URL, MODEL = None, "claude-opus-5-6"
elif KEY.startswith("gsk_"):  # Groq keys look like this
    BASE_URL, MODEL = "https://api.groq.com/openai/v1", "openai/gpt-oss-120b"
else:
    BASE_URL, MODEL = "https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-3.5-flash-lite"
BASE_URL = os.getenv("LLM_BASE_URL") or BASE_URL
MODEL = os.getenv("LLM_MODEL") or MODEL

API_ERRORS = (anthropic.APIError, openai.APIError)
AUTH_ERRORS = (anthropic.AuthenticationError, openai.AuthenticationError)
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


def make_client():
    # Many retries because free tiers answer "slow down" often.
    if KEY:
        return openai.OpenAI(api_key=KEY, base_url=BASE_URL, max_retries=8)
    return anthropic.Anthropic(max_retries=5)


def ask_compatible(client, system: str, messages: list, output_format=None):
    """The same request as ask(), for Groq, Gemini or any OpenAI-compatible service."""
    extra = {}
    if output_format:
        system += f"\nAnswer only with JSON matching this schema: {json.dumps(output_format.model_json_schema())}"
        extra["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(
        model=MODEL,
        max_tokens=2000,
        messages=[{"role": "system", "content": system}, *messages],
        **extra,
    )
    choice = response.choices[0]
    if choice.finish_reason != "stop" or not choice.message.content:
        raise RuntimeError(f"no usable reply: {choice.finish_reason}")
    if output_format:
        return output_format.model_validate_json(choice.message.content)
    return choice.message.content


def ask(client, system: str, messages: list, effort: str, output_format=None):
    if hasattr(client, "chat"):
        return ask_compatible(client, system, messages, output_format)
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


def run_call(client, caller: dict, account: dict) -> list[dict]:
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
