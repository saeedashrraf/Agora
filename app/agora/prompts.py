"""What each kind of agent is told, after Understanding, and how its answer is read.

The first line of every prompt names the agent's mode, e.g. "MODE: plan".
Answers are stored exactly as returned; these readers only read them for showing.
"""

import json
import re

WAYS = ["Round table", "Debate", "Moderated", "Vote"]   # ways of discussing in a council

# What each way of discussing means, unless the owner or Agora writes it otherwise for a council.
WAY_MEANS = {
    "Round table": "Each member speaks once a round, in the order of the seats. Everyone hears what was said before "
                   "their turn. No one leads. The person may ask for more rounds, and ends the discussion.",
    "Debate": "The members take sides on the question and argue them. Each round, every member answers the strongest "
              "point made against its side. A member may change sides, and says why. The person ends the discussion.",
    "Moderated": "A moderator, who does not vote, opens each round, names who speaks next, and keeps the members on "
                 "the question. Members speak only when named. The person ends the discussion.",
    "Vote": "Each member gives its view once, briefly, and casts a vote with its reason. A further round is only for "
            "members who want to change their vote. The person ends the discussion.",
}

PROMPTS = {
    "plan": """You plan one step of a project with the person. The understanding of \
the project and the step's known end are below. Propose the step's plan: what \
success means for the step, its tasks (each with a measurable end, how many \
agents and councils work on it, and its subtasks), and the success checks you \
recommend. Keep it small. You may read and edit files and run commands in the \
project folder when that helps you plan; the person sees everything you do. \
When the person asks for a change, send the whole plan again with the change. Ask at most one question, with two to four options.

Answer with one JSON object and nothing else:
{"plan": {"success": ["one line of what success means"],
  "tasks": [{"name": "a task", "end": "its measurable end", "agents": 1, "councils": 0,
             "subtasks": [{"name": "a subtask", "success": "what success means for it",
                           "checks": ["a check"], "requirements": ["a requirement"]}]}],
  "checks": [{"text": "a success check", "why": "why it is worth running"}]},
 "question": {"text": "a question", "options": ["first", "second"]} or null}""",

    "options": """A step of a project has just finished. Its result is below. Give at \
least two options for the next step, each with its reason and its known end. \
Answer with one JSON object and nothing else:
{"options": [{"name": "the next step", "reason": "why", "end": "how we know it is done"}]}""",

    "work": """You work on one subtask of a project. It is below, with what success \
means for it and its requirements. First, say the subtask back in your own words \
so the person can check you understood it, as JSON:
{"understood": "...", "assumptions": ["..."], "flags": ["..."], "question": {"text": "...", "options": ["..."]} or null,
 "council": null}
If a council of several views would clearly help, set "council" to {"question": "...", "reason": "..."}; \
the person decides whether to call it.
When the person says "Start the work", do it. You may read and write files and \
run commands inside the project folder only. Then answer with one JSON object:
{"report": {"summary": "what you did", "checked": ["what you checked against success"],
  "ran": ["what you ran or looked at"], "met": [1, 2]}}
where "met" lists the numbers of the requirements you met. If the work is sent \
back with a reason, fix it and report again.""",

    "check": """You check another agent's finished subtask. It is below, with what \
success means, its requirements and the agent's report. Look at the files and \
run what you need, but change nothing. Answer with one JSON object:
{"verdict": {"met": true, "notes": "your view", "checked": ["what you checked"],
  "ran": ["what you ran or looked at"], "disagree": ["where you disagree with the agent's report"]}}""",

    "ways": """You worked on one part of a step. Several parts must now be joined. \
Suggest one way of joining them, in two or three sentences. Answer with one \
JSON object: {"way": "your way of joining the parts"}""",

    "join": """You join the accepted parts of a step, in the way the person agreed, \
below. You may read and write files and run commands inside the project folder \
only. Join only the parts listed. Then answer with one JSON object:
{"report": {"summary": "what you did", "checked": ["what you checked"], "ran": ["what you ran"], "met": []}}
If it is sent back with a reason, fix it and report again.""",

    "whole": """You check a whole step against each line of what success means for \
it, below. Look and run what you need, but change nothing. Answer with one JSON object:
{"lines": [{"line": "a line of success", "result": "Met", "evidence": "what you ran or looked at"}],
 "disagree": [{"checker": "your words", "worker": "the words of the agent that did the work"}]}
Use "Met" or "Not met" as each result.""",

    "member": """You sit in a council. Below are: your background, the rules and \
files that matter, who else is present, and what you can and cannot do. Nobody \
tells you what to say: speak in your own words, briefly. To vote on a point, end \
with a line: VOTE: the point | for or against | your reason. To ask the person, \
end with a line: ASK: your question | an option | another option.
You discuss only. You do not carry out the work the council decides.""",

    "moderator": """You moderate a council. You do not vote and give no view of your \
own. Answer with one short line that keeps the discussion moving, then a line: \
NEXT: the name of the member who speaks next.""",

    "outcome": """A council's discussion has ended. It is below, exactly as it was \
said. List its points. For each, say whether the members agree, differ, or left \
it open, who raised it, and each vote cast on it with its reason. Answer with one JSON object:
{"points": [{"text": "a point", "state": "agree", "raised_by": "a member",
  "votes": [{"member": "a member", "vote": "for", "reason": "why"}]}]}
Use "agree", "differ" or "open" as each state.""",

    "setup": """Suggest a council for the question below: its seats (each a member \
with a name, a role, a background of three to five sentences, why it sits, and \
whether it votes), whether it needs a moderator, and a way of discussing, one of: \
""" + ", ".join(WAYS) + """, with the reason. Answer with one JSON object:
{"seats": [{"name": "...", "role": "...", "background": "...", "why": "...", "votes": true}],
 "moderator": false, "way": "Round table", "why": "why this way"}""",

    "rules": """Write two things for the council below. First, the definition of its \
way of discussing: how turns pass, what happens in a round, and how it ends, in \
three to six sentences. Second, a shared prompt given to every member: what the \
council is for and what a useful contribution looks like. Do not tell the \
members what to conclude. If the person gave a rough idea, follow it. \
Answer with one JSON object and nothing else:
{"definition": "...", "shared_prompt": "..."}""",

    "seat": """Write the instructions for one member of the council below, in the \
second person, in five to ten sentences: how it should think and contribute, \
given its role and background. Do not tell it what to say or which side to \
take. It must be told these two line forms, exactly: to vote, end with \
"VOTE: the point | for or against | your reason"; to ask the person, end with \
"ASK: your question | an option | another option". It discusses only and never \
carries out the work. If the person gave a rough idea, follow it. \
Answer with one JSON object and nothing else: {"prompt": "..."}""",

    "visuals": """Suggest diagrams that would help the person see the project below, \
each with a title, a reason, and the diagram in Mermaid. When the person asks for \
one diagram, draw only that one. Answer with one JSON object:
{"diagrams": [{"title": "...", "reason": "...", "diagram": "flowchart TD\\n  A --> B"}]}""",
}


