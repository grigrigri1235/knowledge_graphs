# Cases: splitter

Contract: `RB/contracts/splitter.md`. Facts: F4.1-F4.11, F2.11 (B rows also cite G4.1, G4.14, G5.11, G4.4; traced where a case exists).
Public names: `split`, `numbered`, `Chunk` (`index`, `title`, `sentences`, `.id`, `.sentence_ids`), `Sentence` (`id`, `text`).

## Fixtures

Notation. Input strings are Python literals (`\n`, `\t`, `\r` are real escapes). `shape(chunks)` means
`[(c.title, [s.text for s in c.sentences]) for c in chunks]`. `ids(chunks)` means the flat list of every `s.id` in order.
Unless a case says otherwise, only `shape` is compared, and `ids` is checked to be `S1..Sn` with no gap (B12).
Writers may use their own helper; they must not weaken the expected values.

| name | value |
|---|---|
| `AIRLINE` | `"# Airline Agent Policy\nThe current time is 2024-05-15 15:00:00 EST.\nAs an airline agent, you can help users book, modify, or cancel flight reservations.\n"` |
| `TWO_HEADINGS` | `"# Fees\nThe fee is 5.\nRefunds are rare.\n\n# Cancel flights\nThe answer is no. Cancel only with consent.\n"` |
| `MIXED` | `"Intro text here.\n\n# Fees\nThe fee is 3.5 dollars. Refunds:\n- Cancel e.g. today.\n- Ask Mr. Lee\nnow.\n\n## Empty\n"` |
| `MIXED_SHAPE` | `[("", ["Intro text here."]), ("Fees", ["The fee is 3.5 dollars.", "Refunds:", "Cancel e.g. today.", "Ask Mr. Lee now."]), ("Empty", [])]` |
| `HAND` | `Chunk(index=0, title="Cancel", sentences=(Sentence("S7", "Do it."), Sentence("S8", "Now.")))` |

## Cases

### Chunking by `#` headings (mode 1)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-1 | B1 | `split(TWO_HEADINGS)` | shape = `[("Fees", ["The fee is 5.", "Refunds are rare."]), ("Cancel flights", ["The answer is no.", "Cancel only with consent."])]` | F4.1 |
| SPL-2 | B1 | `split("# A\nOne.\n## B\nTwo.\n### C\nThree.")` | titles `["A","B","C"]`; sentences `["One."]`, `["Two."]`, `["Three."]` | F4.1 |
| SPL-3 | B1 | `split("###### Six\nBody.")` (six hashes) | shape = `[("Six", ["Body."])]` | F4.1 |
| SPL-4 | B1 | `split("#   Spaced   title  \nBody.")` | shape = `[("Spaced   title", ["Body."])]` (title = line without `#`s, stripped; inner spaces untouched) | F4.1 |
| SPL-5 | B1 | `split("#\tTabbed\nBody.")` | shape = `[("Tabbed", ["Body."])]` | F4.1, B17 |
| SPL-6 | B1 | `split("Preface line.\n\n# Fees\nBody.")` | shape = `[("", ["Preface line."]), ("Fees", ["Body."])]`; chunk 0 `.id == "C1"`, chunk 1 `.id == "C2"` | F4.1 |
| SPL-7 | B1 | `split("\n  \n# Fees\nBody.")` (only blank text before first heading) | shape = `[("Fees", ["Body."])]`; no empty first chunk; the `Fees` chunk has `index == 0` | F4.1, F2.11 |
| SPL-8 | B1 | `split("#hashtag is fun.\n\nSecond para.")` (`#` without a following space is not a heading) | shape = `[("", ["#hashtag is fun."]), ("", ["Second para."])]` | F4.1 |
| SPL-9 | B1, B2 | `split("Fees\nText.\n\n# Real\nBody.")` (a `#` line exists, so the heading-like line `Fees` is not a heading) | shape = `[("", ["Fees Text."]), ("Real", ["Body."])]` | F4.1, F4.2 |
| SPL-10 | B20 | `split(AIRLINE)` | shape = `[("Airline Agent Policy", ["The current time is 2024-05-15 15:00:00 EST.", "As an airline agent, you can help users book, modify, or cancel flight reservations."])]` | F4.1 |
| SPL-11 | B4 | `split(TWO_HEADINGS)` | no sentence text equals or contains `"Fees"` as a title line: `"Fees" not in [s.text for c in chunks for s in c.sentences]`; likewise `"Cancel flights"` | F4.8 |
| SPL-12 | B4, B12 | `split("# A\nOne.\n# B\nTwo.")` | ids = `["S1","S2"]`: the heading `B` consumed no id | F4.8, F4.5 |

