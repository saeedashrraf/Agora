"""Name check: a name the owner types is checked against the glossary's rules as they type."""

import re

FILLER = ("leverage", "utilize", "robust", "seamless", "context", "payload", "empower", "streamline")
LEAD = ("the", "a", "an", "its", "your", "my", "our")


def check(name: str) -> dict:
    """Which of the glossary's rules a name breaks, and a shorter name where one is plain."""
    words = (name or "").split()
    problems, better = [], ""
    if len(words) > 3:
        problems.append("More than three words (rule 1)")
    if words and words[0].lower() in LEAD and len(words) > 1:
        problems.append(f"Starts with “{words[0]}” (rule 1)")
        better = " ".join(words[1:])
        better = better[:1].upper() + better[1:]
    if re.search(r"[.?!:;]$", (name or "").strip()):
        problems.append("A sentence, not a term (rule 3)")
    filler = [w for w in FILLER if re.search(rf"\b{w}\b", name or "", re.I)]
    if filler:
        problems.append("Filler: " + ", ".join(filler) + " (rule 5)")
    if problems and not better and re.search(r"[.?!:;]$", (name or "").strip()):
        better = (name or "").strip()
    better = re.sub(r"[.?!:;]+$", "", better).strip()
    if better and check(better)["problems"]:
        better = ""                                        # offer a name only when it keeps every rule
    return {"problems": problems, "better": better}