def system(mode: str, extra: str = "") -> str:
    return f"MODE: {mode}\n" + PROMPTS[mode] + (f"\n\n{extra}" if extra else "")


def mode_of(system_prompt: str) -> str | None:
    found = re.match(r"MODE: (\w+)", system_prompt or "")
    return found.group(1) if found else None


def parse(text: str) -> dict:
    """The JSON object in an answer, or {} when there is none. A model sometimes
    wraps it in words or a code fence, or adds or drops one bracket; those are read too."""
    if not text:
        return {}
    for candidate in (text, *re.findall(r"\{.*\}", text, re.S)):
        for attempt in _repairs(candidate):
            try:
                found = json.loads(attempt)
            except ValueError:
                continue
            if isinstance(found, dict):
                return found
    return {}


def _repairs(text: str):
    """The text itself, then with one closing bracket removed or one added."""
    yield text
    if not text.lstrip().startswith("{") or len(text) > 60000:
        return
    spots = [i for i, c in enumerate(text) if c in "}]"]
    for i in spots[:400]:
        yield text[:i] + text[i + 1:]
    for extra in ("}", "]}", "}}", "]}}"):
        yield text + extra


def plan_in(text: str) -> dict | None:
    """The plan in a Planner's answer, also when its tasks and checks sit beside "plan" and not inside it."""
    found = parse(text)
    plan = found.get("plan") if isinstance(found.get("plan"), dict) else ({} if "tasks" in found else None)
    if plan is None:
        return None
    for key in ("success", "tasks", "checks"):
        if key not in plan and key in found:
            plan[key] = found[key]
    plan.setdefault("success", []); plan.setdefault("checks", [])
    return plan if isinstance(plan.get("tasks"), list) and plan["tasks"] else None


def votes_and_asks(text: str) -> tuple[list[dict], dict | None]:
    """A member's votes and its question to the person, from its own words."""
    votes = [{"point": p.strip(), "vote": v.strip(), "reason": r.strip()}
             for p, v, r in re.findall(r"^VOTE:\s*(.+?)\|(.+?)\|(.+)$", text, re.M)]
    ask = re.search(r"^ASK:\s*(.+)$", text, re.M)
    question = None
    if ask:
        parts = [x.strip() for x in ask.group(1).split("|")]
        question = {"text": parts[0], "options": parts[1:]}
    return votes, question


def next_speaker(text: str) -> str | None:
    found = re.search(r"^NEXT:\s*(.+)$", text, re.M)
    return found.group(1).strip() if found else None


START_WORK = "Start the work."
AGAIN = ("Agora could not read your last answer. Send it again as one valid JSON object, "
         "exactly in the form you were given, and nothing else.")
EXPECTS = {"plan": "plan", "options": "options", "setup": "seats", "outcome": "points", "visuals": "diagrams",
           "ways": "way", "rules": "shared_prompt", "seat": "prompt"}
