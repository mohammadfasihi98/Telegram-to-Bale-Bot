import unittest
from unittest.mock import Mock
from bot import Relay, transform, chunk_text

class RelayTests(unittest.TestCase):
    def test_replacement_and_footer(self):
        self.assertEqual(transform("سلام @old\n\n\nعبارت", {"remove_phrases":["@old","عبارت"],"footer":"@new"}), "سلام\n\n@new")

    def test_empty_caption(self):
        self.assertEqual(transform("", {"remove_phrases":[],"footer":"@new"}), "@new")

    def test_chunks(self):
        words = "word " * 240
        parts = list(chunk_text(words, 120))
        self.assertTrue(all(len(part) <= 120 for part in parts))
        self.assertEqual(" ".join(parts).split(), words.split())

    def test_source(self):
        self.assertTrue(Relay.is_source({"chat":{"username":"source_channel"}}, "@source_channel"))
        self.assertFalse(Relay.is_source({"chat":{"username":"other"}}, "@source_channel"))

    def test_send_text(self):
        relay = Relay("a", "b")
        relay.call = Mock(return_value=True)
        relay.send_one("@dest", {"text":"hello"}, {"remove_phrases":[],"footer":"bye"})
        self.assertEqual(relay.call.call_args.args[2]["text"], "hello\n\nbye")

if __name__ == "__main__":
    unittest.main()
