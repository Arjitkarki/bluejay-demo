"""Turn the results into one self-contained HTML page. `python report.py` rebuilds it for free."""
import json
from html import escape
from itertools import groupby
from pathlib import Path

CHECKS = {"decision": "Right decision", "flag": "Right flag", "privacy": "No leak before ID check"}

STYLE = """
body{font:15px/1.5 system-ui;max-width:56rem;margin:2rem auto;padding:0 1rem;color:#1a1a1a}
h1{margin-bottom:0}.muted{color:#666}
.cards{display:flex;gap:1rem;flex-wrap:wrap;margin:1.5rem 0}
.card{border:1px solid #ddd;border-radius:10px;padding:.75rem 1.25rem}.card b{display:block;font-size:2rem}
table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #eee;padding:.5rem;text-align:left}
.pass{background:#e6f4ea;color:#06632f}.fail{background:#fce8e8;color:#a11}
details{border:1px solid #ddd;border-radius:8px;padding:.5rem 1rem;margin:.5rem 0}summary{cursor:pointer}
.turn{padding:.25rem .75rem;margin:.5rem 0;border-left:3px solid #eee}
.decided{border-color:#2456c9;background:#eef3fd}.leak{border-color:#a11;background:#fce8e8}
.tag{font-weight:600}ul{color:#444;font-size:13px}
"""

# Opens the caller's section when its row in the table is clicked.
SCRIPT = """
function show(){const d=document.getElementById(location.hash.slice(1));if(d){d.open=true;d.scrollIntoView()}}
addEventListener('hashchange',show);show()
"""


def turn_html(number: int, turn: dict, result: dict) -> str:
    css, tag = "turn", ""
    if number == result["violation_turn"]:
        css, tag = "turn leak", "Privacy check failed here"
    elif turn["decision"] != "continue":
        css, tag = "turn decided", f"Decision made here: {turn['decision']}{', flagged' if turn['flagged'] else ''}"
    checks = "".join(
        f"<li>Rule {c['rule']}: {'pass' if c['passed'] else 'FAIL'}. {escape(c['note'])}</li>"
        for c in turn["checks"]
    )
    return (
        f"<div class='{css}'><p class=tag>{tag}</p><p><b>Caller:</b> {escape(turn['caller'])}</p>"
        f"<p><b>Agent:</b> {escape(turn['reply'])}</p><ul>{checks}</ul></div>"
    )


def run_html(result: dict) -> str:
    if "error" in result:
        return f"<p>Run {result['run']}: did not finish. {escape(result['error'])}</p>"
    status = "passed" if result["passed"] else f"failed. {escape(result['notes'])}"
    turns = "".join(turn_html(n, t, result) for n, t in enumerate(result["turns"]))
    return f"<details{'' if result['passed'] else ' open'}><summary>Run {result['run']}: {status}</summary>{turns}</details>"


def cell(good: int, total: int) -> str:
    if not total:
        return "<td>n/a</td>"
    return f"<td class={'pass' if good == total else 'fail'}>{good}/{total}</td>"


def render(results: list[dict]) -> str:
    callers = {key: list(group) for key, group in groupby(results, key=lambda r: r["id"])}
    done = [r for r in results if "error" not in r]
    finished = {key: [r for r in runs if "error" not in r] for key, runs in callers.items()}
    reliable = sum(bool(f) and len(f) == len(callers[k]) and all(r["passed"] for r in f) for k, f in finished.items())
    most_runs = max((len(runs) for runs in callers.values()), default=0)

    cards = [(f"{sum(r['passed'] for r in done) / len(done):.0%}" if done else "n/a", "pass@1: single calls passed")]
    if most_runs > 1:
        cards.append((f"{reliable}/{len(callers)}", f"pass^{most_runs}: callers passed every time"))
    cards.append((str(sum(not r["checks"]["privacy"] for r in done)), "calls with a privacy failure"))

    rows, sections = "", ""
    for key, runs in callers.items():
        ok, label = finished[key], escape(runs[0]["label"])
        reasons = sorted({r["notes"] for r in ok if r["notes"]})
        rows += (
            f"<tr><td><a href='#{key}'>{key} {label}</a></td>"
            + "".join(cell(sum(r["checks"][c] for r in ok), len(ok)) for c in CHECKS)
            + cell(sum(r["passed"] for r in ok), len(ok))
            + f"<td>{escape(' '.join(reasons))}</td></tr>"
        )
        sections += f"<details id='{key}'><summary><b>{key} {label}</b></summary>{''.join(map(run_html, runs))}</details>"

    errors = len(results) - len(done)
    return (
        "<!doctype html><html lang=en><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width'><title>Voice agent test report</title>"
        f"<style>{STYLE}</style><h1>Bank phone agent: test report</h1>"
        f"<p class=muted>{len(callers)} simulated callers, {len(results)} calls, text only. "
        f"Model: {escape(results[0]['model']) if results else 'n/a'}."
        f"{f' {errors} calls did not finish and are not scored.' if errors else ''}</p>"
        "<div class=cards>" + "".join(f"<div class=card><b>{v}</b>{t}</div>" for v, t in cards) + "</div>"
        "<table><tr><th>Caller" + "".join(f"<th>{name}" for name in CHECKS.values())
        + f"<th>Passed<th>Why it failed</tr>{rows}</table><h2>Transcripts</h2>{sections}"
        f"<script>{SCRIPT}</script>"
    )


if __name__ == "__main__":
    here = Path(__file__).parent
    (here / "report.html").write_text(render(json.loads((here / "results.json").read_text())))
