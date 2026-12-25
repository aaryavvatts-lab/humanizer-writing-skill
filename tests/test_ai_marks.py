import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import ai_marks as m  # noqa: E402


class CleanTest(unittest.TestCase):
    def test_removes_hidden_characters(self):
        out, counts = m.layer_a_clean("a\u200bb\u2060c\ufeff d\u00a0e")
        self.assertEqual(out, "abc d e")
        self.assertEqual(counts["zero-width/invisible"], 3)

    def test_keeps_emoji_joiners(self):
        family = "\U0001F468\u200d\U0001F469"
        self.assertEqual(m.layer_a_clean(family)[0], family)

    def test_keeps_real_russian(self):
        self.assertEqual(m.layer_a_clean("Москва", homoglyphs=True)[0], "Москва")

    def test_full_forms_skip_quotes(self):
        out, n = m.full_forms('I\'m sure we can\'t. He said "I\'m late."')
        self.assertEqual(out, 'I am sure we cannot. He said "I\'m late."')
        self.assertEqual(n, 2)


class ScanTest(unittest.TestCase):
    def test_flags_stock_text(self):
        out = m.scan("Additionally, it is crucial. I hope this email finds you well. We utilized tools (many of them).")
        for want in ("stock phrase", "utilize -> use", "parenthesis"):
            self.assertIn(want, out)

    def test_citation_is_not_flagged(self):
        self.assertNotIn("parenthesis with words", m.scan("He says so (Orwell 69). They agree (Smith, 2019)."))


if __name__ == "__main__":
    unittest.main()
