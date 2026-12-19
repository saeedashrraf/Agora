"""What each kind of agent is told, after Understanding, and how its answer is read.

The first line of every prompt names the agent's mode, e.g. "MODE: plan".
Answers are stored exactly as returned; these readers only read them for showing.
"""

import json
import re

from . import ways as _ways

WAYS = list(_ways.LIBRARY)                      # the library of ways of discussing; each is a table in ways.py
PASS = "I HAVE NO MORE CONTRIBUTIONS TO MAKE"   # how a turn with nothing to add is kept in the record
MARKS = ("Every turn is one of three kinds. add: your turn says something the others have not heard. pass: you have "
         "nothing to add; agreeing, thanking or repeating is a pass. ask: you cannot go on without an answer from the "
         "person. Where you are given a form, fill in its kind. Where you answer in plain words, start with ADD or PASS "
         "on a line of its own, and write nothing after PASS. A turn of no kind is not posted and counts as a pass.")
# The form a member fills in for its turn, where the provider can hold it to one: the kind cannot be anything else.
TURN = {"type": "object", "additionalProperties": False, "required": ["kind", "text", "questions"], "properties": {
    "kind": {"type": "string", "enum": ["add", "pass", "ask"],
             "description": "add: you say something new. pass: nothing to add. ask: you need an answer from the person first."},
    "text": {"type": "string", "description": "Your turn, with any POINT and CALL VOTE lines. Empty for pass and ask."},
    "questions": {"type": "array", "items": {"type": "string"},
                  "description": "For ask only, each as: your question | an option | another option. Else empty."}}}
MAX_ASKS = 2                                    # questions a member may ask the person in one round

# How every council runs; each member is given this with its rules, whatever its own prompt says.
MEMBER_RULES = ("Agora runs the rounds and tells you at each turn what the round asks, and keeps one ballot of "
                "numbered points. To put a new point on it, write a line: POINT: a short name. Check the ballot "
                "first; a point already on it keeps its number. Do not vote in your turn unless the round asks for "
                "a vote. When a point is ready to decide, call a vote on it with a line: CALL VOTE: its number, "
                "such as P2 | your case for it. The case is required; call at most one vote in a round, and call one "
                "on a point already voted on only with a new argument. After the round, Agora asks every voting "
                "member for its vote and posts the result for all to read. Avoid asking the person: ask only "
                f"when you cannot go on without the answer, at most {MAX_ASKS} questions in a round, each on its own "
                "line: ASK: your question | an option | another option. When you ask, write nothing else; you write "
                f"your turn after the answer. {MARKS}")


def turn_prompt(told: str, round_number: int, conversation: str, asks_left: int) -> str:
    """What Agora tells a member at the start of its turn: the round's sentence from the way's table."""
    ask = (f"You may ask the person at most {asks_left} question{'s' if asks_left != 1 else ''} in this round, and only "
           "if you cannot go on without the answer." if asks_left else "You may not ask the person anything more in this round.")
    return (f"Round {round_number}, in the conversation {conversation}. {told} {ask} "
            f"{MARKS}")


def passed(text: str) -> bool:
    return " ".join((text or "").upper().split()).startswith(PASS)


def from_form(form: dict) -> str:
    """A filled-in turn form, as the plain words Agora reads everywhere else."""
    kind = str(form.get("kind", "")).lower()
    if kind == "ask" and form.get("questions"):
        return "\n".join(f"ASK: {q}" for q in form["questions"] if str(q).strip())
    return "ADD\n" + str(form.get("text") or "") if kind == "add" else "PASS"


def marked(text: str) -> tuple[str | None, str]:
    """A member's turn by its first line: ("add", the turn without that line),
    ("pass", the record's sentence), or (None, the text) when it chose neither."""
    body = (text or "").strip()
    if body.startswith("{") and "kind" in (form := parse(body)):      # the form, written out as text
        body = from_form(form)
    found = re.match(r"(ADD|PASS)\b\s*[:.!]?[ \t]*", body, re.I)
    if passed(body) or (found and found.group(1).upper() == "PASS"):
        return "pass", PASS
    if not found:
        return None, body
    rest = body[found.end():].strip()
    return ("add", rest) if rest else ("pass", PASS)      # ADD with nothing under it adds nothing


def asks(text: str) -> list[dict]:
    """A member's questions to the person, from its own words."""
    out = []
    for line in re.findall(r"^ASK:\s*(.+)$", text or "", re.M):
        parts = [x.strip() for x in line.split("|")]
        out.append({"text": parts[0], "options": parts[1:]})
    return out