### Chunking by heading-like lines (mode 2)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-13 | B2 | `split("Refunds\nYou may refund.\n\nCancellation\nCancel only with consent.")` | shape = `[("Refunds", ["You may refund."]), ("Cancellation", ["Cancel only with consent."])]` | F4.2 |
| SPL-14 | B2 | `split("One two three four five six seven eight nine ten\nBody text.")` (exactly 10 words) | shape = `[("One two three four five six seven eight nine ten", ["Body text."])]` | F4.4 |
| SPL-15 | B2, B3 | `split("One two three four five six seven eight nine ten eleven\nBody text.")` (11 words: not heading-like; falls to paragraph mode) | shape = `[("", ["One two three four five six seven eight nine ten eleven Body text."])]` | F4.4, F4.3 |
| SPL-16 | B2 | `split("Fees:\nBody text.")` (`:` is not an excluded end) | shape = `[("Fees:", ["Body text."])]` | F4.2 |
| SPL-17 | B2, B3 | `split("Fees.\nBody text.")` (ends with `.`) | one chunk, title `""`; sentences `["Fees.", "Body text."]` | F4.2 |
| SPL-18 | B2, B3 | `split("Fees?\nBody.")` | one chunk, title `""`; sentences `["Fees?", "Body."]` | F4.2 |
| SPL-19 | B2, B3 | `split("Fees!\nBody.")` | one chunk, title `""`; sentences `["Fees!", "Body."]` | F4.2 |
| SPL-20 | B2, B3 | `split("Fees,\nBody.")` | one chunk, title `""`; sentences `["Fees, Body."]` | F4.2 |
| SPL-21 | B2, B3 | `split("Fees;\nBody.")` | one chunk, title `""`; sentences `["Fees; Body."]` | F4.2 |
| SPL-22 | B2 | `split("A\nB\nBody.")` (`B` follows a non-blank line) | shape = `[("A", ["B Body."])]` | F4.2 |
| SPL-23 | B2 | `split("Fees\n- Pay now.\n- Refund.")` | shape = `[("Fees", ["Pay now.", "Refund."])]` | F4.2, F4.6 |
| SPL-24 | B2, B3 | `split("- Fees\n\n- Pay.")` (list item is never heading-like) | shape = `[("", ["Fees"]), ("", ["Pay."])]` | F4.2, F4.3 |
| SPL-25 | B2, B3 | `split("\n1. Fees\n\nBody.")` (leading blank line, so `1.` is a list item under B5 too) | shape = `[("", ["Fees"]), ("", ["Body."])]` | F4.2 |
| SPL-26 | B2 | `split("Intro.\nFees\nText.")` (`Fees` follows a non-blank line, so no heading) | shape = `[("", ["Intro.", "Fees Text."])]` | F4.2 |
| SPL-27 | B2 | `split("Refunds\nYou may refund.\n\nCancellation")` (last heading-like line has nothing after it) | shape = `[("Refunds", ["You may refund."]), ("Cancellation", [])]` | F4.2, F4.8 |
| SPL-28 | B2, B4 | `split("Refunds\nYou may refund.")` | title `"Refunds"` is not in any sentence; ids `["S1"]` | F4.8 |

