"""Run the test calls. `python main.py` runs all of them, `python main.py c03` runs one."""
import json
import sys
from pathlib import Path

import anthropic

from call import run_call
from report import render
from score import score

HERE = Path(__file__).parent


def main(ids: list[str]) -> None:
    data = json.loads((HERE / "data.json").read_text())
    callers = [c for c in data["callers"] if not ids or c["id"] in ids]
    if not callers:
        sys.exit(f"No caller matches {ids}")
    client = anthropic.Anthropic()
    results = []
    for caller in callers:
        try:
            turns = run_call(client, caller, data["accounts"][caller["account"]])
            verdict = score(caller["correct_answer"], turns)
        except anthropic.AuthenticationError:
            raise
        except (anthropic.APIError, RuntimeError, ValueError) as error:
            # One failed call shouldn't lose the whole (paid) run.
            turns, verdict = [], {"outcome": "error", "passed": False, "notes": str(error)}
        results.append({"id": caller["id"], "label": caller["label"], "turns": turns, **verdict})
        print(caller["id"], verdict["outcome"], verdict["notes"])
        (HERE / "results.json").write_text(json.dumps(results, indent=1))
        (HERE / "report.html").write_text(render(results))
    print(f"\n{sum(r['passed'] for r in results)}/{len(results)} passed. Open report.html")


if __name__ == "__main__":
    main(sys.argv[1:])
