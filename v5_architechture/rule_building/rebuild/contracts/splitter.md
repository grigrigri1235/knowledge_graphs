# splitter

Cuts the policy text into chunks and gives every sentence a global id `S1, S2, …`. Pure code, no model.
Files: `predicate_correctness/v5/splitter.py`. Stdlib only.

## Interface

```python
@dataclass(frozen=True)
class Sentence:
    id: str            # "S1", "S2", ... over the whole policy
    text: str

@dataclass(frozen=True)
class Chunk:
    index: int         # 0-based, in policy order
    title: str         # heading text without `#`; "" for a chunk with no heading
    sentences: tuple[Sentence, ...]

    @property
    def id(self) -> str: ...                    # "C" + str(index + 1), e.g. "C7"  [S26]
    @property
    def sentence_ids(self) -> tuple[str, ...]: ...   # ids of `sentences`, policy order  [S26]

def split(policy_text: str) -> list[Chunk]: ...
def numbered(chunks: list[Chunk]) -> str: ...
```

- `split`: policy text → chunks with global sentence ids.
- `numbered`: chunks → the text of `policy.txt` and of the Stage 1 user part; works for a one-chunk list.

## Behavior

Words: "line" = text between `\n`; "blank" = empty after strip; "list item" = a line whose stripped start is `-`, `*`, `+`, `\d+.` or `\d+)` followed by a space.

| # | Rule | Source |
|---|---|---|
| B1 | Heading mode 1: if any line matches `^#{1,6}\s+\S`, every such line starts a chunk. Title = line without the `#`s, stripped. Text before the first heading is its own chunk with `title=""` (kept only when it has non-blank text). Documented limit: a title is never a rule source. [A1-X36] | F4.1, G4.14 |
| B2 | Heading mode 2: only when mode 1 finds no `#` line. A heading-like line starts a chunk; its stripped text is the title. A line is heading-like when all hold: not blank; not a list item; at most 10 words (`_MAX_HEADING_WORDS = 10`, split on whitespace); does not end with `.`, `?`, `!`, `,` or `;`; the line before it is blank or it is the first line. The full test is not in the spec. Documented limit: a title is never a rule source. [A1-X36] `[lead recommendation: last three tests]` | F4.2, F4.4 |
| B3 | Paragraph mode: only when modes 1 and 2 find no heading. Each blank-line-separated block is one chunk with `title=""`. | F4.3 |
| B4 | A heading line is a title, never a sentence. It gets no sentence id. | F4.8 |
| B5 | Inside a chunk, text becomes units. A list item is its own unit. A run of plain (non-list, non-blank) lines is one unit, lines joined with one space. A blank line ends a unit. A `\d+.` or `\d+)` line is a list item when the line before is blank or a heading, or is a numbered item or its continuation, or is a `-`/`*`/`+` item or its continuation whose stripped text ends with `.`, `?`, `!` or `:`, or is a plain line or its continuation whose stripped text ends with `:` [SC-O5-6]. Otherwise it is a continuation (B6). The first line of a chunk body counts as after a blank line. [AR-splitter-1] Test: `- The fee is` / `25. Refunds ...` keeps `25.` in the sentence. [A1-X35] | F4.6 |
| B6 | A list item that runs over lines keeps all its words: a line that follows a list item or its continuation, with no blank line between, and is not itself a list item or heading, is appended to that item with one space. `"- You may refund at most"` + `"50."` → one unit `"You may refund at most 50."`, and the `50` is kept. | F4.10 |
| B7 | Each unit is cut at sentence ends: `.`, `?` or `!` (plus any closing quote or bracket right after) followed by whitespace, with more text after. The list marker stays out of the sentence text: `"- Cancel."` → `"Cancel."`. A unit with no cut is one sentence. | F4.6 |
| B8 | No cut after an abbreviation. The list, matched case-sensitively as the whole token before the period: `e.g.`, `i.e.`, `etc.`, `vs.`, `Mr.`, `Mrs.`, `Ms.`, `Dr.`, `No.`, `St.`. Lower-case `no.` does cut. Limit: `No.` at a sentence start does not cut. | F4.7, G4.14 |
| B9 | No cut after an initial: a single capital letter then `.` (`J. Smith`, `Dr. A. Lee`). | F4.7, G4.14 |
| B10 | No cut inside a decimal number: `3.5` has no space after the period, so it is not a cut. `"costs 3. Then"` does cut (period then space). | F4.7 |
| B11 | `"The answer is no. Cancel only with consent."` on one line → two sentences with consecutive ids. | F4.11 |
| B12 | Sentence ids count across the whole policy, chunk after chunk, in order: first sentence `S1`, no gaps, no reuse. Ids are never reset per chunk. | F4.5 |
| B13 | Nothing is cut out. Concatenating, in order, every chunk title and every sentence text, then removing all whitespace, equals the policy text minus whitespace, minus `#` heading marks and minus list markers. | F4.9 |
| B14 | Sentence text is stripped of leading and trailing whitespace; inner runs of whitespace within a unit become one space (needed because of line joins). Markdown inside text (`**x**`, backticks) is kept. | F4.9 |
| B15 | A chunk with a title and no sentences stays in the list with `sentences=()`. `stage1` makes no model call for it and it is not lost. | G4.1, F2.11 |
| B16 | Empty or all-blank `policy_text` → `[]`. Zero sentences overall is valid output here; `build` exits 6. | G4.1 |
| B17 | `\r\n` and `\r` are read as `\n`. Tabs count as whitespace. | lead |
| B18 | `split` is deterministic and has no state. `index` = position in the returned list. | F2.11 |
| B19 | `numbered(chunks)`: for each chunk in order, if `title` is non-empty one line `# <title>`; then one line per sentence `[S<n>] <text>`; a blank line between chunks; text ends with one `\n`. `numbered([])` → `""`. Used for `policy.txt` and the chunk text of the Stage 1 prompt. | F2.11, G5.11, G4.4 [lead: format] |
| B20 | The airline policy `# Airline Agent Policy` is a `#` heading, so it starts chunk 0 with title `Airline Agent Policy`; its first sentence is `The current time is 2024-05-15 15:00:00 EST.` (No `.` occurs before `EST.`, so the line is one sentence.) [A1-X37] | F4.1, tau data |

