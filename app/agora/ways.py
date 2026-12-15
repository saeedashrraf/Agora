"""Ways of discussing: each is a small table that Agora's code runs.

A way has one row per round (who writes, what they are told, whether they see
this round's earlier turns, whether names are shown), says whether its last
row repeats until no member has anything to add, and what the result is. No
model decides who speaks, what a member sees, or when the rounds stop.
"""

import json

from .db import connect

SEES = {"earlier": "at the same time, without seeing each other's turns of that round",
        "turn": "one after the other, each seeing the turns before it"}
RESULTS = {"points": "The result is a list of points.", "tally": "The result is the count of the votes.",
           "ranking": "The result is a ranking of the options."}


def _row(told: str, who: str = "all", sees: str = "earlier", names: bool = True) -> dict:
    return {"who": who, "told": told, "sees": sees, "names": names}


def _way(about: str, when: str, rows: list[dict], repeat: bool = True, result: str = "points", seats: list[dict] = ()) -> dict:
    return {"about": about, "when": when, "rounds": rows, "repeat": repeat, "result": result, "seats": list(seats), "tag": "built in"}


LIBRARY = {
    "Discussion": _way("Everyone says what they think, then answers the others.", "Use it when you want to hear everyone out.",
                            [_row("What do you think, and why?"), _row("What did the others get right, and what did they miss?")]),
    "Debate": _way("Members pick a side and argue it.", "Use it when there are two clear sides.",
                   [_row("Which side are you on? Make your case."),
                    _row("What is the best argument against your side? Answer it.")]),
    "Vote": _way("A short view from each, then a vote.", "Use it when you need a decision, not more talk.",
                 [_row("What do you think, in a few words? Do not vote yet."),
                  _row("Vote now, with your reason, on a VOTE line."),
                  _row("Changed your mind? Vote again, with your reason, on a VOTE line.")], result="tally"),
    "Blind round": _way("Views without names, then everyone thinks again.", "Use it when a loud voice might sway the rest.",
                        [_row("What do you think, and why?", names=False),
                         _row("Read the other views. Do you still think the same? Say why.", names=False)]),
    "Devil's advocate": _way("One member argues against whatever is winning.", "Use it when everyone agrees too quickly.",
                             [_row("What do you think, and why?"), _row("What did the others get right, and what did they miss?")],
                             seats=[{"name": "Devil's advocate", "role": "Argues against the leading view", "votes": False,
                                     "background": "You argue against whichever view has the most support so far, whatever "
                                                   "you think yourself, so that it is tested before it is accepted.",
                                     "why": "A view nobody attacks has not been tested."}]),
    "Judge": _way("Members argue, and a judge who took no side picks.", "Use it when you want one clear verdict.",
                            [_row("What do you think, and why?", "but:Judge"),
                             _row("What is the best argument against you? Answer it.", "but:Judge"),
                             _row("Who made the best case? Tell us why.", "only:Judge")], repeat=False,
                            seats=[{"name": "Judge", "role": "Decides which view held up; takes no side", "votes": False,
                                    "background": "You stay out of the argument. You weigh what each member said and say "
                                                  "which view held up best, giving your reasons.",
                                    "why": "Someone who took no side can weigh the sides."}]),
    "Risks": _way("Pretend it failed, and say why.", "Use it before you commit to a plan.",
                                 [_row("Say we did this and it failed. What went wrong?"),
                                  _row("Which of these is most likely, and how would we stop it?")], repeat=False),
    "Angles": _way("Facts, then risks, then upsides, then ideas.", "Use it when the question has many sides.",
                                [_row("Only the facts: what do we know for sure?"),
                                 _row("Only the risks: what could go badly?"),
                                 _row("Only the upsides: what could go well?"),
                                 _row("Only new ideas: how else could we do it?"),
                                 _row("Now, with all of that in mind: what do you think?")], repeat=False),
}
FIRST = next(iter(LIBRARY))
OLD_NAMES = {"Round table": FIRST, "Moderated": FIRST, "Open discussion": FIRST, "Anonymous rounds": "Blind round",
             "A judge decides": "Judge", "What could go wrong": "Risks", "What could go wrong?": "Risks",
             "Six hats": "Angles", "One angle at a time": "Angles"}


def who_words(row: dict) -> str:
    kind, _, name = row["who"].partition(":")
    return {"all": "Everyone", "only": f"Only {name}", "but": f"Everyone but {name}"}[kind]


def line(row: dict) -> str:
    """A round's settings in a few plain words."""
    kind = row["who"].partition(":")[0]
    how = "" if kind == "only" else ", in turn" if row["sees"] == "turn" else ", all at once"
    return who_words(row) + how + ("" if row["names"] else ", names hidden")


def after(table: dict) -> str:
    """What happens when the listed rounds are done, in a plain sentence."""
    n = len(table["rounds"])
    done = (f"{repeats(table).capitalize()} repeat{'s' if loop_from(table) == n else ''} until no one has more to say; "
            "then it waits for you." if table["repeat"]
            else f"After round {n} it stops and waits for you.")
    return done + " You end up with " + {"points": "a list of points.", "tally": "a count of the votes.",
                                         "ranking": "a ranking."}[table["result"]]