### Paragraph mode (mode 3)

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-29 | B3 | `split("First para sentence.\nmore words.\n\nSecond para.")` | shape = `[("", ["First para sentence.", "more words."]), ("", ["Second para."])]`; ids `S1,S2,S3` | F4.3 |
| SPL-30 | B3 | `split("One.\n\n\n\nTwo.")` (many blank lines) | shape = `[("", ["One."]), ("", ["Two."])]` | F4.3 |
| SPL-31 | B3 | `split("One.\n \t \nTwo.")` (a blank line holding spaces and a tab separates) | shape = `[("", ["One."]), ("", ["Two."])]` | F4.3 |
| SPL-32 | B3 | `split("\n\nOne.\n\n")` (leading and trailing blanks) | shape = `[("", ["One."])]` | F4.3 |
| SPL-33 | B3 | `split("Just one sentence.")` | shape = `[("", ["Just one sentence."])]`; `chunk.id == "C1"` | F4.3 |
| SPL-34 | B3 | `split("Intro.\n- A.\n- B.\n\nNext.")` | shape = `[("", ["Intro.", "A.", "B."]), ("", ["Next."])]` | F4.3, F4.6 |

### Units, list items, continuation

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-35 | B5, B7 | `split("# T\n- Cancel.\n- Refund.")` | sentences `["Cancel.", "Refund."]` (marker not in text) | F4.6 |
| SPL-36 | B7 | `split("# T\n- Cancel.")` | sentences `["Cancel."]` | F4.6 |
| SPL-37 | B5 | `split("# T\n* Star item.\n+ Plus item.")` | sentences `["Star item.", "Plus item."]` | F4.6 |
| SPL-38 | B5 | `split("# T\n1. First step.\n2. Second step.")` | sentences `["First step.", "Second step."]` | F4.6 |
| SPL-39 | B5 | `split("# T\n1) First step.\n2) Second step.")` | sentences `["First step.", "Second step."]` | F4.6 |
| SPL-40 | B5 | `split("# T\n   - Indented item.")` (marker found after strip) | sentences `["Indented item."]` | F4.6 |
| SPL-41 | B5 | `split("# T\n-Cancel.")` (no space after `-`: not a list item) | sentences `["-Cancel."]` | F4.6 |
| SPL-42 | B5 | `split("# T\nPlain one\nplain two.")` (plain run joins with one space) | sentences `["Plain one plain two."]` | F4.6 |
| SPL-43 | B5 | `split("# T\nIntro line.\n- Item.\nAfter.")` | sentences `["Intro line.", "Item.", "After."]`; `Item.` and `After.` are separate ids; no word lost | F4.6 |
| SPL-44 | B5 | `split("# T\n- Item one\n\nPlain text.")` (blank line ends the unit; no continuation across a blank) | sentences `["Item one", "Plain text."]` | F4.6 |
| SPL-45 | B5 | `split("Intro.\nThe fee is\n25. Refunds are allowed.")` (`25.` follows a plain line, so it is not a list item) | sentences `["Intro.", "The fee is 25.", "Refunds are allowed."]`; the digits `25` are in the output | F4.6 |
| SPL-46 | B5 | `split("# T\n\n25. Refunds are allowed.")` (`25.` after a blank line is a list item) | sentences `["Refunds are allowed."]` | F4.6 |
| SPL-47 | B5 | `split("# T\n25. Refunds are allowed.")` (`25.` right after a heading is a list item) | sentences `["Refunds are allowed."]` | F4.6 |
| SPL-48 | REMOVED: B5 rule text and its own `- The fee is` / `25. Refunds` example disagree on a numbered line right after a list item; amendment requested (see Review). | | | F4.6 |
| SPL-49 | B6 | `split("# T\n- You may refund at most\n50.")` | sentences `["You may refund at most 50."]`; the `50` is kept | F4.10 |
| SPL-50 | B6 | `split("# T\n- A thing\n  continues here.\n- Next.")` | sentences `["A thing continues here.", "Next."]` | F4.10 |
| SPL-51 | B6 | `split("# T\n- You may refund at most\n  two bags\n  per trip.")` (two continuation lines) | sentences `["You may refund at most two bags per trip."]` | F4.10 |
| SPL-52 | B6, B7 | `split("# T\n- Item one.\nNext.")` (continuation then cut) (changed per D-splitter-1 ruling) | sentences `["Item one.", "Next."]` | F4.10 |
| SPL-126 | B6, B4 | `split("# T\n- Item one\n# Next\nBody.")` (a heading ends a list item; it is not appended) | shape = `[("T", ["Item one"]), ("Next", ["Body."])]` | F4.10, F4.8 |
| SPL-53 | B6 | `split("# T\n1. You may refund at most\n50.")` | sentences `["You may refund at most 50."]` | F4.10 |

