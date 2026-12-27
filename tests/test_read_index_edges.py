"""read_index must report precise errors for malformed skills.json files."""

from __future__ import annotations

import codecs
import tempfile
import unittest
from pathlib import Path

from keel.catalog import INDEX_FILENAME, index_text, read_index

class ReadIndexEdgeTests(unittest.TestCase):
    def _read_bytes(self, payload: bytes) -> tuple[dict | None, str | None]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / INDEX_FILENAME).write_bytes(payload)
            return read_index(root)

    def test_missing_index_reports_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data, error = read_index(Path(tmp))
            self.assertIsNone(data)
            self.assertEqual(error, f"{INDEX_FILENAME} is missing")

    def test_non_object_json_is_rejected_with_object_message(self) -> None:
        for payload in (b"[]", b'"text"', b"null", b"42"):
            with self.subTest(payload=payload):
                data, error = self._read_bytes(payload)
                self.assertIsNone(data)
                self.assertIn("must contain a JSON object", error)

    def test_invalid_utf8_bytes_are_reported_as_invalid_json(self) -> None:
        data, error = self._read_bytes(b"\xff\xfe{}")
        self.assertIsNone(data)
        self.assertIn("not valid JSON", error)

    def test_utf8_bom_prefixed_object_is_accepted(self) -> None:
        data, error = self._read_bytes(codecs.BOM_UTF8 + b'{"schema_version": 1}')
        self.assertIsNone(error)
        self.assertEqual(data, {"schema_version": 1})

    def test_index_text_keeps_non_ascii_names_and_single_trailing_newline(self) -> None:
        text = index_text({"name": "\u68c0\u67e5", "schema_version": 1})
        self.assertIn('"\u68c0\u67e5"', text)
        self.assertTrue(text.endswith("}\n"))
        self.assertFalse(text.endswith("\n\n"))

if __name__ == "__main__":
    unittest.main()
