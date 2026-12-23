"""Run the test calls.

python main.py                 every caller once
python main.py --runs 5        every caller 5 times
python main.py c03 c06         only these callers
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import anthropic

from call import MODEL, run_call
from report import render
from score import score

HERE = Path(__file__).parent


def one_run(client: anthropic.Anthropic, caller: dict, account: dict, run: int) -> dict:
    result = {"id": caller["id"], "label": caller["label"], "run": run, "model": MODEL}
    try:
        turns = run_call(client, caller, account)
    except anthropic.AuthenticationError:
        raise
    except (anthropic.APIError, RuntimeError, ValueError) as error:
        # One failed call shouldn't lose the whole (paid) run. Errors aren't counted as agent failures.
        return result | {"turns": [], "error": str(error)}
    return result | {"turns": turns} | score(caller["correct_answer"], account, turns)


def main() -> None:
    parser = argparse.ArgumentParser(description="Test the bank agent with simulated callers.")
    parser.add_argument("ids", nargs="*", help="caller ids, e.g. c03 (default: all)")
    parser.add_argument("--runs", type=int, default=1, help="times to run each caller")
    args = parser.parse_args()

    data = json.loads((HERE / "data.json").read_text())
    callers = [c for c in data["callers"] if not args.ids or c["id"] in args.ids]
    if not callers or args.runs < 1:
        parser.error("no matching caller, or --runs below 1")

    client = anthropic.Anthropic(max_retries=5)
    results = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [
            pool.submit(one_run, client, c, data["accounts"][c["account"]], run)
            for c in callers
            for run in range(1, args.runs + 1)
        ]
        for job in as_completed(jobs):
            r = job.result()
            results.append(r)
            results.sort(key=lambda r: (r["id"], r["run"]))
            (HERE / "results.json").write_text(json.dumps(results, indent=1))
            (HERE / "report.html").write_text(render(results))
            verdict = r.get("error") or ("pass" if r["passed"] else r["notes"])
            print(f"{r['id']} run {r['run']}: {verdict}")
    print("\nOpen report.html")


if __name__ == "__main__":
    main()
