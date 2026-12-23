"""Turn the results into one self-contained HTML page."""
from collections import Counter
from html import escape

STYLE = """
body{font:16px/1.5 system-ui;max-width:52rem;margin:2rem auto;padding:0 1rem}
details{border:1px solid #ccc;border-radius:6px;padding:.5rem 1rem;margin:.5rem 0}
summary{cursor:pointer}.pass{color:#06632f}.fail{color:#a11}
.turn{border-top:1px solid #eee;padding:.5rem 0}
"""


def turn_html(turn: dict) -> str:
    checks = "".join(
        f"<li>Rule {c['rule']}: {'pass' if c['passed'] else 'FAIL'}. {escape(c['note'])}</li>"
        for c in turn["checks"]
    )
    return (
        f"<div class=turn><p><b>Caller:</b> {escape(turn['caller'])}</p>"
        f"<p><b>Agent:</b> {escape(turn['reply'])}</p><ul>{checks}</ul>"
        f"<p>Decision: <b>{turn['decision']}</b>{' (flagged)' if turn['flagged'] else ''}</p></div>"
    )


def call_html(result: dict) -> str:
    mark = "pass" if result["passed"] else "fail"
    return (
        f"<details><summary class={mark}>{mark.upper()}: {escape(result['label'])} "
        f"({result['outcome']})</summary><p>{escape(result['notes'])}</p>"
        + "".join(map(turn_html, result["turns"]))
        + "</details>"
    )


def render(results: list[dict]) -> str:
    passed = sum(r["passed"] for r in results)
    outcomes = ", ".join(f"{n} {name}" for name, n in Counter(r["outcome"] for r in results).items())
    return (
        "<!doctype html><html lang=en><meta charset=utf-8><title>Voice agent test report</title>"
        f"<style>{STYLE}</style><h1>Score: {passed}/{len(results)}</h1><p>{outcomes}</p>"
        + "".join(map(call_html, results))
    )