### Sentence cuts

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-54 | B7 | `split("Is it ok? Yes! Done.")` | sentences `["Is it ok?", "Yes!", "Done."]` | F4.6 |
| SPL-55 | B7 | `split('He said "stop." Then left.')` | sentences `['He said "stop."', 'Then left.']` | F4.6 |
| SPL-56 | B7 | `split("Cancel (see fees.) Then pay.")` | sentences `["Cancel (see fees.)", "Then pay."]` | F4.6 |
| SPL-57 | B7 | `split("See www.example.com now.")` (no whitespace after the inner period) | sentences `["See www.example.com now."]` | F4.6 |
| SPL-58 | B7 | `split("# T\nDone.   ")` (end of text, no more text after the period) | sentences `["Done."]` | F4.6 |
| SPL-59 | B7 | `split("# T\nNo end punctuation here")` (needs `# T`: alone the line is heading-like under B2) | sentences `["No end punctuation here"]` | F4.6 |
| SPL-60 | B7 | `split("Really?Yes.")` (no whitespace) | sentences `["Really?Yes."]` | F4.6 |
| SPL-61 | B8 | `split("Use e.g. a card.")` | sentences `["Use e.g. a card."]` | F4.7 |
| SPL-62 | B8 | `split("Pay, i.e. in cash.")` | sentences `["Pay, i.e. in cash."]` | F4.7 |
| SPL-63 | B8 | `split("Cards, cash, etc. Then pay.")` (`etc.` never cuts, even at a real end) | sentences `["Cards, cash, etc. Then pay."]` | F4.7 |
| SPL-64 | B8 | `split("Gold vs. silver fares.")` | one sentence, same text | F4.7 |
| SPL-65 | B8 | `split("Ask Mr. Lee today.")` | one sentence, same text | F4.7 |
| SPL-66 | B8 | `split("Ask Mrs. Lee today.")` | one sentence, same text | F4.7 |
| SPL-67 | B8 | `split("Ask Ms. Lee today.")` | one sentence, same text | F4.7 |
| SPL-68 | B8 | `split("Ask Dr. Lee today.")` | one sentence, same text | F4.7 |
| SPL-69 | B8 | `split("Gate No. 5 is open.")` | one sentence, same text | F4.7 |
| SPL-70 | B8 | `split("Go to St. Louis today.")` | one sentence, same text | F4.7 |
| SPL-71 | B8 | `split("The answer is no. Cancel only with consent.")` (lower-case `no.` cuts) | sentences `["The answer is no.", "Cancel only with consent."]` | F4.7, F4.11 |
| SPL-72 | B8 | `split("No. Cancel it.")` (documented limit: `No.` at start does not cut) | sentences `["No. Cancel it."]` | F4.7 |
| SPL-73 | B8 | `split("Ask mr. Lee today.")` (case-sensitive list; lower-case `mr.` cuts) | sentences `["Ask mr.", "Lee today."]` | F4.7 |
| SPL-74 | B8 | `split("Call Adr. Then wait.")` (whole-token match; `Adr.` is not `Dr.`) | sentences `["Call Adr.", "Then wait."]` | F4.7 |
| SPL-75 | B8 | `split("# T\nSee e.g.\nfees.")` (abbreviation at a line join) | sentences `["See e.g. fees."]` | F4.7 |
| SPL-76 | B9 | `split("Ask J. Smith today.")` | one sentence, same text | F4.7 |
| SPL-77 | B9 | `split("Ask Dr. A. Lee today.")` | one sentence, same text | F4.7 |
| SPL-78 | B9 | `split("Ask j. Smith today.")` (lower-case letter is not an initial) | sentences `["Ask j.", "Smith today."]` | F4.7 |
| SPL-79 | B10 | `split("It costs 3.5 dollars.")` | one sentence, same text | F4.7 |
| SPL-80 | B10 | `split("Use version 2.0.1 now.")` | one sentence, same text | F4.7 |
| SPL-81 | B10 | `split("It costs 3. Then it ends.")` (period then space cuts) | sentences `["It costs 3.", "Then it ends."]` | F4.7 |
| SPL-128 | B7 | `split("Wait... Then go.")` (only the last `.` has whitespace after it) | sentences `["Wait...", "Then go."]` | F4.6 |
| SPL-129 | B7 | `split("Really?! Yes.")` (`?` is followed by `!`, not whitespace) | sentences `["Really?!", "Yes."]` | F4.6 |
| SPL-127 | B9 | `split("Plan B. Next step.")` (literal B9: single capital then `.` does not cut) | sentences `["Plan B. Next step."]` | F4.7 |
| SPL-82 | B11 | `split("The answer is no. Cancel only with consent.")` (one line) | two sentences `["The answer is no.", "Cancel only with consent."]`, ids `["S1","S2"]` | F4.11 |

