"""Readable replies: the marks an agent writes for structure and emphasis, drawn as such.

Drawn: titles (six sizes, written with # or underlined with === or ---), bold, italics, both
together, struck-through and highlighted text, code in a line and in a block, lists (bulleted,
numbered, nested, with tick boxes), tables (with their columns' alignment), quotes, rules,
links and line breaks. A picture is shown as a link, so a message never loads anything from
another site. The text is escaped before anything else, so nothing in a message can run on
the page, and a link goes only to http, https or mailto.
"""

import re

from markupsafe import Markup, escape

FENCE = re.compile(r"^\s*(```+|~~~+)\s*([\w+#.-]*).*$")
ITEM = re.compile(r"^( *)([-*+]|\d{1,3}[.)])\s+(.*)$")
TASK = re.compile(r"^\[([ xX])\]\s+(.*)$")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
UNDERLINE = re.compile(r"^\s{0,3}(=+|-+)\s*$")
QUOTE = re.compile(r"^\s*&gt; ?(.*)$")                   # the text is escaped first, so > is &gt;
RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-{1,}:?\s*(\|\s*:?-{1,}:?\s*)*\|?\s*$")
PICTURE = re.compile(r"!\[([^\]\n]*)\]\(((?:https?://)[^\s)]+)(?:\s+&#34;[^)]*&#34;)?\)")
LINK = re.compile(r"\[([^\]\n]+)\]\(((?:https?://|mailto:)[^\s)]+)(?:\s+&#34;[^)]*&#34;)?\)")
ANGLED = re.compile(r"&lt;((?:https?://|mailto:)[^\s&]+)&gt;")
BARE = re.compile(r"https?://[^\s<]*[^\s<.,;:!?)\]'\"*_~]")
PAIRS = re.compile(r"&lt;(b|i|u|em|strong|s|del|sub|sup|mark|kbd)&gt;(.+?)&lt;/\1&gt;", re.I)
SAME = {"em": "i", "strong": "b", "del": "s"}


def _link(url: str, shown: str) -> str:
    return f'<a href="{url}" target="_blank" rel="noopener">{shown}</a>'


def _inline(text: str) -> str:
    """The marks inside a line, on text that is already escaped."""
    kept: list[str] = []

    def keep(html: str) -> str:
        kept.append(html)
        return f"\x00{len(kept) - 1}\x00"

    text = re.sub(r"(`+)(.+?)\1(?!`)", lambda m: keep(f"<code>{m.group(2).strip()}</code>"), text)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~=])", lambda m: keep(m.group(1)), text)       # a mark kept as typed: \*
    text = PICTURE.sub(lambda m: keep(_link(m.group(2), "Picture: " + (m.group(1) or m.group(2)))), text)
    text = LINK.sub(lambda m: keep(_link(m.group(2), _inline(m.group(1)))), text)
    text = ANGLED.sub(lambda m: keep(_link(m.group(1), m.group(1).removeprefix("mailto:"))), text)
    text = BARE.sub(lambda m: keep(_link(m.group(0), m.group(0))), text)
    text = re.sub(r"&lt;br\s*/?&gt;", "<br>", text, flags=re.I)
    for _ in range(3):                                                # pairs inside pairs
        text = PAIRS.sub(lambda m: f"<{SAME.get(m.group(1).lower(), m.group(1).lower())}>{m.group(2)}"
                                   f"</{SAME.get(m.group(1).lower(), m.group(1).lower())}>", text)
    text = re.sub(r"(\*\*\*|___)(?=\S)(.+?)(?<=\S)\1", r"<b><i>\2</i></b>", text)
    text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])", r"<i>\1</i>", text)
    text = re.sub(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])", r"<i>\1</i>", text)
    text = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<s>\1</s>", text)
    text = re.sub(r"==(?=\S)(.+?)(?<=\S)==", r"<mark>\1</mark>", text)
    while "\x00" in text:                                             # what was kept, and what was kept inside it
        text = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], text)
    return text


