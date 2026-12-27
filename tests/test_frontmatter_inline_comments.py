"""Inline-comment edges in frontmatter: hash without space, quotes, tabs, flow lists."""

from __future__ import annotations

import unittest

from keel.frontmatter import FrontmatterError, parse_frontmatter

def _parse(fields: str) -> dict:
    doc = "---\n" + fields + "---\n\nBody.\n"
    data, _ = parse_frontmatter(doc)
    return data

class FrontmatterInlineCommentTests(unittest.TestCase):
    def test_hash_without_leading_space_is_kept_in_plain_scalar(self) -> None:
        data = _parse("name: sample\ndescription: C# developer\n")
        self.assertEqual(data["description"], "C# developer")

    def test_hash_glued_to_word_is_not_a_comment(self) -> None:
        data = _parse("name: sample\ndescription: Fix bug#trailing\n")
        self.assertEqual(data["description"], "Fix bug#trailing")

    def test_trailing_comment_is_removed_from_plain_scalar(self) -> None:
        data = _parse("name: sample\ndescription: Hello # comment\n")
        self.assertEqual(data["description"], "Hello")

    def test_tab_before_hash_still_starts_a_comment(self) -> None:
        data = _parse("name: sample\ndescription: value\t#comment\n")
        self.assertEqual(data["description"], "value")

    def test_apostrophe_in_plain_scalar_does_not_hide_comment(self) -> None:
        data = _parse("name: sample\ndescription: Don't hide #comment\n")
        self.assertEqual(data["description"], "Don't hide")

    def test_hash_inside_quoted_scalars_is_preserved(self) -> None:
        data = _parse(
            "name: sample\n"
            'description: "say \\"hi\\" # kept" # gone\n'
            "when_to_use: 'a''b # kept' # gone\n"
        )
        self.assertEqual(data["description"], 'say "hi" # kept')
        self.assertEqual(data["when_to_use"], "a'b # kept")

    def test_quoted_hash_only_value_is_not_blanked(self) -> None:
        data = _parse("name: sample\ndescription: '#'\n")
        self.assertEqual(data["description"], "#")

    def test_trailing_comment_after_inline_list_is_ignored(self) -> None:
        data = _parse("name: sample\ntags: [a, b] # tail\n")
        self.assertEqual(data["tags"], ["a", "b"])

    def test_multiline_flow_list_with_comment_is_rejected(self) -> None:
        with self.assertRaisesRegex(FrontmatterError, "unterminated inline list"):
            _parse("name: sample\ntags: [a, # c\n  b]\n")

if __name__ == "__main__":
    unittest.main()