### Ids, `Chunk` properties, order

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-83 | B12 | `split(TWO_HEADINGS)` | ids `["S1","S2","S3","S4"]`; chunk 1 first sentence id is `"S3"` (not reset to `S1`) | F4.5 |
| SPL-84 | B12 | `split(MIXED)` | ids `["S1".."S5"]` in order, no gap, no repeat | F4.5 |
| SPL-85 | B12 | a policy of 12 one-line `#` sections, each with one sentence (`"# H{i}\nS text {i}."`) | last id is `"S12"`; ids in order, no reuse (checks numeric, not string, order) | F4.5 |
| SPL-86 | B15, B12 | `split("# A\n# B\nText.")` | shape = `[("A", []), ("B", ["Text."])]`; ids `["S1"]`; chunk 0 has `sentences == ()` | F2.11 |
| SPL-87 | B1 | `split(TWO_HEADINGS)` | `[c.index for c in chunks] == [0, 1]`; `[c.id for c in chunks] == ["C1", "C2"]`; `[c.sentence_ids for c in chunks] == [("S1","S2"), ("S3","S4")]` | F2.11 |
| SPL-88 | B1 | `Chunk(index=6, title="", sentences=()).id` | `"C7"` | F2.11 |
| SPL-89 | B1 | `Chunk(index=0, title="", sentences=()).id` | `"C1"` | F2.11 |
| SPL-90 | B1 | `HAND.sentence_ids` | `("S7", "S8")` (a tuple, in order) | F2.11 |
| SPL-91 | B1 | `Chunk(index=0, title="T", sentences=()).sentence_ids` | `()` | F2.11 |
| SPL-92 | B1 | `HAND.title = "x"` and `Sentence("S1","a").text = "b"` | raises `dataclasses.FrozenInstanceError` each time | F2.11 |
| SPL-93 | B1 | `split(TWO_HEADINGS)[0].sentences` | is a `tuple` of `Sentence`; each has `.id` and `.text` strings | F2.11 |

### Nothing lost, whitespace, line endings

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-94 | B13 | `split(MIXED)` | shape = `MIXED_SHAPE` | F4.9 |
| SPL-95 | B13 | `split(MIXED)` | `"".join(c.title + "".join(s.text for s in c.sentences) for c in chunks)` with all whitespace removed equals `"Introtexthere." + "Fees" + "Thefeeis3.5dollars." + "Refunds:" + "Cancele.g.today." + "AskMr.Leenow." + "Empty"` joined, i.e. `"Introtexthere.FeesThefeeis3.5dollars.Refunds:Cancele.g.today.AskMr.Leenow.Empty"` | F4.9 |
| SPL-96 | B13 | `split(AIRLINE)` | the same concatenation with whitespace removed equals `AIRLINE` with whitespace and the leading `#` removed | F4.9 |
| SPL-97 | B13 | `split("# T\n- You may refund at most\n50.\n- Ask Dr. Lee.")` | no word is lost: whitespace-free concatenation of title and sentences = `"TYoumayrefundatmost50.AskDr.Lee."` | F4.9, F4.10 |
| SPL-98 | B14 | `split("# T\nHello    world\t again.  ")` | sentences `["Hello world again."]` (inner runs become one space, ends stripped) | F4.9 |
| SPL-99 | B14 | `split("# T\n   line one  \n   line two.   ")` | sentences `["line one line two."]` | F4.9 |
| SPL-100 | B14 | `split("# T\nUse **bold** and `code` here.")` | sentences `["Use **bold** and `code` here."]` (markdown kept) | F4.9 |
| SPL-101 | B14 | `split("# Café\nNaïve résumé. Über alles!")` | shape = `[("Café", ["Naïve résumé.", "Über alles!"])]` | F4.9 |
| SPL-102 | B17 | `split("# T\r\nOne.\r\nTwo.")` | shape = `[("T", ["One.", "Two."])]` | F4.9 |
| SPL-103 | B17 | `split("# T\rOne.\rTwo.")` (bare `\r`) | shape = `[("T", ["One.", "Two."])]` | F4.9 |
| SPL-104 | B17 | `split("# T\n\t- Tabbed item.")` | sentences `["Tabbed item."]` | F4.6 |
| SPL-105 | B17 | `split("One.\r\n\r\nTwo.")` (CRLF blank line separates paragraphs) | shape = `[("", ["One."]), ("", ["Two."])]` | F4.3 |

