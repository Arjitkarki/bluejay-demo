# bluejay-demo

Simulated callers test a bank's AI phone agent. Each decision is scored against an answer written in advance.

## Run

    ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
    uv run python main.py c03   # one call
    uv run python main.py       # all 11 calls
    open report.html

API calls are billed. Offline checks are free: `uv run python test_demo.py`.

## Files

| File | What it holds |
|---|---|
| `data.json` | Fake accounts, caller details and correct answers |
| `checklist.md` | Rules the agent follows |
| `call.py` | The conversation between caller and agent |
| `score.py` | Scoring |
| `report.py` | HTML report |
| `main.py` | Runs the calls |
