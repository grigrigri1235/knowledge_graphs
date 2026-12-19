"""Chunks and global sentence ids. Contract: splitter.md."""
from __future__ import annotations

import re
from dataclasses import dataclass

_MAX_HEADING_WORDS = 10


@dataclass(frozen=True)
class Sentence:
    id: str  # "S1", "S2", ... over the whole policy
    text: str


@dataclass(frozen=True)
class Chunk:
    index: int  # 0-based, in policy order
    title: str  # heading text without `#`; "" for a chunk with no heading
    sentences: tuple[Sentence, ...]

    @property
    def id(self) -> str:
        """"C" + str(index + 1), e.g. "C7"."""
        return "C" + str(self.index + 1)

    @property
    def sentence_ids(self) -> tuple[str, ...]:
        """Ids of `sentences`, policy order."""
        return tuple(s.id for s in self.sentences)


_HEADING_RE = re.compile(r"^#{1,6}\s+\S")
_ITEM_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+\S")
_MARKER_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
_NUM_RE = re.compile(r"^\d+[.)]\s")
_ABBREVS = frozenset(
    ["e.g.", "i.e.", "etc.", "vs.", "Mr.", "Mrs.", "Ms.", "Dr.", "No.", "St."]
)
_CUT_RE = re.compile(r"[.?!][\"'\u201d\u2019)\]}]*(?=\s+\S)")
_TERMINAL = (".", "?", "!", ":")


def _is_item(line: str) -> bool:
    return bool(_ITEM_RE.match(line.strip()))


def _heading_like(lines: list[str], i: int) -> bool:
    t = lines[i].strip()
    if not t or _is_item(t):
        return False
    if len(t.split()) > _MAX_HEADING_WORDS:
        return False
    if t[-1] in ".?!,;":
        return False
    return i == 0 or not lines[i - 1].strip()


def _units(lines: list[str]) -> list[str]:
    """Lines of one chunk body -> units (list items / plain runs)."""
    units: list[str] = []
    cur: list[str] | None = None
    prev = "blank"  # blank | plain | item | numitem
    prev_text = ""
    for raw in lines:
        t = raw.strip()
        if not t:
            if cur is not None:
                units.append(" ".join(cur))
            cur, prev, prev_text = None, "blank", ""
            continue
        item = False
        if _is_item(t):
            if _NUM_RE.match(t):
                if prev == "blank" or prev == "numitem":
                    item = True
                elif prev == "item" and prev_text.endswith(_TERMINAL):
                    item = True
                elif prev == "plain" and prev_text.endswith(":"):
                    item = True
            else:
                item = True
        if item:
            if cur is not None:
                units.append(" ".join(cur))
            body = _MARKER_RE.sub("", t, count=1)
            cur = [body]
            prev = "numitem" if _NUM_RE.match(t) else "item"
            prev_text = body
        else:
            if cur is None:
                cur = [t]
                prev = "plain"
            else:
                cur.append(t)
            prev_text = t
    if cur is not None:
        units.append(" ".join(cur))
    return units


def _cut(unit: str) -> list[str]:
    unit = re.sub(r"\s+", " ", unit).strip()
    out: list[str] = []
    start = 0
    for m in _CUT_RE.finditer(unit):
        if unit[m.start()] == ".":
            tok = unit[start:m.start() + 1].split(" ")[-1]
            tok = tok.lstrip("\"'\u201c\u2018([{")
            if tok in _ABBREVS or re.fullmatch(r"[A-Z]\.", tok):
                continue
        out.append(unit[start:m.end()].strip())
        start = m.end()
    rest = unit[start:].strip()
    if rest:
        out.append(rest)
    return out


def split(policy_text: str) -> list[Chunk]:
    """Policy text -> chunks with global sentence ids."""
    if not isinstance(policy_text, str):
        raise TypeError("policy_text must be str")
    lines = policy_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    # raw chunks: (title, body lines)
    raw: list[tuple[str, list[str]]] = []
    if any(_HEADING_RE.match(ln) for ln in lines):
        title, body, started = "", [], False
        for ln in lines:
            if _HEADING_RE.match(ln):
                if started or any(b.strip() for b in body):
                    raw.append((title, body))
                title, body, started = ln.strip().lstrip("#").strip(), [], True
            else:
                body.append(ln)
        raw.append((title, body))
    elif any(_heading_like(lines, i) for i in range(len(lines))):
        title, body, started = "", [], False
        for i, ln in enumerate(lines):
            if _heading_like(lines, i):
                if started or any(b.strip() for b in body):
                    raw.append((title, body))
                title, body, started = ln.strip(), [], True
            else:
                body.append(ln)
        raw.append((title, body))
    else:
        block: list[str] = []
        for ln in lines + [""]:
            if ln.strip():
                block.append(ln)
            elif block:
                raw.append(("", block))
                block = []
    chunks: list[Chunk] = []
    n = 0
    for title, body in raw:
        if not title and not any(b.strip() for b in body):
            continue
        sents: list[Sentence] = []
        for unit in _units(body):
            for text in _cut(unit):
                n += 1
                sents.append(Sentence(f"S{n}", text))
        chunks.append(Chunk(len(chunks), title, tuple(sents)))
    return chunks


def numbered(chunks: list[Chunk]) -> str:
    """Chunks -> the text of policy.txt and of the Stage 1 user part."""
    blocks: list[str] = []
    for c in chunks:
        lines = [f"# {c.title}"] if c.title else []
        lines += [f"[{s.id}] {s.text}" for s in c.sentences]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n" if blocks else ""
