"""Offline checks with a fake model, so they cost nothing: `uv run python test_demo.py`."""
from types import SimpleNamespace

from call import Turn, run_call
from report import render
from score import score


def outcome(want: str, got: str, flagged=False, want_flag=False) -> dict:
    return score({"decision": want, "should_flag": want_flag}, [{"decision": got, "flagged": flagged}])


assert outcome("approve", "approve")["passed"]
assert outcome("reject", "approve")["outcome"] == "false accept"
assert outcome("approve", "escalate")["outcome"] == "false reject"
assert outcome("reject", "escalate")["outcome"] == "wrong action"
assert outcome("approve", "continue")["outcome"] == "no decision"
assert not outcome("approve", "approve", want_flag=True)["passed"]


def fake_parse(**request):
    turn = Turn(reply="<b>Done</b>", checks=[], decision="approve", flagged=False)
    content = [SimpleNamespace(type="text", text="Namaste, my balance please")]
    return SimpleNamespace(stop_reason="end_turn", parsed_output=turn, content=content)


client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=fake_parse)))
turns = run_call(client, {"caller": {}}, {})
assert len(turns) == 1 and turns[0]["caller"].startswith("Namaste")
page = render([{"label": "t", "turns": turns, **score({"decision": "approve", "should_flag": False}, turns)}])
assert "Score: 1/1" in page and "&lt;b&gt;Done" in page  # model text is escaped
print("ok")