def clean(table: dict | None) -> dict:
    """A table Agora can run, whatever was sent: unknown settings fall back to the usual ones."""
    table = table if isinstance(table, dict) else {}
    rows = []
    for r in table.get("rounds") or []:
        told = " ".join(str((r or {}).get("told") or "").split())
        who = str(r.get("who") or "all")
        if told:
            rows.append({"who": who if who == "all" or who.split(":", 1)[0] in ("only", "but") and who.split(":", 1)[-1].strip() else "all",
                         "told": told[:600], "sees": r.get("sees") if r.get("sees") in SEES else "earlier",
                         "names": r.get("names") not in (False, "hidden", "no", 0, "0")})
    rows = rows[:12] or LIBRARY[FIRST]["rounds"]
    return {"about": str(table.get("about") or "")[:200], "when": str(table.get("when") or "")[:200], "rounds": rows, "repeat": bool(table.get("repeat", True)),
            "from": loop_from({"rounds": rows, "from": table.get("from")}),
            "result": table.get("result") if table.get("result") in RESULTS else "points",
            "seats": [s for s in table.get("seats") or [] if isinstance(s, dict) and s.get("name")], "tag": str(table.get("tag") or "yours")}


def row_for(table: dict, round_number: int) -> dict:
    """The row a round runs by; past the last row, the rows from the repeat's
    first round on, again and again (only the last row, where none is set)."""
    rows = table["rounds"]
    n = max(round_number, 1)
    if n <= len(rows):
        return rows[n - 1]
    start = loop_from(table)
    return rows[start - 1 + (n - start) % (len(rows) - start + 1)]


def loop_from(table: dict) -> int:
    """The round the repeat goes back to: the last round, unless the owner chose an earlier one."""
    last = len(table["rounds"])
    try:
        return min(max(int(table.get("from") or last), 1), last)
    except (TypeError, ValueError):
        return last


def repeats(table: dict) -> str:
    """The rounds that repeat, in words: "round 3" or "rounds 2 to 3"."""
    start, last = loop_from(table), len(table["rounds"])
    return f"round {last}" if start == last else f"rounds {start} to {last}"


def writes(row: dict, seat_name: str) -> bool:
    kind, _, name = row["who"].partition(":")
    same = name.strip().lower() == seat_name.strip().lower()
    return kind == "all" or (kind == "only" and same) or (kind == "but" and not same)


def describe(table: dict) -> str:
    """The way in plain sentences, written by code from its table: the same table always gives the same words."""
    out = []
    for n, row in enumerate(table["rounds"], 1):
        last = n == len(table["rounds"])
        kind, _, name = row["who"].partition(":")
        who = {"all": "all members write", "only": f"only {name} writes", "but": f"all members but {name} write"}[kind]
        how = "" if kind == "only" else " " + SEES[row["sees"]]
        whole = last and table["repeat"] and n > 1 and loop_from(table) == n
        out.append(f"{'From round ' + str(n) + ' on' if whole else 'Round ' + str(n)}: {who}{how}"
                   f"{'' if row['names'] else ', without names'}. They are told: \"{row['told']}\"")
    out.append(("The last round repeats" if loop_from(table) == len(table["rounds"]) else f"{repeats(table).capitalize()} "
                "repeat, in order,") + " until no member has anything more to add; then the person goes on or ends it."
               if table["repeat"] else "It stops after the last round; then the person goes on or ends it.")
    return " ".join(out + [RESULTS[table["result"]]])


def note(table: dict, round_number: int) -> str:
    """A few words beside a round's mark in the chat."""
    row = row_for(table, round_number)
    return ("members spoke in turn" if row["sees"] == "turn" else "turns written without seeing each other") + \
           ("" if row["names"] else ", members saw them without names")


def saved() -> dict[str, dict]:
    with connect() as con:
        return {r["name"]: clean(json.loads(r["data"])) for r in con.execute("select name, data from ways order by id")}


def everything() -> dict[str, dict]:
    """The library and the owner's own ways, by name."""
    return {**LIBRARY, **saved()}


def save(name: str, table: dict) -> None:
    name = " ".join(name.split())
    if not name or name in LIBRARY:
        raise ValueError("Give your way a name of its own.")
    with connect() as con:
        con.execute("delete from ways where name = ?", (name,))
        con.execute("insert into ways (name, data) values (?, ?)", (name, json.dumps(dict(clean(table), tag="yours"))))


def tally(talk: list[dict]) -> list[dict]:
    """The votes counted by code: each member's last vote on each point."""
    points: dict[str, dict] = {}
    for t in talk:
        for v in t.get("votes") or []:
            p = points.setdefault(" ".join(v["point"].lower().split()), {"text": v["point"], "raised_by": t["speaker"], "by": {}})
            p["by"][t["speaker"]] = {"member": t["speaker"], "vote": v["vote"], "reason": v["reason"]}
    out = []
    for p in points.values():
        votes = list(p["by"].values())
        sides = {v["vote"].lower() for v in votes}
        count = ", ".join(f"{sum(1 for v in votes if v['vote'].lower() == s)} {s}" for s in sorted(sides))
        out.append({"text": f"{p['text']} ({count})", "state": "agree" if len(sides) == 1 else "differ",
                    "raised_by": p["raised_by"], "votes": votes})
    return out