def _cells(line: str) -> list[str]:
    line = line.strip()
    line = line[1:] if line.startswith("|") else line
    line = line[:-1] if line.endswith("|") and not line.endswith("\\|") else line
    codes: list[str] = []                                            # a | inside code is not the end of a cell
    line = re.sub(r"(`+).+?\1", lambda m: codes.append(m.group(0)) or f"\x01{len(codes) - 1}\x01", line)
    cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]
    return [re.sub(r"\x01(\d+)\x01", lambda m: codes[int(m.group(1))], c) for c in cells]


def _table(head: list[str], marks: list[str], rows: list[list[str]]) -> str:
    side = ["c" if m.startswith(":") and m.endswith(":") else "r" if m.endswith(":") else "" for m in marks]
    at = lambda n: f' class="ta-{side[n]}"' if n < len(side) and side[n] else ""
    cell = lambda tag, n, c: f"<{tag}{at(n)}>{_inline(c)}</{tag}>"
    body = "".join("<tr>" + "".join(cell("td", n, c) for n, c in enumerate((r + [""] * len(head))[:len(head)])) + "</tr>"
                   for r in rows)
    return ('<div class="mdtwrap"><table><thead><tr>' + "".join(cell("th", n, c) for n, c in enumerate(head))
            + f"</tr></thead><tbody>{body}</tbody></table></div>")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _list(lines: list[str], i: int) -> tuple[str, int]:
    """A list that starts at line i, with the lists and other blocks inside its items."""
    first = ITEM.match(lines[i])
    depth, numbered = len(first.group(1)), first.group(2)[0].isdigit()
    items: list[str] = []
    while i < len(lines):
        found = ITEM.match(lines[i])
        if not found or len(found.group(1)) != depth or found.group(2)[0].isdigit() != numbered or RULE.match(lines[i]):
            break
        inside = depth + len(found.group(2)) + 1
        body, i = [found.group(3)], i + 1
        while i < len(lines):
            line = lines[i]
            if not line.strip():                                       # a blank line stays in the item only if more of it follows
                if i + 1 < len(lines) and lines[i + 1].strip() and _indent(lines[i + 1]) > depth:
                    body.append("")
                    i += 1
                    continue
                break
            if _indent(line) <= depth and (ITEM.match(line) or HEADING.match(line) or FENCE.match(line) or QUOTE.match(line)
                                           or RULE.match(line) or not body[-1].strip()):
                break
            body.append(line[min(_indent(line), inside):])
            i += 1
        task = TASK.match(body[0])
        if task:
            body[0] = task.group(2)
        html = "".join(_blocks(body))
        if html.startswith("<p>") and html.count("<p>") == 1:          # one paragraph, then perhaps a list: no gap around it
            html = html[3:].replace("</p>", "", 1)
        if task:
            ticked = task.group(1) != " "
            items.append(f'<li class="task"><input type="checkbox" disabled{" checked" if ticked else ""} '
                         f'aria-label="{"Done" if ticked else "Not done"}">{html}</li>')
        else:
            items.append(f"<li>{html}</li>")
    opened = f'<ol start="{int(first.group(2)[:-1])}">' if numbered else "<ul>"
    return opened + "".join(items) + ("</ol>" if numbered else "</ul>"), i