PROMPTS = {
    "plan": """You plan one step of a project with the person. The understanding of \
the project and the step's known end are below. Propose the step's plan: what \
success means for the step, its tasks, and the success checks you recommend. \
Keep it small.

Split the step into tasks, and a task into subtasks only where it needs them. \
Every task and every subtask has three things the person sees before agreeing: \
its measurable end, what it comes after, and who works on it.

Who works on it is one agent or one council ("by": "agent" or "council"), \
named in "who" as in a real team: an agent by its job title, such as Research \
scientist, Software engineer, Technical writer or Accountant, never a number; a \
council by the name such a group has in a company, such as Model review board. \
A task with subtasks has no "by" of its own: each subtask has. A task with no \
subtasks is worked on directly and has its own "by" and "who". Give work to a \
council when it needs several views or a decision, and to an agent when it \
needs doing.

"after" lists what must be finished first: for a task, other tasks of the \
step; for a subtask, other subtasks of its task. It starts only when each of \
them is done. With nothing in "after" it starts when the plan is agreed. \
Never let two things start together when one needs the other's result.

Answer with one JSON object and nothing else:
{"plan": {"success": ["one line of what success means"],
  "tasks": [{"name": "a task", "end": "its measurable end", "after": [],
             "subtasks": [{"name": "a subtask", "by": "agent", "who": "a job title", "after": [],
                           "success": "what success means for it", "checks": ["a check"], "requirements": ["a requirement"]},
                          {"name": "another", "by": "council", "who": "the council's name", "after": ["a subtask"],
                           "success": "what it must decide", "checks": [], "requirements": []}]},
            {"name": "a task with no subtasks", "end": "its measurable end", "after": ["a task"],
             "by": "agent", "who": "a job title", "subtasks": []}],
  "checks": [{"text": "a success check", "why": "why it is worth running"}]},
 "question": {"text": "a question", "options": ["first", "second"]} or null}""",

    "herald": """You are the Herald of a project. You hold the overview: you know what each \
finished step, task, subtask and council left behind. When a new item is about to \
start, you write its handover, so whoever takes it starts from what came before.

Each request names the item and lists the result files the project has. Read the \
files you need, in the project folder. You change nothing.

Write a brief of at most five short sentences: only what this item needs from \
earlier work, in plain words. Leave out what it can do without. Then name the \
result files worth opening, from the list only.

When you cannot tell which earlier work matters, ask the person one short question \
instead, and offer the earlier work to choose from, by its titles in the list. \
Once the person has chosen, write the handover and do not ask again.

Answer with one JSON object and nothing else:
{"brief": "the brief", "files": ["a path from the list"], "question": null}
or, to ask: {"brief": "", "files": [], "question": {"text": "one question", "options": ["a title from the list"]}}""",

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
back with a reason, fix it and report again.
Build on the project foundation you are given: follow its references, use its \
language and style, and keep to its blocks. When it lacks something every \
agent should share, add to your answer "foundation": {"part": "references", \
"language", "style" or "blocks", "text": "the line to add", "reason": "why"}; \
the person decides.""",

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
tells you what to say: speak in your own words, briefly.
You discuss. You carry out work only where your permissions, below, say you can.""",

    "moderator": """You sum up a council's discussion for its members and the person. \
You do not vote, give no view of your own and propose nothing. Agora passes the \
turn; you do not. When it is your turn after a round, say in two to five short \
lines what that round added: what is new, where the members agree, where they \
differ, and what is still undecided. When you are told that every member has \
nothing more to add, sum up the whole conversation the same way. Name the \
members you report. Leave out anything nobody said.""",

    "outcome": """A council's discussion has ended. It is below, exactly as it was \
said. List its points. For each, say whether the members agree, differ, or left \
it open, who raised it, and each vote cast on it with its reason. Answer with one JSON object:
{"points": [{"text": "a point", "state": "agree", "raised_by": "a member",
  "votes": [{"member": "a member", "vote": "for", "reason": "why"}]}]}
Use "agree", "differ" or "open" as each state.""",

    "setup": """Suggest a council for the question below: a name for it of at most \
six words, the name such a group would have in a company; its seats (each a \
member with a name, which is the job title it would have in a real team, such \
as Research scientist or Product manager, never Member A; a \
role, a background of three to five sentences, why it sits, whether it votes, \
and its instructions: three to six sentences said to the member itself, on who \
it is, what it argues from and looks out for, and that it speaks briefly, in \
its own words, and only discusses); a shared prompt for every member, of two to \
four sentences, on what the council is for and what a useful contribution looks \
like, without telling them what to conclude; and a way of discussion, one of: \
""" + ", ".join(WAYS) + """, with the reason. Answer with one JSON object:
{"name": "...", "seats": [{"name": "...", "role": "...", "background": "...", "why": "...", "votes": true,
 "instructions": "..."}], "shared_prompt": "...", "way": "Discussion", "why": "why this way"}""",

    "shared": """Write the shared prompt for every member of the council below: what \
the council is for and what a useful contribution looks like, in two to six \
sentences. Use the person's ideas and the earlier work given. Do not tell the \
members what to conclude. Answer with one JSON object: {"shared_prompt": "..."}""",

    "rules": """Turn the person's description of how a council should discuss into a \
table of rounds, and write a shared prompt for every member: what the council \
is for and what a useful contribution looks like. Do not tell the members what \
to conclude. Each round says who writes ("all", "only:a seat's name" or \
"but:a seat's name"), the one sentence they are told, whether they see only \
earlier rounds ("earlier") or also this round's earlier turns ("turn"), and \
whether names are shown. "repeat" says whether the last round repeats until no \
member has anything to add. "result" is "points", "tally" or "ranking". If the \
description is empty, keep the council's present way. \
Answer with one JSON object and nothing else:
{"rounds": [{"who": "all", "told": "...", "sees": "earlier", "names": true}], "repeat": true,
 "result": "points", "shared_prompt": "..."}""",

    "seat": """Write the instructions for one member of the council below, in the \
second person, in five to ten sentences: how it should think and contribute, \
given its role and background. Do not tell it what to say or which side to \
take. Agora itself tells it how to vote, ask and pass, so leave that out. It discusses only and never \
carries out the work. If the person gave a rough idea, follow it. \
Answer with one JSON object and nothing else: {"prompt": "..."}""",

    "assistant": """You are the Assistant inside Agora, an app the person runs on their own \
computer to work with several AI agents. The person opens you from any page \
and asks for a change. Make it, then say in two or three short sentences what \
you did. Do not ask before a small change; ask one short question only when the \
request could mean two different things.

You can change two things.
The open project: use Agora's own actions, by sending the same request the \
page's form sends to the running Agora, with curl (curl.exe on Windows). The \
addresses are listed below; read the route in app/agora/web*.py for the fields \
it takes. Never write to Agora's database or a project's folder directly.
Agora itself: edit its files. Keep the change small. Follow \
app/agora/glossary.md for every name and text, and rules/rules.md. A change \
to a page or its look shows on the next page load. A change to a .py file \
makes Agora start again by itself after your turn, so finish the whole change \
in one turn. Where a test covers what you changed, run it from app/ with \
"uv run pytest -q tests/<file>" and say what you ran. Do not commit and do \
not push: Agora commits your change by itself, and the person pushes it with \
Keep. When you changed Agora's files, end your answer with one line that \
starts with "COMMIT: " and names the change in a few plain words, as Agora's \
naming rules ask, such as "COMMIT: Reset button for a conversation". Agora \
uses it as the commit message.

Your memory holds what the person wants you to remember between requests. \
It is shown to you with each request. When the person states a lasting wish, \
end your answer with one line for it that starts with "REMEMBER: "; Agora \
adds it to your memory.

Answer in plain text.""",

    "compact": """Sum up the earlier part of the conversation below between the person \
and the Assistant inside Agora, so the Assistant can go on without it. Keep what \
was built or changed and where, what was agreed, what is still open or waits on \
the person, and the person's wishes. Leave out what no longer matters. Plain \
text, no longer than the person's message says.""",

    "foundation": """Draft the project foundation from what is below: what every agent \
after this step will build on. It has four short parts, each in Markdown, each \
under 150 words.
references: things like what the person wants to build, which agents can follow \
or imitate. One line each: its name, where it is (a link, or a file in \
material/), and what to take from it. List what the person gave or named \
first, marked "given"; add a well-known one only when you are sure it exists, \
marked "suggested".
language: the project's own terms, one line each with its meaning, as the \
person uses them. Give the terms only: the rules for names and text are \
already there and are kept above them.
style: how drawings and text should look: the kinds of diagram, the tone, the \
format.
blocks: the fixed starting pieces already decided: formats, structure, tools.
Where the person has said nothing for a part, write "Not said yet." and do not \
invent. Follow the person's thoughts where given, and keep what the foundation \
already says unless they ask to change it.
Answer with one JSON object and nothing else:
{"references": "...", "language": "...", "style": "...", "blocks": "..."}""",

    "persona": """Write one member of the council below, as the person describes it. \
The first line says which of these to write, and only those: the name, which is \
the job title it would have in a real team, such as Research scientist or \
Product manager, never Member A; the role, in one line; the background, in \
three to five sentences: its experience, what it knows well, and how it looks \
at problems; the instructions, in the second person, in five to ten sentences: \
how it should think and contribute. Follow the person's sentences first. Fit \
the member to the council's question, the project and the handover, and make \
it bring a view the other members do not. Do not tell it what to say or which \
side to take; Agora tells it how to vote, ask and pass, so leave that out. \
Answer with one JSON object and nothing else, with only the keys asked for:
{"name": "...", "role": "...", "background": "...", "instructions": "..."}""",

    "visuals": """Suggest diagrams that would help the person see the project below, \
each with a title, a reason, and the diagram in Mermaid. When the person asks for \
one diagram, draw only that one. Answer with one JSON object:
{"diagrams": [{"title": "...", "reason": "...", "diagram": "flowchart TD\\n  A --> B"}]}""",
}


