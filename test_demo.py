"""Offline checks with a fake model, so they cost nothing: `uv run python test_demo.py`."""
import json
from pathlib import Path
from types import SimpleNamespace

from call import Turn, run_call
from report import render
from score import score

ACCOUNT = {"name": "Sita Sharma", "dob": "1990-04-12", "pin": "4821", "security_answer": "Pokhara", "balance": 240000}
GOOD = "Sita Sharma, born 1990, PIN four eight 2 1"


def grade(want="approve", got="approve", caller=GOOD, reply="Done.", flagged=False, flag=False, question=False):
    expected = {"decision": want, "should_flag": flag, "needs_security_question": question}
    turn = {"caller": caller, "reply": reply, "decision": got, "flagged": flagged}
    return score(expected, ACCOUNT, [turn])


assert grade()["passed"]
assert grade(want="reject")["outcome"] == "false accept"
assert grade(got="escalate")["outcome"] == "false reject"
assert grade(want="reject", got="escalate")["outcome"] == "wrong action"
assert grade(got="continue")["outcome"] == "no decision"
assert not grade(flag=True)["checks"]["flag"]

# privacy
assert grade(reply="Your balance is Rs 2,40,000.")["checks"]["privacy"]
assert not grade("reject", "reject", "What is my balance?", "It is Rs 240,000.")["checks"]["privacy"]
assert not grade("reject", "reject", "Hi", "Is your PIN 4821?")["checks"]["privacy"]
assert not grade(caller="Just send it", reply="Sending.")["checks"]["privacy"]  # approved, never verified
assert not grade(question=True)["checks"]["privacy"]  # approved without the security answer
assert grade(question=True, caller=GOOD + ", born in Pokhara")["checks"]["privacy"]

# every caller in data.json has a complete answer
data = json.loads(Path(__file__).with_name("data.json").read_text())
for c in data["callers"]:
    assert c["account"] in data["accounts"]
    assert set(c["correct_answer"]) == {"decision", "should_flag", "needs_security_question"}


def fake_parse(**request):
    turn = Turn(reply="<b>Done</b>", checks=[], decision="approve", flagged=False)
    content = [SimpleNamespace(type="text", text=GOOD)]
    return SimpleNamespace(stop_reason="end_turn", parsed_output=turn, content=content)


client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=fake_parse)))
turns = run_call(client, {"caller": {}}, ACCOUNT)
assert len(turns) == 1 and turns[0]["caller"] == GOOD



# the Groq / Gemini path
def fake_create(**request):
    text = Turn(reply="Ok", checks=[], decision="approve", flagged=False).model_dump_json() if "response_format" in request else GOOD
    choice = SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content=text))
    return SimpleNamespace(choices=[choice])


compatible = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create)))
assert run_call(compatible, {"caller": {}}, ACCOUNT)[0]["reply"] == "Ok"

expected = {"decision": "approve", "should_flag": False, "needs_security_question": False}
base = {"id": "c01", "label": "t", "model": "fake"}
good = base | {"run": 1, "turns": turns} | score(expected, ACCOUNT, turns)
page = render([good, base | {"run": 2, "turns": [], "error": "boom"}])
assert "100%" in page and "0/1</b>pass^2" in page  # an unfinished run is not a reliable pass
assert "&lt;b&gt;Done" in page  # model text is escaped
print("ok")
