import unittest

from greekroom.wildebeest import wb_check


def request(text, *checks):
    return {
        "jsonrpc": "2.0",
        "id": "test",
        "method": "BibleTranslationCheck",
        "params": [{
            "checks": [f"GreekRoom:Wildebeest:{check}" for check in checks],
            "corpus": {"langCode": "eng", "body": [{"sntId": "GEN 1:1", "text": text}]},
        }],
    }


class UnexpectedPunctuationTest(unittest.TestCase):
    def test_vertical_lines_without_devanagari(self):
        for text in ("|Start", "Try | this", "end|", "a||b"):
            with self.subTest(text=text):
                result = wb_check.check(request(text, "punctuation:unexpected"))["result"]
                self.assertEqual(result, [
                    {"sntId": "GEN 1:1", "span": [[i, i + 1]], "orig": "|",
                     "check": "GreekRoom:Wildebeest:punctuation:unexpected", "severity": 0.7}
                    for i, char in enumerate(text) if char == "|"
                ])

    def test_vertical_line_after_devanagari(self):
        result = wb_check.check(request("शब्द|", "punctuation:unexpected"))["result"]
        self.assertEqual(result, [
            {"sntId": "GEN 1:1", "span": [[4, 5]], "orig": "|",
             "check": "GreekRoom:Wildebeest:punctuation:repair:vertical line:danda", "severity": 0.7,
             "actionMenu": [{"substitute": "।", "confidence": 0.6}]}
        ])

    def test_vertical_line_does_not_interrupt_other_checks(self):
        result = wb_check.check(request("Try | this,.", "punctuation:unexpected", "punctuation:cluster"))["result"]
        self.assertCountEqual([(item["check"], item["orig"]) for item in result], [
            ("GreekRoom:Wildebeest:punctuation:unexpected", "|"),
            ("GreekRoom:Wildebeest:punctuation:cluster", ",."),
        ])