### Empty, determinism, errors

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-106 | B15 | `split("# Only title")` | shape = `[("Only title", [])]`; `sentences == ()`; the chunk is kept | F2.11 |
| SPL-107 | B16 | `split("")` | `[]` | F2.11 |
| SPL-108 | B16 | `split("   \n\n \t\n")` | `[]` | F2.11 |
| SPL-109 | B16, B17 | `split("\r\n\r\n")` | `[]` | F2.11 |
| SPL-110 | B18 | `split(MIXED) == split(MIXED)` (called twice) | `True`; also a third call after `split(AIRLINE)` still equals the first | F2.11 |
| SPL-111 | B18 | `chunks = split(TWO_HEADINGS)` | `[c.index for c in chunks] == list(range(len(chunks)))` | F2.11 |
| SPL-112 | err | `split(None)` | raises `TypeError` | F2.11 |
| SPL-113 | err | `split(b"# T\nOne.")` (bytes) | raises `TypeError` | F2.11 |
| SPL-114 | err | `split(["# T"])` and `split(5)` | each raises `TypeError` | F2.11 |

### `numbered`

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| SPL-115 | B19 | `numbered(split(AIRLINE))` | `"# Airline Agent Policy\n[S1] The current time is 2024-05-15 15:00:00 EST.\n[S2] As an airline agent, you can help users book, modify, or cancel flight reservations.\n"` | F2.11 |
| SPL-116 | B19 | `numbered(split("# Airline Agent Policy\nThe current time is 2024-05-15 15:00:00 EST.\nAs an airline agent, you can help users book, modify, or cancel flight reservations.\n\n# Cancel flights\nThe answer is no. Cancel only with consent."))` | `"# Airline Agent Policy\n[S1] The current time is 2024-05-15 15:00:00 EST.\n[S2] As an airline agent, you can help users book, modify, or cancel flight reservations.\n\n# Cancel flights\n[S3] The answer is no.\n[S4] Cancel only with consent.\n"` | F2.11 |
| SPL-117 | B19 | `numbered([HAND])` (one chunk, hand-built ids `S7`, `S8`) | `"# Cancel\n[S7] Do it.\n[S8] Now.\n"` (uses each sentence's own id) | F2.11 |
| SPL-118 | B19 | `numbered(split("Just one sentence."))` (title `""`) | `"[S1] Just one sentence.\n"` (no `# ` line) | F2.11 |
| SPL-119 | B19 | `numbered([])` | `""` | F2.11 |
| SPL-120 | B19 | `numbered(split("# A\n# B\nText."))` (title-only chunk) | `"# A\n\n# B\n[S1] Text.\n"` | F2.11 |
| SPL-121 | B19 | `numbered(split("One.\n\nTwo."))` (two untitled chunks) | `"[S1] One.\n\n[S2] Two.\n"` | F2.11 |
| SPL-122 | B19 | `numbered(split(MIXED))` | exactly `"[S1] Intro text here.\n\n# Fees\n[S2] The fee is 3.5 dollars.\n[S3] Refunds:\n[S4] Cancel e.g. today.\n[S5] Ask Mr. Lee now.\n\n# Empty\n"` | F2.11 |
| SPL-123 | B19 | `numbered(split(TWO_HEADINGS))` | result ends with exactly one `"\n"` (`endswith("\n")` and not `endswith("\n\n")`) | F2.11 |
| SPL-124 | B19 | `numbered(chunks)` for `chunks = split(MIXED)`, called twice | equal strings; `chunks` unchanged (`chunks == split(MIXED)`) | F2.11 |
| SPL-125 | B19, B12 | every line of `numbered(split(MIXED))` that starts with `[` | matches `^\[S\d+\] .+$` (downstream parses ids as `S<digits>`) | F2.11 |

## Trace

F4.1 -> SPL-1, SPL-2, SPL-3, SPL-4, SPL-5, SPL-6, SPL-7, SPL-8, SPL-9, SPL-10
F4.2 -> SPL-9, SPL-13, SPL-16, SPL-17, SPL-18, SPL-19, SPL-20, SPL-21, SPL-22, SPL-23, SPL-24, SPL-25, SPL-26, SPL-27
F4.3 -> SPL-15, SPL-24, SPL-29, SPL-30, SPL-31, SPL-32, SPL-33, SPL-34, SPL-105
F4.4 -> SPL-14, SPL-15
F4.5 -> SPL-12, SPL-83, SPL-84, SPL-85
F4.6 -> SPL-23, SPL-34 to SPL-47 (SPL-48 removed), SPL-54 to SPL-60, SPL-104, SPL-128, SPL-129
F4.7 -> SPL-61 to SPL-81, SPL-127
F4.8 -> SPL-11, SPL-12, SPL-27, SPL-28, SPL-126
F4.9 -> SPL-94 to SPL-103
F4.10 -> SPL-49, SPL-50, SPL-51, SPL-52, SPL-53, SPL-97, SPL-126
F4.11 -> SPL-71, SPL-82
F2.11 -> SPL-7, SPL-86 to SPL-93, SPL-106 to SPL-125
G4.1 (cited by B15/B16) -> SPL-86, SPL-106, SPL-107, SPL-108, SPL-109
G4.14 (cited by B1/B8/B9) -> SPL-72, SPL-76, SPL-77, SPL-127
G5.11, G4.4 (cited by B19) -> SPL-115, SPL-116 (format only)

## Questions

1. B2: text before the first heading-like line in mode 2 (e.g. `"Intro.\n\nFees\nBody."`). B1 keeps a `title=""` preamble chunk for mode 1; B2 says nothing. Likely the same, but not fixed. No case written.
2. B5 vs its own test: `- The fee is` / `25. Refunds ...` is said to keep `25.`, but `25.` follows a list item, and B5 says a numbered line after a list item is a list item. The two lines disagree. SPL-45 uses a plain line before `25.` instead. SPL-48 pins the "after a list item" rule as B5 states it.
3. B9: `Plan B. Next step.` has a single capital then `.`, so by B9 it does not cut. Probably unintended, but literal. No case written.
4. B6 vs B5: a numbered line right after a continuation line (`- Item` / `more` / `3. x.`) is neither clearly a list item nor a continuation. No case written.
5. B1: closing hashes (`# Title #`) and trailing spaces: the contract strips only the leading `#`s. No case written.
6. B19: a hand-built chunk with `title=""` and `sentences=()` has no defined output. No case written.
7. B7: `?!`, `...` and a cut before a lower-case word are not specified. No case written.

## Not yet covered

None beyond the Questions.

## Review (Opus)

Counts: fixed 4, added 4, removed 1. Total live cases 128 (SPL-1..129, SPL-48 removed).

- SPL-25 fixed: input now starts with `\n`. A numbered first line of the policy has no "line before", so B5 does not say if `1.` is stripped.
- SPL-48 removed: see amendment request below. SPL-45, SPL-46, SPL-47 stay; both readings agree on them.
- SPL-58 fixed: prefixed `# T\n`. B2 does not say if the end test runs on the stripped line, so `Done.   ` alone could be heading-like.
- SPL-59 fixed: prefixed `# T\n`. Alone, `No end punctuation here` is heading-like under B2 (4 words, first line, no excluded end), so the old expectation was wrong.
- SPL-126 added: B6, a heading line ends a list item.
- SPL-127 added: B9 literal, `Plan B. Next step.` is one sentence. Pins the contract as written; see Q3.
- SPL-128 added: B7, `...` cuts once, after the last `.`.
- SPL-129 added: B7, `?!` cuts once, after `!`.

Ruling on designer doubt 1 (B5). The rule text and its example contradict each other. The facts back the example: the council finding A1-F20 cites F4.9 and F4.10 and wants a wrapped `25.` kept. The rule text's "or a list item" clause undoes that. But dropping the clause outright would make `1. x.` / `2. y.` one unit, which breaks SPL-38 and SPL-39. So the contract needs a new rule, not a pick.

Amendment request (lead files in `RB/p2/g1/amendment_requests.md`):
> splitter B5. The rule "a `\d+.`/`\d+)` line is a list item only when the line before is blank, a heading or a list item" contradicts its own test (`- The fee is` / `25. Refunds ...` keeps `25.`), because `- The fee is` is a list item. A1-F20 (F4.9, F4.10) wants the example. Proposed text: "A `\d+.` or `\d+)` line is a list item when the line before is blank or a heading, or when the line before is a list item or its continuation whose stripped text ends with `.`, `?`, `!` or `:`. Otherwise it is a continuation (B6). The first line of the policy counts as after a blank line." Effects: `- The fee is` / `25. Refunds` → continuation (example holds); `1. First step.` / `2. Second step.` → two items (SPL-38/39 hold); `- Item.` / `3. Next.` → two items. Cost: an unpunctuated numbered list (`1. First step` / `2. Second step`) joins into one unit. Alternative: list item when the line before is a numbered item, continuation when it is a `-`/`*`/`+` item; this keeps unpunctuated numbered lists but joins `- Item.` / `3. Next.`. Either way, restore SPL-48 with the ruled outcome. Blocks: SPL-48 only. Does not change what the guard blocks or allows; it changes which sentence ids exist, so rule sources in Stage 1.

## Questions (Opus)

- Q: B5, is a `\d+.` line that is the first line of the policy (no line before) a list item? (blocks: none; SPL-25 now avoids it.) Folded into the amendment text above. No change to guard, cost or run shape.
- Q: B2, in mode 2, is text before the first heading-like line its own `title=""` chunk as in B1? Likely yes, by analogy. (blocks: none; no case.) No change to guard, cost or run shape.
- Q: B9, `Plan B. Next step.` stays one sentence by the literal rule. If the main session wants it cut, SPL-127 flips. Costs at most a merged sentence id; no guard change.
- Q: B1, closing hashes `# Title #`: is the title `Title` or `Title #`? (blocks: none.) No case.
- Q: B19, a chunk with `title=""` and `sentences=()` (only hand-built; `split` never makes one) has no defined output. (blocks: none.)
- Q: B2, are the end-character tests run on the stripped line? (blocks: none; SPL-58 now avoids it.)
- Numbered line right after a B6 continuation (`- Item` / `more` / `3. x.`): covered by the amendment text; no case until ruled.

## Session C additions (AR-splitter-1, B5)
| id | rule | input | expected | fact |
|---|---|---|---|---|
| SPL-48 | B5 | `split("# T\n- The fee is\n25. Refunds are allowed.")` | sentences `["The fee is 25.", "Refunds are allowed."]` (restored) | F4.6, F4.10 |
| SPL-130 | B5 | `split("# T\n1. First step\n2. Second step")` | sentences `["First step", "Second step"]` | F4.6 |
| SPL-131 | B5 | `split("# T\n- Item.\n3. Next.")` | sentences `["Item.", "Next."]` | F4.6 |
| SPL-132 | B5 | `split("# T\n- You may refund\nat most\n4. Fees apply.")` | sentences `["You may refund at most 4.", "Fees apply."]` | F4.10 |