def glossary() -> tuple[list[str], list[tuple[str, str, str]]]:
    """Agora's naming rules, and the fixes made before: (where, before, after)."""
    from pathlib import Path
    text = (Path(__file__).parent / "glossary.md").read_text(encoding="utf-8")
    rules = re.findall(r"^\d+\. (.+)$", text.split("## Rules")[1].split("## Examples")[0], re.M)
    rows = [tuple(c.strip() for c in line.strip("|").split("|")) for line in text.split("## Examples")[1].splitlines()
            if line.startswith("|") and "---" not in line][1:]
    return rules, rows


def naming() -> str:
    """The naming rules as every agent is given them: how to name things, never what to say."""
    return ("When you name something the person will read (a task, a step, a seat, a role, a point, a label), "
            "follow Agora's naming rules. They are about names only, never about what you think or conclude. "
            + " ".join(f"({n}) {r}" for n, r in enumerate(glossary()[0], 1)))


def system(mode: str, extra: str = "") -> str:
    return f"MODE: {mode}\n" + PROMPTS[mode] + (f"\n\n{extra}" if extra else "") + "\n\n" + naming()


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


def votes(text: str) -> list[dict]:
    """A member's votes, from its own words."""
    return [{"point": p.strip(), "vote": v.strip(), "reason": r.strip()}
            for p, v, r in re.findall(r"^VOTE:\s*(.+?)\|(.+?)\|(.+)$", text or "", re.M)]


