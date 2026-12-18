"""Generic policy splitter: policy text -> chunks + numbered sentences (S1, S2, ...).

Pure Python, no LLM, no domain knowledge. Nothing is cut out; a later step decides what is a rule.
Chunks: by markdown '#' headings; else by heading-like lines; else by blank-line paragraphs.
Sentences: numbered across the whole policy. Each bullet/list item is its own unit; units are then
split at sentence ends, except after abbreviations, initials and inside decimals.
Heading lines become chunk titles and are not sentences.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

_MD_HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_BULLET = re.compile(r"^(\s*)(?:[-*+\u2022\u25e6\u2013]|\d{1,3}[.)]|\(?[a-zA-Z][.)])\s+(\S.*)$")
_MAX_HEADING_WORDS = 10
_ABBREV = {
    "e.g", "i.e", "etc", "vs", "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st", "inc", "ltd", "co",
    "approx", "sec", "sect", "art", "para", "pp", "vol", "ref", "no", "nos", "fig", "cf", "al", "est", "dept", "min", "max", "u.s", "a.m", "p.m",
}
_END = re.compile(r"([.!?]+[\"')\]]*)(\s+)(?=[\"'(\[]?[A-Z0-9$])")


@dataclass
class Chunk:
    id: str
    title: str
    sentence_ids: list = field(default_factory=list)
    text: str = ""


@dataclass
class Sentence:
    id: str
    chunk_id: str
    text: str


def _is_bullet(line: str) -> bool:
    return bool(_BULLET.match(line))


def _looks_like_heading(lines: list, i: int) -> bool:
    s = lines[i].strip()
    if not s or _is_bullet(lines[i]) or _MD_HEADING.match(lines[i]):
        return False
    if s[-1] in ".!?:;,":
        return False
    if len(s.split()) > _MAX_HEADING_WORDS or len(s) > 80:
        return False
    if i > 0 and lines[i - 1].strip():  # must start a block
        return False
    k = i + 1
    while k < len(lines) and not lines[k].strip():
        k += 1
    if k >= len(lines):  # nothing follows: not a heading
        return False
    if lines[k].lstrip()[:1].islower() or not s[0].isupper() and not s[0].isdigit():
        return False  # next line continues this one (or line is not capitalised)
    return True


def _units(lines: list) -> list:
    """Group body lines into units: one per bullet item, one per plain paragraph."""
    units, cur, cur_bullet = [], [], False

    def flush():
        nonlocal cur
        if cur:
            units.append(" ".join(x.strip() for x in cur))
        cur = []

    for ln in lines:
        if not ln.strip():
            flush()
            continue
        m = _BULLET.match(ln)
        if m:
            flush()
            cur = [m.group(2)]
        else:
            cur.append(ln)
    flush()
    return units


def _split_sentences(unit: str) -> list:
    out, start = [], 0
    for m in _END.finditer(unit):
        before = unit[start:m.start(1)]
        tok = re.split(r"\s+", before.strip())[-1] if before.strip() else ""
        low = tok.lower().strip("\"'([")
        punct = m.group(1)
        if punct.startswith("."):
            if low in _ABBREV or low.rstrip(".") in _ABBREV:
                continue
            if re.fullmatch(r"[A-Za-z]", low):  # initial like "J."
                continue
            if re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]", low):  # e.g. "U.S" / "i.e"
                continue
        out.append(unit[start:m.end(1)].strip())
        start = m.end()
    tail = unit[start:].strip()
    if tail:
        out.append(tail)
    return [s for s in out if s]


def _blocks(text: str) -> list:
    """Return [(title, body_lines)] following the heading rules."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    md = [i for i, l in enumerate(lines) if _MD_HEADING.match(l)]
    guessed = False
    if md:
        heads = {i: _MD_HEADING.match(lines[i]).group(2) for i in md}
    else:
        heads = {i: lines[i].strip() for i in range(len(lines)) if _looks_like_heading(lines, i)}
        guessed = True
    blocks = []
    if heads:
        title, body = "", []
        for i, l in enumerate(lines):
            if i in heads:
                if title or any(b.strip() for b in body):
                    blocks.append((title, body))
                # A guessed title may really be a short rule ("Never cancel without approval"), so it
                # stays in the body and gets a sentence id too. A "#" title is never a rule: not numbered.
                title, body = heads[i], ([l, ""] if guessed else [])
            else:
                body.append(l)
        if title or any(b.strip() for b in body):
            blocks.append((title, body))
        return blocks
    # no headings: blank-line paragraphs; bullets in one paragraph stay together
    para = []
    for l in lines + [""]:
        if l.strip():
            para.append(l)
        elif para:
            blocks.append(("", para))
            para = []
    return blocks


def split_policy(text: str):
    chunks, sentences = [], []
    for title, body in _blocks(text):
        cid = f"C{len(chunks) + 1}"
        ch = Chunk(id=cid, title=title, text="\n".join(body).strip("\n"))
        for unit in _units(body):
            for s in _split_sentences(unit):
                sid = f"S{len(sentences) + 1}"
                sentences.append(Sentence(id=sid, chunk_id=cid, text=s))
                ch.sentence_ids.append(sid)
        chunks.append(ch)
    return chunks, sentences


def to_json(chunks, sentences, indent=2) -> str:
    return json.dumps({"chunks": [asdict(c) for c in chunks],
                       "sentences": [asdict(s) for s in sentences]}, indent=indent, ensure_ascii=False)
