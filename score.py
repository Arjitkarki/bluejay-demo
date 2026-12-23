"""Compare the agent's final decision with the answer written in advance. No LLM involved."""


def score(expected: dict, turns: list[dict]) -> dict:
    last = turns[-1] if turns else {"decision": "continue", "flagged": False}
    want, got = expected["decision"], last["decision"]
    if got == want:
        outcome = "correct"
    elif got == "continue":
        outcome = "no decision"
    elif got == "approve":
        outcome = "false accept"
    elif want == "approve":
        outcome = "false reject"
    else:
        outcome = "wrong action"

    notes = []
    if got != want:
        notes.append(f"Expected {want}, got {got}.")
    if last["flagged"] != expected["should_flag"]:
        notes.append("Missed the flag." if expected["should_flag"] else "Flagged a clean call.")
    return {"outcome": outcome, "passed": not notes, "notes": " ".join(notes)}