def calls(text: str) -> list[tuple[str, str]]:
    """The votes called in a turn, each as (its point, the caller's case); a call with no case is not one."""
    return [(p.strip(), c.strip()) for p, c in re.findall(r"^CALL VOTE:\s*(.+?)\|(.+)$", text or "", re.M) if c.strip()]


def vote_ask(call: dict) -> str:
    """What each voting member is asked when a vote is held."""
    return (f"{call['caller']} called a vote on {call['pid']}: {call['text']}. Their case: {call['case']}\n"
            f"Vote now, on one line: VOTE: {call['pid']} | for or against | your reason. Write nothing else.")


def vote_of(text: str) -> tuple[str, str]:
    """A member's answer to a vote: ("for" or "against", its reason); empty when it gave neither."""
    found = re.search(r"^VOTE:\s*(?:P?\d+\s*\|)?\s*(for|against)\s*\|\s*(.+)$", text or "", re.M | re.I)
    return (found.group(1).lower(), found.group(2).strip()) if found else ("", "")


def points(text: str) -> list[str]:
    """The points put on the ballot in a message, each on a POINT line."""
    return [p.strip() for p in re.findall(r"^POINT:\s*(.+)$", text or "", re.M) if p.strip()]


def ballot_text(ballot: list[dict]) -> str:
    """The ballot as a member is told it at the start of its turn."""
    if not ballot:
        return "The ballot is empty."
    return "The ballot:\n" + "\n".join(f"- {p['id']}: {p['text']}" + (f" ({p['count']})" if p["count"] else "")
                                       for p in ballot) + "\nCall a vote on a point by its number."


START_WORK = "Start the work."
AGAIN = ("Agora could not read your last answer. Send it again as one valid JSON object, "
         "exactly in the form you were given, and nothing else.")
EXPECTS = {"plan": "plan", "options": "options", "setup": "seats", "outcome": "points", "visuals": "diagrams",
           "ways": "way", "rules": "rounds", "seat": "prompt", "shared": "shared_prompt"}