def _blocks(lines: list[str]) -> list[str]:
    """The blocks of a text whose lines are already escaped."""
    out: list[str] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            out.append("<p>" + "<br>".join(_inline(line.strip()) for line in para) + "</p>")
            para.clear()

    def title(level: int, text: str) -> None:
        out.append(f'<p class="mdh mdh{level}" role="heading" aria-level="{min(level + 2, 6)}">{_inline(text)}</p>')

    i = 0
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        if fence:                                                      # a block of code, or a diagram's source
            flush()
            body, i = [], i + 1
            closes = re.compile(r"^\s*" + re.escape(fence.group(1)[0]) + "{" + str(len(fence.group(1))) + r",}\s*$")
            while i < len(lines) and not closes.match(lines[i]):
                body.append(lines[i])
                i += 1
            out.append(f'<pre class="code" data-lang="{fence.group(2).lower()}"><code>' + "\n".join(body) + "</code></pre>")
            i += 1
        elif not line.strip():
            flush()
            i += 1
        elif "|" in line and i + 1 < len(lines) and "-" in lines[i + 1] and "|" in lines[i + 1] and SEPARATOR.match(lines[i + 1]):
            flush()
            head, marks, rows, i = _cells(line), _cells(lines[i + 1]), [], i + 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_cells(lines[i]))
                i += 1
            out.append(_table(head, marks, rows))
        elif HEADING.match(line):
            flush()
            found = HEADING.match(line)
            title(len(found.group(1)), found.group(2))
            i += 1
        elif para and UNDERLINE.match(line):                           # a title written as a line with === or --- under it
            text = para.pop()
            flush()
            title(1 if "=" in line else 2, text.strip())
            i += 1
        elif RULE.match(line):
            flush()
            out.append("<hr>")
            i += 1
        elif ITEM.match(line):
            flush()
            html, i = _list(lines, i)
            out.append(html)
        elif QUOTE.match(line):
            flush()
            quoted = []
            while i < len(lines) and QUOTE.match(lines[i]):
                quoted.append(QUOTE.match(lines[i]).group(1))
                i += 1
            inner = "".join(_blocks(quoted))
            if inner.startswith("<p>") and inner.count("<p>") == 1 and inner.endswith("</p>"):
                inner = inner[3:-4]
            out.append(f"<blockquote>{inner}</blockquote>")
        else:
            para.append(line)
            i += 1
    flush()
    return out


# A diagram pasted without its fences still starts with one of Mermaid's own first lines.
MERMAID_START = re.compile(
    r"^\s*(?:(?:flowchart|graph)(?:\s+(?:TB|TD|BT|RL|LR))?|sequenceDiagram|classDiagram(?:-v2)?|stateDiagram(?:-v2)?"
    r"|erDiagram|gantt|journey|gitGraph|mindmap|timeline|quadrantChart|requirementDiagram|sankey-beta|xychart-beta"
    r"|block-beta|kanban|pie(?:\s+showData)?(?:\s+title\s+.*)?)\s*$")
MERMAID_GOES_ON = re.compile(r"^\s+\S|-->|---|==>|-\.|:::|^\s*(?:end|subgraph|classDef|class|style|linkStyle|click|%%|direction)\b")


def fence_diagrams(text: str) -> str:
    """Mark a Mermaid diagram written without fences as one, so it is drawn. It runs from its
    first line to a blank line, unless the line after the blank still looks like the diagram."""
    lines, out, i, fenced = str(text or "").replace("\r\n", "\n").split("\n"), [], 0, False
    while i < len(lines):
        if FENCE.match(lines[i]):
            fenced = not fenced
        if not fenced and MERMAID_START.match(lines[i]):
            j = i + 1
            while j < len(lines) and (lines[j].strip() or (j + 1 < len(lines) and MERMAID_GOES_ON.search(lines[j + 1]))):
                j += 1
            out += ["```mermaid", *lines[i:j], "```"]
            i = j
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out)


def split_diagram(text: str) -> tuple[str, str | None]:
    """The words of a text and the first Mermaid diagram in it, fenced or not."""
    marked = fence_diagrams(text)
    found = re.search(r"^```+\s*mermaid[^\n]*\n(.*?)^```+\s*$", marked, re.S | re.M)
    if not found:
        return text, None
    words = (marked[:found.start()] + marked[found.end():]).strip()
    return words, found.group(1).rstrip("\n")


def render(text: str) -> Markup:
    """A message as readable HTML: its blocks, then the marks inside each line."""
    out = _blocks(str(escape(fence_diagrams(text))).replace("\r\n", "\n").replace("\t", "    ").split("\n"))
    if len(out) > 1 and out[0].startswith("<p>"):                   # the main point first stands out when more follows
        out[0] = '<p class="lead1">' + out[0][3:]
    return Markup("".join(out))


def line(text: str) -> Markup:
    """One line of a reply's form, with the marks inside it drawn: bold, italics, code, links."""
    return Markup(_inline(str(escape(text or ""))))
