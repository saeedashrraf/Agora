"""Replay: a council's discussion round by round, with every vote, each change of mind and its reason.

A change of vote towards what most of the other members had voted is marked, because members of a
council tend to go along with the others; the reason then shows whether the member was persuaded.
"""

import re

from . import councils


def _key(point: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", point.lower()).split())


def _vote(v: str) -> str:
    low = v.strip().lower()
    return low if low in ("for", "against") else v.strip()


def _first(text: str, n: int = 160) -> str:
    plain = " ".join(l for l in (text or "").splitlines() if l.strip() and not l.startswith("VOTE:"))
    plain = re.sub(r"\*\*|__|`|^#+\s*", "", " ".join(plain.split()))
    return plain if len(plain) <= n else plain[:n].rsplit(" ", 1)[0] + "…"


def build(council_id: int) -> dict:
    found = councils.get(council_id)
    rows = councils.talk(council_id)
    link = lambda t: f"/councils/{council_id}?view=discussion#t{t}"
    rounds = sorted({r["round"] for r in rows if r["sender"] == "agent" and r["round"]})
    names = [s["name"] for s in found["members"] if s.get("votes")]
    points, cast = {}, {}                          # point key -> text; (key, member, round) -> the vote
    for r in rows:
        for v in r["votes"]:
            key = _key(v["point"])
            points.setdefault(key, v["point"].strip())
            if r["speaker"] not in names:
                names.append(r["speaker"])
            cast[(key, r["speaker"], r["round"])] = {"vote": _vote(v["vote"]), "reason": v["reason"], "link": link(r["id"])}
    grid, changes, tallies = [], [], {}
    for key, text in points.items():
        members, latest = [], {}
        for round_ in rounds:
            for name in names:
                cell = cast.get((key, name, round_))
                if cell and name in latest and latest[name] != cell["vote"]:
                    others = [v for n, v in latest.items() if n != name]
                    most = max(set(others), key=others.count) if others else None
                    joined = bool(others) and others.count(most) * 2 > len(others) and most == cell["vote"]
                    cell.update(changed=True, before=latest[name], joined=joined)
                    changes.append({"point": text, "member": name, "round": round_, "before": latest[name],
                                    "after": cell["vote"], "reason": cell["reason"], "link": cell["link"], "joined": joined})
            for name in names:                        # the votes stand after the round, for the next round's check
                cell = cast.get((key, name, round_))
                if cell:
                    latest[name] = cell["vote"]
            tallies[(key, round_)] = {"for": list(latest.values()).count("for"),
                                      "against": list(latest.values()).count("against")}
        for name in names:
            cells = {r: cast.get((key, name, r)) for r in rounds}
            if any(cells.values()):
                members.append({"name": name, "cells": cells})
        grid.append({"key": key, "text": text, "members": members,
                     "tally": {r: tallies[(key, r)] for r in rounds}})
    said = [{"round": r["round"], "who": r["speaker"] or r.get("as_name") or "You", "text": _first(r["text"]),
             "link": link(r["id"]), "summary": r["sender"] == "moderator"}
            for r in rows if r["sender"] != "agora" and r["round"] in rounds and not r["passed"]]
    joined = sum(c["joined"] for c in changes)
    return {"council": found, "rounds": rounds, "points": grid, "changes": changes, "said": said, "joined": joined}
