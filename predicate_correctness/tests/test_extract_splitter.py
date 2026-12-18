"""Tests for tracker.extract.splitter (generic policy splitter). No LLM."""
import json
import re
import unittest
from pathlib import Path

from tracker.extract.splitter import split_policy, to_json

POL = Path(__file__).resolve().parent.parent / "data" / "policies"

LIBRARY = """Library Loan Policy

Members may borrow up to 5 books at a time. Loans last 21 days, e.g. novels and textbooks alike.

Fines

- A late book costs $0.5 per day.
- Fines above $10.5 block new loans.
- Dr. Smith's reserve shelf is exempt (see Sec. 4).

Renewals
Each book can be renewed twice. Reserved books cannot be renewed!
"""


def _nonempty_body_lines(text):
    return [l.strip() for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]


class TauPolicies(unittest.TestCase):
    def _check(self, name, lo, hi):
        text = (POL / f"{name}_wiki.txt").read_text()
        chunks, sents = split_policy(text)
        self.assertTrue(lo <= len(chunks) <= hi, len(chunks))
        self.assertEqual([s.id for s in sents], [f"S{i+1}" for i in range(len(sents))])
        joined = re.sub(r"\s+", " ", " ".join(s.text for s in sents))
        for ln in _nonempty_body_lines(text):
            body = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", ln)
            self.assertIn(re.sub(r"\s+", " ", body), joined, ln)
        ids = {c.id for c in chunks}
        self.assertTrue(all(s.chunk_id in ids for s in sents))
        self.assertEqual(sorted(i for c in chunks for i in c.sentence_ids), sorted(s.id for s in sents))
        return chunks, sents

    def test_airline(self):
        chunks, _ = self._check("airline", 5, 8)
        self.assertEqual(chunks[2].title, "Book flight")

    def test_retail(self):
        self._check("retail", 6, 10)



class Generic(unittest.TestCase):
    def test_plain_paragraphs(self):
        chunks, sents = split_policy("First rule here. Second rule here.\n\nThird para line one\ncontinues here. Done.")
        self.assertEqual(len(chunks), 2)
        self.assertEqual(chunks[0].title, "")
        self.assertEqual([s.text for s in sents],
                         ["First rule here.", "Second rule here.", "Third para line one continues here.", "Done."])
        self.assertEqual([s.chunk_id for s in sents], ["C1", "C1", "C2", "C2"])

    def test_bullets_each_a_sentence(self):
        _, sents = split_policy("Intro:\n- one thing\n- two things\n  - nested item\n1. numbered")
        self.assertEqual([s.text for s in sents],
                         ["Intro:", "one thing", "two things", "nested item", "numbered"])

    def test_abbreviations_and_decimals(self):
        _, sents = split_policy("Use e.g. a card, i.e. credit. It costs $50.5 total. Ask Dr. Lee about it.")
        self.assertEqual(len(sents), 3)
        self.assertEqual(sents[1].text, "It costs $50.5 total.")

    def test_markdown_headings_titles(self):
        chunks, sents = split_policy("# A\nx y.\n## B\nz.")
        self.assertEqual([c.title for c in chunks], ["A", "B"])
        self.assertEqual(chunks[1].sentence_ids, ["S2"])

    def test_library_policy(self):
        chunks, sents = split_policy(LIBRARY)
        self.assertEqual([c.title for c in chunks], ["Library Loan Policy", "Fines", "Renewals"])
        # guessed titles are numbered as sentences too (R1-4): 7 body sentences + 3 titles
        self.assertEqual(len(sents), 10)
        self.assertEqual(sents[0].text, "Library Loan Policy")
        self.assertEqual(sents[2].text, "Loans last 21 days, e.g. novels and textbooks alike.")
        self.assertIn("$0.5", sents[4].text)
        self.assertIn("$10.5", sents[5].text)
        self.assertEqual(sents[6].text, "Dr. Smith's reserve shelf is exempt (see Sec. 4).")
        self.assertEqual(sents[-1].text, "Reserved books cannot be renewed!")
        self.assertEqual(sents[-1].chunk_id, "C3")

    def test_short_rule_line_is_a_sentence_without_headings(self):
        for line in ("Do not refund gift card purchases", "Never cancel an order without explicit user approval"):
            chunks, sents = split_policy(f"Intro text here.\n\n{line}\nRefunds go to the original payment method.\n")
            self.assertIn(line, [s.text for s in sents])
            self.assertTrue(all(i in [x.id for x in sents] for c in chunks for i in c.sentence_ids))

    def test_markdown_title_not_a_sentence(self):
        _, sents = split_policy("# A\nx y.\n## B\nz.")
        self.assertEqual([s.text for s in sents], ["x y.", "z."])

    def test_json_roundtrip_and_empty(self):
        chunks, sents = split_policy(LIBRARY)
        d = json.loads(to_json(chunks, sents))
        self.assertEqual(len(d["sentences"]), len(sents))
        self.assertEqual(split_policy("  \n\n"), ([], []))


if __name__ == "__main__":
    unittest.main()
