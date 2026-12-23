### List of what should be done by this code

## SIMPLE OVERVIEW

- Should mimic Bluejay's workflow as a tester for AI voice models.
- Sequence of "callers" maybe 10-12, that will be speaking in a Nepali accent to access their bank account, make changes, inquire.
- There should be an LLM running to receive these "calls" and determine if those requests should be approved or rejected.
- LLMS will go through some set of rules or checklist to see if this request should be accepted or not.
- If LLM sees a user to be who they say they are and accepts, it will be recorded. THEN cross checked with the database to see if the LLM was right.

  - This then will be scored on the LLM, and added as notes

- Should be text inputs in the beginning then we can move to voice
- Each caller has some fixed profile
- The checklist rules can be discussed further
- Rejections are also scored, both false positives, correct, incoretc, etc.
- I want to see a webpage that logs each call and goes deep to the exact point it makes the decisions with an overview score, etc
- This is a job application demo so i can stand out for Bluejay
- APIs should all be free, i have claude api to use.

## Example

- Person calls to ask about a x rupees transfer to someone in Nepal.
- AI asks for confirmation pin.
- Pin is incorrect twice before getting correct.
- AI Flags by going through checklist
- RECORDED then checks if it correctly flags or messes up.
- Included in score and creates some form of notes

## Decisions

- Python.
- The checklist is in checklist.md.
- Callers have fixed scripts; an LLM improvises the words.
