import unittest

from greekroom.wildebeest import wb_check


def request(text, *checks, snt_id="GEN 1:1"):
    return {
        "jsonrpc": "2.0",
        "id": "test",
        "method": "BibleTranslationCheck",
        "params": [{
            "checks": [f"GreekRoom:Wildebeest:{check}" for check in checks],
            "corpus": {"langCode": "eng", "body": [{"sntId": snt_id, "text": text}]},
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


class ScriptTest(unittest.TestCase):
    def test_mixed_token_and_repair(self):
        # Cyrillic small a in an otherwise Latin word
        result = wb_check.check(request("Light аnd day 123", "script"))["result"]
        self.assertEqual(result, [
            {"sntId": "GEN 1:1", "span": [[6, 9]], "orig": "аnd",
             "check": "GreekRoom:Wildebeest:script:token-with-multiple-scripts", "severity": 0.9,
             "scripts": ["CYRILLIC", "LATIN"], "minorityScriptLetters": ["а"],
             "minorityScriptSpan": [(6, 7)], "actionMenu": [{"substitute": "and", "confidence": 0.9}]}
        ])

    def test_tie_follows_cli_character_order(self):
        # Latin sorts first by code point even when Cyrillic appears first in the text.
        result = wb_check.check(request("а a", "script"))["result"]
        self.assertEqual(result, [
            {"sntId": "GEN 1:1", "span": [[0, 1]], "orig": "а",
             "check": "GreekRoom:Wildebeest:script:token-in-minority-script", "severity": 0.7,
             "minorityScript": "CYRILLIC", "actionMenu": [{"substitute": "a", "confidence": 0.6}]}
        ])

    def test_corpus_context_and_verse_replacement(self):
        corpus = wb_check.init_text_corpus()
        wb_check.check(request("Latin text а"), corpus)
        current = request("мир", "script", snt_id="GEN 1:2")
        result = wb_check.check(current, corpus)["result"]
        self.assertEqual([(item["sntId"], item["orig"], item["minorityScript"]) for item in result],
                         [("GEN 1:2", "мир", "CYRILLIC")])

        wb_check.check(request("да"), corpus)
        self.assertEqual(wb_check.check(current, corpus)["result"], [])

    def test_clean_and_unselected(self):
        self.assertEqual(wb_check.check(request("Light and day", "script"))["result"], [])
        self.assertEqual(wb_check.check(request("Light аnd day", "punctuation:cluster"))["result"], [])
