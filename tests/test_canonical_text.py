"""Direct regression tests for keel.frontmatter.canonical_skill_text."""

import unittest

from keel.frontmatter import canonical_skill_text, estimate_tokens


class CanonicalSkillTextTests(unittest.TestCase):
    def test_strips_leading_bom_but_keeps_inner_bom_characters(self) -> None:
        self.assertEqual(canonical_skill_text("\ufeff# Title\n"), "# Title\n")
        self.assertEqual(canonical_skill_text("# Ti\ufefftle"), "# Ti\ufefftle")

    def test_bom_only_documents_collapse_to_empty(self) -> None:
        # A BOM with no content is not a one-character document.
        self.assertEqual(canonical_skill_text("\ufeff"), "")
        self.assertEqual(canonical_skill_text("\ufeff\n\n"), "")
        self.assertEqual(estimate_tokens(canonical_skill_text("\ufeff")), 0)

    def test_normalizes_crlf_and_bare_cr_to_lf(self) -> None:
        self.assertEqual(canonical_skill_text("a\r\nb\rc\n"), "a\nb\nc\n")
        self.assertEqual(canonical_skill_text("a\r\nb"), "a\nb")

    def test_collapses_trailing_newlines_to_exactly_one_when_present(self) -> None:
        self.assertEqual(canonical_skill_text("line\n\n\n"), "line\n")
        self.assertEqual(canonical_skill_text("line"), "line")
        self.assertEqual(canonical_skill_text("line\r\n\r\n"), "line\n")

    def test_preserves_leading_and_internal_blank_lines(self) -> None:
        self.assertEqual(canonical_skill_text("\n\nbody\n\nmore\n"), "\n\nbody\n\nmore\n")

    def test_whitespace_only_document_is_not_trimmed_away(self) -> None:
        # Only newlines are canonicalized; real whitespace content stays.
        self.assertEqual(canonical_skill_text("   \n"), "   \n")
        self.assertEqual(canonical_skill_text("   "), "   ")

    def test_idempotent_for_mixed_line_endings_and_bom(self) -> None:
        raw = "\ufeffTitle\r\n\r\nBody\r\n\r\n"
        once = canonical_skill_text(raw)
        self.assertEqual(once, "Title\n\nBody\n")
        self.assertEqual(canonical_skill_text(once), once)


if __name__ == "__main__":
    unittest.main()
