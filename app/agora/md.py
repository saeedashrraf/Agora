"""Readable replies: the few marks an agent writes for structure, drawn as such.

Only lists, bold, italics, code, tables, quotes, short headings, rules and links are
drawn; everything else stays plain text. The text is escaped before anything else,
so nothing in a message can run on the page, and a link goes only to http or https.
"""

import re

from markupsafe import Markup, escape

FENCE = re.compile(r"^\s*```\s*([\w+-]*)\s*$")
BULLET = re.compile(r"^\s*[-*+]\s+(.*)$")
NUMBER = re.compile(r"^\s*(\d{1,3})[.)]\s+(.*)$")
HEADING = re.compile(r"^\s*#{1,6}\s+(.*?)\s*#*\s*$")
QUOTE = re.compile(r"^\s*&gt;\s?(.*)$")                  # the text is escaped first, so > is &gt;
RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
LINK = re.compile(r"\[([^\]\n]+)\]\((https?://[^\s)]+)\)")
BARE = re.compile(r"https?://[^\s<]*[^\s<.,;:!?)\]'\"]")


def _inline(text: str) -> str:
    """The marks inside a line, on text that is already escaped."""
    kept: list[str] = []

    def keep(html: str) -> str:
        kept.append(html)
        return f"\x00{len(kept) - 1}\x00"

    text = re.sub(r"`([^`\n]+)`", lambda m: keep(f"<code>{m.group(1)}</code>"), text)
    text = LINK.sub(lambda m: keep(f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>'), text)
    text = BARE.sub(lambda m: keep(f'<a href="{m.group(0)}" target="_blank" rel="noopener">{m.group(0)}</a>'), text)
    text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"__(?=\S)(.+?)(?<=\S)__", r"<b>\1</b>", text)
    text = re.sub(r"(?<![\w*])\*(?=\S)([^*\n]+?)(?<=\S)\*(?![\w*])", r"<i>\1</i>", text)
    text = re.sub(r"(?<![\w_])_(?=\S)([^_\n]+?)(?<=\S)_(?![\w_])", r"<i>\1</i>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], text)


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render(text: str) -> Markup:
    """A message as readable HTML: its blocks, then the marks inside each line."""
    lines = str(escape(text or "")).replace("\r\n", "\n").split("\n")
    out: list[str] = []
    para: list[str] = []

    def flush() -> None:
        if para:
            out.append("<p>" + "<br>".join(_inline(line.strip()) for line in para) + "</p>")
            para.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        if fence:                                                    # a block of code, or a diagram's source
            flush()
            body, i = [], i + 1
            while i < len(lines) and not re.match(r"^\s*```\s*$", lines[i]):
                body.append(lines[i])
                i += 1
            out.append(f'<pre class="code" data-lang="{fence.group(1).lower()}"><code>' + "\n".join(body) + "</code></pre>")
            i += 1
            continue
        if not line.strip():
            flush()
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and SEPARATOR.match(lines[i + 1]):
            flush()
            head, rows, i = _cells(line), [], i + 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_cells(lines[i]))
                i += 1
            out.append('<div class="mdtwrap"><table><thead><tr>' + "".join(f"<th>{_inline(c)}</th>" for c in head)
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>"
                                                         for r in rows) + "</tbody></table></div>")
            continue
        for pattern, tag in ((BULLET, "ul"), (NUMBER, "ol")):
            if pattern.match(line):
                flush()
                items, start = [], pattern.match(line).group(1) if tag == "ol" else None
                while i < len(lines) and pattern.match(lines[i]):
                    items.append(pattern.match(lines[i]).groups()[-1])
                    i += 1
                    while i < len(lines) and lines[i].startswith(("  ", "\t")) and lines[i].strip() \
                            and not BULLET.match(lines[i]) and not NUMBER.match(lines[i]):
                        items[-1] += " " + lines[i].strip()         # a line that goes on under its item
                        i += 1
                opened = f'<ol start="{int(start)}">' if tag == "ol" else "<ul>"
                out.append(opened + "".join(f"<li>{_inline(x)}</li>" for x in items) + f"</{tag}>")
                break
        else:
            if HEADING.match(line):
                flush()
                out.append(f'<p class="mdh">{_inline(HEADING.match(line).group(1))}</p>')
            elif RULE.match(line):
                flush()
                out.append("<hr>")
            elif QUOTE.match(line):
                flush()
                quoted = []
                while i < len(lines) and QUOTE.match(lines[i]):
                    quoted.append(_inline(QUOTE.match(lines[i]).group(1)))
                    i += 1
                out.append("<blockquote>" + "<br>".join(quoted) + "</blockquote>")
                continue
            else:
                para.append(line)
            i += 1
            continue
        continue
    flush()
    if len(out) > 1 and out[0].startswith("<p>"):                   # the main point first stands out when more follows
        out[0] = '<p class="lead1">' + out[0][3:]
    return Markup("".join(out))