Example (`numbered`):
```
# Airline Agent Policy
[S1] The current time is 2024-05-15 15:00:00 EST.
[S2] As an airline agent, you can help users book, modify, or cancel flight reservations.

# Cancel flights
[S3] The answer is no.
[S4] Cancel only with consent.
```

## Files

| File | Read/Write | Shape |
|---|---|---|
| `policy.txt` in the run's `compiled/` folder | written by `build` from `numbered(split(text))` | the text above. `splitter` itself reads and writes no file. |

## Errors and exit codes

| Error | When |
|---|---|
| `TypeError` | `policy_text` is not `str` |

No exit codes. Input that cannot be split gives `[]`, not an error.

## Not in scope

| Item | Module |
|---|---|
| Reading the policy file | `envload` |
| Model calls per chunk, skip of empty chunks, lost chunks | `stage1` |
| Writing `policy.txt` | `build` |
| Checking cited sentence ids exist (F4.46, F4.106) | `draft_checks`, `stage2` |
| Prompt text around the chunk | `stage1` |

## Seam requests: settled by S26

- `Chunk.id` and `Chunk.sentence_ids` are derived properties. `numbered(chunks)` format stays as in B19; `stage1` uses it as is. `[S26]`
- Open, none from the seam judge. Doubts: B2 (heading-like test) and B19 (line format) are lead choices; `stage1` and `stage2` must parse ids as `S<digits>`.

covers: F4.1, F4.2, F4.3, F4.4, F4.5, F4.6, F4.7, F4.8, F4.9, F4.10, F4.11, F2.11
