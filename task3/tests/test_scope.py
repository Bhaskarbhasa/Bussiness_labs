import unittest

from task3.app.main import split_transcript


class ScopeTests(unittest.TestCase):
    def test_empty_or_short_segments_are_not_lost(self) -> None:
        self.assertEqual(split_transcript("First point.\n\nSecond point."), ["First point.\n\nSecond point."])

    def test_long_transcript_is_split_under_limit(self) -> None:
        chunks = split_transcript("word " * 7000, max_chars=12000)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 12000 for chunk in chunks))

    def test_single_oversized_paragraph_is_split(self) -> None:
        chunks = split_transcript("x" * 25000, max_chars=10000)
        self.assertEqual([len(chunk) for chunk in chunks], [10000, 10000, 6000])
        self.assertGreater(sum(map(len, chunks)), 25000)


if __name__ == "__main__":
    unittest.main()
