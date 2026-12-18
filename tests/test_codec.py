# Copyright 2026 zmour
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the decoder, using the vectors produced by the processor."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bin"))

import logcompact_codec as codec  # noqa: E402


class VectorTests(unittest.TestCase):
    def test_vectors(self):
        with open(os.path.join(HERE, "vectors.json"), encoding="utf-8") as f:
            vectors = json.load(f)
        self.assertGreaterEqual(len(vectors), 5)
        for v in vectors:
            with self.subTest(v["name"]):
                tid, template = codec.parse_dictionary(v["dictionary"])
                self.assertEqual(v["id"], tid)
                self.assertEqual(v["template"], template)
                body, status = codec.decode(v["encoded"], {tid: template}.get)
                self.assertEqual(codec.DECODED, status)
                self.assertEqual(v["body"], body)


class DecodeTests(unittest.TestCase):
    T = {"ID1": "user | logged in|"}

    def test_missing_template_left_intact(self):
        raw = "@lc1|NOPE|a|b"
        self.assertEqual((raw, codec.MISSING_TEMPLATE), codec.decode(raw, self.T.get))

    def test_escaped_raw(self):
        self.assertEqual(("@lc1|ID1|x|y", codec.ESCAPED), codec.decode("@lc1!@lc1|ID1|x|y", self.T.get))

    def test_not_encoded(self):
        for raw in ["plain text", "", "@lc", "@lc1d|ID1|x", "lc1|ID1|a|b"]:
            self.assertEqual((raw, codec.NOT_ENCODED), codec.decode(raw, self.T.get))

    def test_invalid(self):
        for raw in ["@lc1|", "@lc1|ID1|only-one", "@lc1|ID1|a|b|c", "@lc1|ID1|bad\\q|b"]:
            self.assertEqual((raw, codec.INVALID), codec.decode(raw, self.T.get), raw)

    def test_escapes(self):
        body, status = codec.decode("@lc1|ID1|a\\|b\\\\c\\nd\\r|e", self.T.get)
        self.assertEqual(codec.DECODED, status)
        self.assertEqual("user a|b\\c\nd\r logged ine", body)

    def test_parse_dictionary(self):
        self.assertEqual(("X", "a|b"), codec.parse_dictionary("@lc1d|X|a|b"))
        self.assertIsNone(codec.parse_dictionary("@lc1d|X"))
        self.assertIsNone(codec.parse_dictionary("@lc1|X|a"))


if __name__ == "__main__":
    unittest.main()
