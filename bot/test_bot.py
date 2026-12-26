#!/usr/bin/env python3
"""Tests for kurdish_core + bot wiring. Run: .venv/bin/python -m unittest
test_bot -v   (no network, no model load: phrase paths only)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kurdish_core as core  # noqa: E402
import bot  # noqa: E402


class TestCorrection(unittest.TestCase):
    # (input, expected corrected text) — all must be "meaningful".
    CASES = [
        ("سلەو جۆنی", "سڵاو چۆنیت"),
        ("سلاو جۆنئ", "سڵاو چۆنیت"),
        ("سلاو، جۆنی؟", "سڵاو، چۆنیت؟"),
        
        
        ("ئەمرو دەچمە بازار", "ئەمڕۆ دەچمە بازار"),
        ("دەچم بو بازار", "دەچم بۆ بازار"),
        ("مالەکەم لە هەوليرە", "ماڵەکەم لە هەولێرە"),
        ("ماموستا لە قوتابخانهیە", "مامۆستا لە قوتابخانەیە"),
        ("نەخوشخانە لە کویە؟", "نەخۆشخانە لە کوێیە؟"),
        ("هاورێکەم باشە", "هاوڕێکەم باشە"),
        ("کتێبەکە بچوکە", "کتێبەکە بچووکە"),
        ("خوشەویستم", "خۆشەویستم"),
        ("تکایه یارمەتي بدە", "تکایە یارمەتی بدە"),
        ("روژباش", "ڕۆژباش"),
        ("ئیوارە باش", "ئێوارە باش"),
        ("دلخۆشم", "دڵخۆشم"),
        ("برسيەم", "برسیمە"),
        ("سليمانی شارێکی گەورەیە", "سلێمانی شارێکی گەورەیە"),
        ("دهوک و کەرکوک", "دهۆک و کەرکووک"),
        ("چایەکم بو بێنە", "چایەکم بۆ بێنە"),
        ("نرخەکە چەندەە؟", "نرخەکە چەندە؟"),
        ("پارەم نیە", "پارەم نییە"),
    ]

    def test_misspellings(self):
        for given, expected in self.CASES:
            with self.subTest(given=given):
                result = core.correct_sorani(given)
                self.assertEqual(result.text, expected)
                self.assertTrue(result.meaningful)

    # Correct text must be left alone (no "did you mean" line).
    UNCHANGED = [
        "سڵاو، چۆنیت؟",
        "باشم، سوپاس",
        "ناوم گیڤارەیە",
        "ئەم کتێبە چۆنە؟",
        "ئەمڕۆ دەچمە هەولێر، سبەی دەگەڕێمەوە.",
        "کتێبەکەم لە ماڵەکەمە",
        "حکومەتی هەرێمی کوردستان پلانێکی نوێی ڕاگەیاند",
        "خۆشم دەوێیت",
        "بەیانی باش، ئێوارە باش، شەوباش",
        "دەمەوێت بچم بۆ بازاڕ",
        "هاوڕێکەم مامۆستایە لە قوتابخانە",
        "Hello 123 سڵاو",
    ]

    def test_unchanged(self):
        for given in self.UNCHANGED:
            with self.subTest(given=given):
                result = core.correct_sorani(given)
                self.assertEqual(result.text, given)
                self.assertFalse(result.meaningful)

    def test_arabic_keyboard_normalisation_not_meaningful(self):
        # ي/ك -> ی/ک alone must not trigger a "did you mean" line.
        for given, expected in [("چۆنيت", "چۆنیت"),
                                ("كوردستان", "کوردستان"),
                                ("باشي", "باشی")]:
            with self.subTest(given=given):
                result = core.correct_sorani(given)
                self.assertEqual(result.text, expected)
                self.assertFalse(result.meaningful)

    def test_did_you_mean_line(self):
        self.assertEqual(
            core.did_you_mean_line(core.correct_sorani("سلەو جۆنی").text),
            "مەبەستت ئەوە بوو؟ سڵاو چۆنیت؟")
        self.assertEqual(
            core.did_you_mean_line(core.correct_sorani("سلاو جۆنئ").text),
            "مەبەستت ئەوە بوو؟ سڵاو چۆنیت؟")


class TestPhrases(unittest.TestCase):
    CASES = [
        ("Hello, how are you?", "en", "ckb", "سڵاو، چۆنیت؟"),
        ("Hello, how are you today?", "en", "ckb", "سڵاو، ئەمڕۆ چۆنیت؟"),
        ("سڵاو چۆنیت", "ckb", "en", "Hello, how are you"),
        ("مرحبا، كيف حالك؟", "ar", "ckb", "سڵاو، چۆنیت؟"),
        ("سلام، چطوری؟", "fa", "ckb", "سڵاو، چۆنیت؟"),
        ("Merhaba, nasılsın?", "tr", "ckb", "سڵاو، چۆنیت؟"),
        ("Good morning", "en", "ckb", "بەیانی باش"),
        ("شەوباش", "ckb", "en", "Good night"),
        ("Thank you very much", "en", "ckb", "زۆر سوپاس"),
        ("شكرا جزيلا", "ar", "ckb", "زۆر سوپاس"),
        ("خیلی ممنون", "fa", "ckb", "زۆر سوپاس"),
        ("Çok teşekkür ederim", "tr", "ckb", "زۆر سوپاس"),
        ("I love you", "en", "ckb", "خۆشم دەوێیت"),
        ("خۆشم دەوێیت", "ckb", "ar", "أحبك"),
        ("Where is the bathroom?", "en", "ckb", "دەستشۆرەکە لە کوێیە؟"),
        ("where is the hospital", "en", "ckb", "نەخۆشخانەکە لە کوێیە؟"),
        ("where is Erbil", "en", "ckb", "Erbil لە کوێیە؟"),
        ("My name is Givara", "en", "ckb", "ناوم Givaraە"),
        ("ناوم گیڤارەیە", "ckb", "en", "My name is گیڤارە"),
        ("What is your name?", "en", "ckb", "ناوت چییە؟"),
        ("How much is it?", "en", "ckb", "نرخەکەی چەندە؟"),
        ("I don't understand", "en", "ckb", "تێناگەم"),
        ("تێناگەم", "ckb", "tr", "Anlamıyorum"),
        ("Happy birthday", "en", "ckb", "ڕۆژی لەدایکبوونت پیرۆز بێت"),
        ("Congratulations", "en", "ckb", "پیرۆزە"),
        ("Goodbye", "en", "ckb", "خواحافیز"),
        ("خواحافیز", "ckb", "fa", "خداحافظ"),
        ("Please", "en", "ckb", "تکایە"),
        ("Sorry", "en", "ckb", "ببوورە"),
        ("Welcome", "en", "ckb", "بەخێربێیت"),
        ("ئەمڕۆ", "ckb", "en", "Today"),
        ("tomorrow", "en", "ckb", "سبەی"),
        ("water", "en", "ckb", "ئاو"),
        ("ئاو", "ckb", "tr", "Su"),
        ("Kurdistan", "en", "ckb", "کوردستان"),
        ("Do you speak Kurdish?", "en", "ckb", "کوردی دەزانیت؟"),
        ("Bon appetit", "en", "ckb", "نۆشی گیانت بێت"),
        ("Get well soon", "en", "ckb", "بە هیوای چاکبوونەوەت"),
        ("No problem", "en", "ckb", "کێشە نییە"),
        ("خەم مەخۆ", "ckb", "en", "Don't worry"),
        ("saat kaç", "tr", "ckb", "کاتژمێر چەندە؟"),
    ]

    def test_phrases(self):
        for text, src, tgt, expected in self.CASES:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)

    def test_non_phrase_returns_none(self):
        self.assertIsNone(core.phrase_translate(
            "The committee published its annual report yesterday",
            "en", "ckb"))
        self.assertIsNone(core.phrase_translate("سڵاو", "ckb", "ckb"))
        # Core phrases now cover all languages (2026-12-25 batch #2).
        self.assertEqual(core.phrase_translate("hello", "en", "de"), "Hallo")


class TestPostEdit(unittest.TestCase):
    CASES = [
        ("سلاو، چۆنە؟", "سڵاو، چۆنیت؟"),
        ("سڵاو، ئەمڕۆ چۆنە؟", "سڵاو، ئەمڕۆ چۆنیت؟"),
        ("ئەم کتێبە چۆنە؟", "ئەم کتێبە چۆنە؟"),
        ("سوپاس بۆ تۆ", "سوپاست دەکەم"),
        ("بەخێر بێیت بۆ هەولێر", "بەخێربێیت بۆ هەولێر"),
        ("زور باشە ؟", "زور باشە؟"),
        ("ماموستا لە قوتابخانهیە", "مامۆستا لە قوتابخانەیە"),
        ("ئەوە چیە", "ئەوە چیە"),
        ("سڵاووو چۆنیت؟؟", "سڵاووو چۆنیت؟"),
    ]

    def test_post_edit(self):
        for given, expected in self.CASES:
            with self.subTest(given=given):
                self.assertEqual(core.post_edit_sorani(given), expected)


class TestDetect(unittest.TestCase):
    CASES = [
        ("سلەو جۆنی", "ckb"),
        ("سلاو جۆنئ", "ckb"),
        ("باشم سوپاس", "ckb"),
        ("سڵاو، چۆنیت؟ ئەمڕۆ ڕۆژێکی خۆشە.", "ckb"),
        ("Hello, how are you today?", "en"),
        ("مرحبا، كيف حالك اليوم؟", "ar"),
        ("سلام، امروز چطوری؟", "fa"),
        ("Merhaba, bugün nasılsın?", "tr"),
        ("حکومەتی هەرێمی کوردستان پلانێکی نوێی ڕاگەیاند", "ckb"),
    ]

    def test_detect(self):
        for text, expected in self.CASES:
            with self.subTest(text=text):
                self.assertEqual(core.detect_language(text), expected)


class TestBotWiring(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self._send = bot.send_text
        self._tg = bot.tg_call
        bot.send_text = lambda chat_id, text, reply_markup=None: \
            self.sent.append((chat_id, text))
        bot.tg_call = lambda method, payload=None, timeout=35: {"ok": True}

    def tearDown(self):
        bot.send_text = self._send
        bot.tg_call = self._tg

    def _msg(self, text, chat_type="private", user=900001):
        return {"chat": {"id": 111, "type": chat_type},
                "from": {"id": user}, "text": text}

    def test_misspelled_greeting_end_to_end(self):
        bot.handle_message(self._msg("سلەو جۆنی", user=900002),
                           {"offset": 0, "users": {}})
        self.assertEqual(len(self.sent), 1)
        reply = self.sent[0][1]
        self.assertIn("مەبەستت ئەوە بوو؟ سڵاو چۆنیت؟", reply)
        self.assertIn("Hello, how are you", reply)

    def test_correct_greeting_no_correction_line(self):
        bot.handle_message(self._msg("سڵاو چۆنیت", user=900003),
                           {"offset": 0, "users": {}})
        reply = self.sent[0][1]
        self.assertNotIn("مەبەستت", reply)
        self.assertIn("Hello, how are you", reply)

    def test_english_to_sorani_phrase(self):
        bot.handle_message(self._msg("Good morning", user=900004),
                           {"offset": 0, "users": {}})
        self.assertIn("بەیانی باش", self.sent[0][1])

    def test_group_ignored(self):
        bot.handle_message(self._msg("سلەو جۆنی", chat_type="group",
                                     user=900005),
                           {"offset": 0, "users": {}})
        self.assertEqual(self.sent, [])

    def test_commands_still_work(self):
        state = {"offset": 0, "users": {}}
        bot.handle_message(self._msg("/start", user=900006), state)
        bot.handle_message(self._msg("/help", user=900007), state)
        bot.handle_message(self._msg("/to ar سڵاو", user=900008), state)
        self.assertIn("بۆتی وەرگێڕانم", self.sent[0][1])
        self.assertIn("چۆن کار دەکەم؟", self.sent[1][1])
        self.assertIn("مرحبا", self.sent[2][1])

    def test_languages_41(self):
        self.assertEqual(len(bot.LANGUAGES), 41)
        self.assertIn("gor", bot.LANGUAGES)
        self.assertIs(bot.LANGUAGES, core.LANGUAGES)


class GeminiProReview(unittest.TestCase):
    """Phrases/corrections from Gemini Pro review, 2026-12-25."""

    def test_new_phrases(self):
        cases = [
            ("بەیانیت باش", "ckb", "en", "Good morning"),
            ("ئێوارەت باش", "ckb", "tr", "İyi akşamlar"),
            ("شەوت شاد", "ckb", "fa", "شب بخیر"),
            ("دەستت خۆش بێت", "ckb", "en", "Well done"),
            ("Where is the airport?", "en", "ckb", "فڕۆکەخانە لە کوێیە؟"),
            ("فڕۆکەخانە لە کوێیە؟", "ckb", "ar", "أين المطار"),
            ("بلیتێکم دەوێت", "ckb", "en", "I want a ticket"),
            ("I lost my passport", "en", "ckb", "پاسپۆرتەکەم ون بووە"),
            ("ئەمە بە چەندە؟", "ckb", "en", "How much is this"),
            ("زۆر گرانە", "ckb", "en", "It is too expensive"),
            ("Excuse me", "en", "ckb", "ببوورە"),
            ("دەتوانیت تاکسییەکم بۆ بانگ بکەیت؟", "ckb", "en",
             "Can you call a taxi for me"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)

    def test_spelling_corrections(self):
        cases = {
            "روژ": "ڕۆژ", "بەرێز": "بەڕێز", "كورد": "کورد",
            "راستی": "ڕاستی", "دوارۆژ": "دواڕۆژ", "دڵخوش": "دڵخۆش",
            "یەكەم": "یەکەم", "قسه": "قسە", 
            "نەخۆش خانە": "نەخۆشخانە", "خۆشە ویست": "خۆشەویست",
            "بە خێر بێیت": "بەخێربێیت", "لە گەڵ": "لەگەڵ",
            "لەبەر ئەوەی": "لەبەرئەوەی", "هیوا دارم": "هیوادارم",
            "پێنج شەممە": "پێنجشەممە", "ئەنجام ئەدەین": "ئەنجام دەدەین",
        }
        for wrong, right in cases.items():
            with self.subTest(wrong=wrong):
                result = core.correct_sorani(wrong)
                self.assertEqual(result.text, right)
                self.assertTrue(result.changed)
                # Arabic-keyboard ك->ک alone is normalisation, not a
                # "did you mean" correction.
                if "ك" not in wrong:
                    self.assertTrue(result.meaningful)

    def test_correct_text_untouched(self):
        for text in ("ناوم گیڤارەیە", "ئەم کتێبە چۆنە؟", "سڵاو چۆنیت"):
            with self.subTest(text=text):
                self.assertFalse(core.correct_sorani(text).meaningful)


class TestGorani(unittest.TestCase):
    def test_gorani_phrases(self):
        cases = [
            ("وەشەنی؟", "gor", "ckb", "چۆنیت؟"),
            ("چەنی؟", "gor", "en", "How are you"),
            ("چۆنیت؟", "ckb", "gor", "وەشەنی؟"),
            ("سپاس", "gor", "ckb", "سوپاس"),
            ("سوپاس", "ckb", "gor", "سپاس"),
            ("thank you", "en", "gor", "سپاس"),
            ("سەباحەت وەش", "gor", "ckb", "بەیانیت باش"),
            ("بەیانیت باش", "ckb", "gor", "سەباحەت وەش"),
            ("وەشم گەرەکەنی", "gor", "en", "I love you"),
            ("نەمەزانوو", "gor", "ckb", "نازانم"),
            ("ئارۆ", "gor", "ckb", "ئەمڕۆ"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)

    def test_gorani_detect(self):
        self.assertEqual(core.detect_language("وەشەنی؟"), "gor")
        self.assertEqual(core.detect_language("سپاس"), "gor")
        self.assertEqual(core.detect_language("سڵاو چۆنیت"), "ckb")

    def test_gorani_unknown_note(self):
        out = bot.translate_text("ڕستەیەکی نەناسراو لێرە", "ckb", "gor")
        self.assertIn("فەرهەنگی گۆرانی", out)

    def test_gemini_daily_words(self):
        self.assertEqual(core.phrase_translate("پزیشک", "ckb", "en"),
                         "Doctor")
        self.assertEqual(core.phrase_translate("باران دەبارێت", "ckb", "ar"),
                         "إنها تمطر")
        self.assertEqual(core.phrase_translate("برسمە", "ckb", "en"),
                         "I am hungry")


class TestBatch2(unittest.TestCase):
    def test_new_phrases(self):
        cases = [
            ("گەشتەکەم سبەی دەست پێ دەکات", "ckb", "en",
             "My trip starts tomorrow"),
            ("My trip starts tomorrow", "en", "ckb",
             "گەشتەکەم سبەی دەست پێ دەکات"),
            ("سوور", "ckb", "en", "Red"),
            ("Red", "en", "ar", "أحمر"),
            ("دڵ", "ckb", "tr", "Kalp"),
            ("حەزم لە تۆپی پێیە", "ckb", "en", "I like football"),
            ("زیرەکیی دەستکرد", "ckb", "en", "Artificial intelligence"),
            ("ئەمڕۆ زۆر دڵخۆشم", "ckb", "fa", "امروز خیلی خوشحالم"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)

    def test_new_corrections(self):
        for wrong, right in {"فروکەخانە": "فڕۆکەخانە", "هۆتیل": "هۆتێل",
                             "دلخۆش": "دڵخۆش", "روبار": "ڕووبار",
                             "ماڵپەر": "ماڵپەڕ"}.items():
            with self.subTest(wrong=wrong):
                result = core.correct_sorani(wrong)
                self.assertEqual(result.text, right)
                self.assertTrue(result.changed)

    def test_new_gorani(self):
        cases = [
            ("یۆ", "gor", "ckb", "یەک"),
            ("یەک", "ckb", "gor", "یۆ"),
            ("دەگا", "gor", "en", "Village"),
            ("مەزانوو", "gor", "ckb", "دەزانم"),
            ("ئاسمان", "gor", "en", "Sky"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)


class TestBatchWeatherTransport(unittest.TestCase):
    def test_new_phrases(self):
        cases = [
            ("What is the weather like today?", "en", "ckb",
             "کەشوهەوا ئەمڕۆ چۆنە؟"),
            ("بەفر دەبارێت", "ckb", "en", "It is snowing"),
            ("I need a taxi", "en", "ckb", "پێویستم بە تەکسییەکە"),
            ("لە ڕێگام", "ckb", "ar", "أنا في الطريق"),
            ("I am learning Kurdish", "en", "ckb", "فێری کوردی دەبم"),
            ("نەورۆزت پیرۆز بێت", "ckb", "en", "Happy newroz"),
            ("Winter", "en", "ckb", "زستان"),
            ("زستان", "ckb", "tr", "Kış"),
            ("Can you repeat that?", "en", "ckb",
             "دەتوانیت دووبارەی بکەیتەوە؟"),
            ("مۆبایلەکەم ون کردووە", "ckb", "en", "I lost my phone"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)

    def test_new_corrections(self):
        for wrong, right in {"بەفرر": "بەفر", "قەرەبالغ": "قەرەباڵغ",
                             "موبایلەکەم": "مۆبایلەکەم",
                             "هاتوچو": "هاتوچۆ", "رێگام": "ڕێگام",
                             "نەورۆزز": "نەورۆز"}.items():
            with self.subTest(wrong=wrong):
                result = core.correct_sorani(wrong)
                self.assertEqual(result.text, right)
                self.assertTrue(result.changed)


class TestCoreAllLanguages(unittest.TestCase):
    def test_core_coverage(self):
        self.assertEqual(set(core.CORE_PHRASES), set(core.LANGUAGES))
        for lang, row in core.CORE_PHRASES.items():
            self.assertEqual(len(row), len(core.CORE_CONCEPTS), lang)
            filled = [x for x in row if x.strip()]
            self.assertGreaterEqual(len(filled), 15, lang)

    def test_core_phrases(self):
        cases = [
            ("Silav", "ku", "ckb", "سڵاو"),
            ("سڵاو", "ckb", "ku", "Silav"),
            ("Спасибо", "ru", "ckb", "سوپاس"),
            ("سوپاس", "ckb", "zh", "谢谢"),
            ("ありがとう", "ja", "en", "Thank you"),
            ("Danke", "de", "ckb", "سوپاس"),
            ("Hello", "en", "ko", "안녕하세요"),
            ("شكراً", "ar", "de", "Danke"),
            ("وەشەنی؟", "gor", "ru", "Как дела?"),
            ("Привет", "ru", "gor", "سڵام"),
            ("ئاو", "ckb", "am", "ውሃ"),
            ("Շնորհակալություն", "hy", "ckb", "سوپاس"),
            ("Bonjour", "fr", "ckb", "سڵاو"),
            ("سڵاو", "ckb", "hi", "नमस्ते"),
            ("Asante", "sw", "en", "Thank you"),
            ("خۆشم دەوێیت", "ckb", "es", "Te quiero"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt),
                                 expected)

    def test_existing_rows_still_win(self):
        self.assertEqual(
            core.phrase_translate("hello, how are you", "en", "ckb"),
            "سڵاو، چۆنیت؟")


class TestBatch3(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 500)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 340)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 130)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 120)

    def test_gemini_travel(self):
        cases = [
            ("دەمەوێت ژوورێک بگرم", "ckb", "en", "I would like to book a room"),
            ("نرخی یەک شەو چەندە؟", "ckb", "ar", "كم سعر الليلة الواحدة؟"),
            ("کاتی چوونەدەرەوە کەیە؟", "ckb", "en", "What time is check-out?"),
            ("Can I have the receipt?", "en", "ckb", "پسوولەکەم پێ دەدەیت؟"),
            ("دەمەوێت پارە بگۆڕمەوە", "ckb", "tr", "Para bozdurmak istiyorum"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_core_new_concepts(self):
        cases = [
            ("How much?", "en", "ja", "いくらですか？"),
            ("ئێوارەت باش", "ckb", "ru", "Добрый вечер"),
            ("I am hungry", "en", "ckb", "برسیمە"),
            ("گران", "ckb", "de", "Teuer"),
            ("No entiendo", "es", "ckb", "تێناگەم"),
            ("دڵخۆشم", "ckb", "ko", "행복해요"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_batch3_gorani_and_correction(self):
        self.assertEqual(core.phrase_translate("برسێنا", "gor", "ckb"), "برسیمە")
        self.assertEqual(core.correct_sorani("ماموستاکە هات").text, "مامۆستاکە هات")


class TestBatch4(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 655)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 381)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 154)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 120)
        self.assertTrue(all(len(v) == len(core.CORE_CONCEPTS) for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)

    def test_batch4_phrases(self):
        cases = [
            ("مامۆستا", "ckb", "en", "Teacher"),
            ("ئەندازیار", "ckb", "ar", "مهندس"),
            ("کتێبخانە", "ckb", "tr", "Kütüphane"),
            ("هەنار", "ckb", "en", "Pomegranate"),
            ("تۆپی پێ", "ckb", "fa", "فوتبال"),
            ("نەورۆز", "ckb", "en", "Newroz"),
            ("وشەی نهێنی", "ckb", "en", "Password"),
            ("بۆچی درەنگ کەوتیت؟", "ckb", "en", "Why are you late"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_core_60_all_languages(self):
        cases = [
            ("کتێب", "ckb", "ja", "本"),
            ("Book", "en", "ckb", "کتێب"),
            ("ژن", "ckb", "ru", "Женщина"),
            ("منداڵ", "ckb", "de", "Kind"),
            ("پارە", "ckb", "zh", "钱"),
            ("دوێنێ", "ckb", "fr", "Hier"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_batch4_gorani_and_correction(self):
        self.assertEqual(core.phrase_translate("مەڵا", "gor", "ckb"), "مامۆستا")
        self.assertEqual(core.phrase_translate("چایێ وەشا", "gor", "en"), "The tea is good")
        self.assertEqual(core.correct_sorani("كتێبخانە گەورەیە").text, "کتێبخانە گەورەیە")


class TestBatch5(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 775)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 421)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 174)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 120)
        self.assertTrue(all(len(v) == len(core.CORE_CONCEPTS) for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)

    def test_batch5_core(self):
        self.assertEqual(core.phrase_translate("خۆر", "ckb", "ja"), "太陽")
        self.assertEqual(core.phrase_translate("Sun", "en", "ckb"), "خۆر")
        self.assertEqual(core.phrase_translate("دایک", "ckb", "ru"), "Мать")


class TestBatch6(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 839)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 478)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 186)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 120)
        self.assertTrue(all(len(v) == len(core.CORE_CONCEPTS) for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)

    def test_batch6_core_all_languages(self):
        cases = [
            ("نان", "ckb", "ja", "パン"),
            ("Bread", "en", "ckb", "نان"),
            ("باران", "ckb", "de", "Regen"),
            ("星星", "zh", "ckb", "ئەستێرە"),
            ("ئەستێرە", "ckb", "ko", "별"),
            ("دەرگا", "ckb", "ru", "Дверь"),
            ("مێز", "ckb", "fr", "Table"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_batch6_phrases_and_correction(self):
        self.assertEqual(core.phrase_translate("گوڵ", "ckb", "en"), "Flower")
        self.assertEqual(core.phrase_translate("the rain has stopped", "en", "ckb"),
                         "بارانەکە وەستا")
        self.assertEqual(core.phrase_translate("قاوێ", "gor", "en"), "Coffee")
        self.assertEqual(core.phrase_translate("باران", "ckb", "gor"), "واران")
        result = core.correct_sorani("گوڵەکەە جوانە")
        self.assertEqual(result.text, "گوڵەکە جوانە")
        self.assertTrue(result.meaningful)


class TestBatch7(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 874)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 506)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 187)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 120)
        self.assertTrue(all(len(v) == len(core.CORE_CONCEPTS) for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)

    def test_batch7_core_all_languages(self):
        cases = [
            ("سێو", "ckb", "ja", "りんご"),
            ("Apple", "en", "ckb", "سێو"),
            ("زانکۆ", "ckb", "ru", "Университет"),
            ("大学", "zh", "ckb", "زانکۆ"),
            ("فڕۆکەخانە", "ckb", "de", "Flughafen"),
            ("پاسکیل", "ckb", "ko", "자전거"),
            ("کتێبخانە", "ckb", "fr", "Bibliothèque"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_batch7_phrases_and_correction(self):
        self.assertEqual(core.phrase_translate("the bus has stopped", "en", "ckb"),
                         "پاسەکە وەستا")
        self.assertEqual(core.phrase_translate("نانێم گەرەکەنە", "gor", "ckb"),
                         "نانم دەوێت")
        result = core.correct_sorani("سيو و شيرەكە")
        self.assertEqual(result.text, "سێو و شیرەکە")
        self.assertTrue(result.meaningful)


class TestBatch8(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 884)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 528)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 189)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 140)
        self.assertTrue(all(len(v) == len(core.CORE_CONCEPTS) for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)

    def test_batch8_core_all_languages(self):
        cases = [
            ("دەست", "ckb", "ja", "手"),
            ("国家", "zh", "ckb", "وڵات"),
            ("گۆرانی", "ckb", "de", "Lied"),
            ("ڕەنگ", "ckb", "ko", "색"),
            ("Heart", "en", "ckb", "دڵ"),
            ("سەوز", "ckb", "fr", "vert"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_batch8_phrases_and_correction(self):
        self.assertEqual(core.phrase_translate("my hand hurts", "en", "ckb"),
                         "دەستم دەئێشێت")
        self.assertEqual(core.phrase_translate("ئیسە مەشوو بازاڕ", "gor", "ckb"),
                         "ئێستا دەچمە بازاڕ")
        result = core.correct_sorani("چیرۆك و وێنەە")
        self.assertEqual(result.text, "چیرۆک و وێنە")
        self.assertTrue(result.meaningful)



class TestBatch9(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 895)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 549)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 191)
        self.assertGreaterEqual(len(core.CORE_CONCEPTS), 160)
        self.assertTrue(all(len(v) == len(core.CORE_CONCEPTS) for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)

    def test_batch9_core_all_languages(self):
        cases = [
            ("شین", "ckb", "ja", "青"),
            ("青", "ja", "ckb", "شین"),
            ("کراس", "ckb", "de", "Hemd"),
            ("چاویلکە", "ckb", "ko", "안경"),
            ("Blue", "en", "ckb", "شین"),
            ("زەرد", "ckb", "fr", "jaune"),
        ]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)

    def test_batch9_phrases_and_correction(self):
        self.assertEqual(core.phrase_translate("i want the blue shirt", "en", "ckb"),
                         "کراسە شینەکەم دەوێت")
        self.assertEqual(core.phrase_translate("سبەی مەشوو بازاڕ", "gor", "ckb"),
                         "سبەی دەچمە بازاڕ")
        result = core.correct_sorani("شینن و جانتاە")
        self.assertEqual(result.text, "شین و جانتا")
        self.assertTrue(result.meaningful)

class TestBatch10(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 907)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 570)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 193)
        self.assertEqual(len(core.CORE_CONCEPTS), 180)
        self.assertTrue(all(len(v) == 180 for v in core.CORE_PHRASES.values()))
        self.assertEqual(len(core.CORE_PHRASES), 41)
    def test_batch10_core_all_languages(self):
        cases = [("ژوور","ckb","ja","部屋"),("部屋","ja","ckb","ژوور"),
                 ("کورسی","ckb","de","Stuhl"),("پەنیر","ckb","ko","치즈"),
                 ("Breakfast","en","ckb","نانی بەیانی"),("هەنگوین","ckb","fr","miel")]
        for text, src, tgt, expected in cases:
            with self.subTest(text=text, src=src, tgt=tgt):
                self.assertEqual(core.phrase_translate(text, src, tgt), expected)
    def test_batch10_phrases_and_correction(self):
        self.assertEqual(core.phrase_translate("breakfast is ready","en","ckb"), "نانی بەیانی ئامادەیە")
        self.assertEqual(core.phrase_translate("ئیسە نان مەخۆ","gor","ckb"), "ئێستا نان دەخۆم")
        result = core.correct_sorani("ژوورر و جێگاە")
        self.assertEqual(result.text, "ژوور و جێگا")
        self.assertTrue(result.meaningful)



class TestNightly20261225_2043(unittest.TestCase):
    """Nightly colloquial/market/dialect/typo batch."""
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 958)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 612)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 196)
    def test_colloquial_market(self):
        cases=[("دەمەوێ","ckb","en","I want it"),("ئەمەوێ","ckb","en","I want it"),
               ("ئەمەم ئەوێت","ckb","en","I want this one"),
               ("داشکان هەیە؟","ckb","en","Is there a discount"),
               ("سەرچاوم","ckb","en","With pleasure"),
               ("خەوم دێت","ckb","en","I am sleepy"),
               ("لە بازاڕم","ckb","en","I am at the market"),
               ("i want this one","en","ckb","ئەمەم دەوێت")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_dialects(self):
        cases=[("ئەچم بۆ بازاڕ","ckb","en","I am going to the market"),
               ("لۆچی؟","ckb","en","Why"),("ئەنگۆ چۆنن؟","ckb","en","How are you all"),
               ("تو چاوانی؟","ckb","en","How are you"),("ئەز باشم","ckb","en","I am fine"),
               ("سپێدە باش","ckb","en","Good morning"),("شەڤ باش","ckb","en","Good night"),
               ("ئیسە چا مەنۆشوو","gor","ckb","ئێستا چا دەخۆمەوە")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_typos(self):
        for wrong,right in {"دەمەیت":"دەمەوێت","کیردوا":"کردووە","دەروات":"دەڕوات",
                            "دەجم":"دەچم","باشه":"باشە","شەف":"شەڤ",
                            }.items():
            with self.subTest(wrong=wrong):
                r=core.correct_sorani(wrong)
                self.assertEqual(r.text,right); self.assertTrue(r.meaningful)
        # Colloquial forms are valid, not misspellings.
        self.assertFalse(core.correct_sorani("ئەمەوێ بچم").meaningful)



class TestNightly20261225_2143(unittest.TestCase):
    """Nightly chat/colloquial/dialect/typo batch."""
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 996)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 649)
        self.assertGreaterEqual(len(core.GORANI_ROWS), 198)
    def test_chat_colloquial(self):
        cases=[("قەیناکە","ckb","en","It is okay"),("قەینا","ckb","en","It is okay"),
               ("تەلەفۆنم بۆ بکە","ckb","en","Call me"),
               ("زەنگم بۆ لێ بدە","ckb","en","Call me"),
               ("لە ڕێگادام","ckb","en","I am on my way"),
               ("دواکەوتم","ckb","en","I am running late"),
               ("تاقەتم نییە","ckb","en","I do not feel like it"),
               ("شارژم نییە","ckb","en","I have no charge"),
               ("لێرە دامبەزێنە","ckb","en","Drop me off here"),
               ("send me a message","en","ckb","نامەیەکم بۆ بنێرە")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_dialects(self):
        cases=[("چ دەکەی؟","ckb","en","What are you doing"),
               ("بۆ کوێ ئەچیت؟","ckb","en","Where are you going"),
               ("بیرت ئەکەم","ckb","en","I miss you"),
               ("لە کێندەرێیت؟","ckb","en","Where are you"),
               ("لۆ وایە؟","ckb","en","Why is it like that"),
               ("تو چ دکەی؟","ckb","en","What are you doing"),
               ("ئەز ل مالێ مە","ckb","en","I am at home"),
               ("ئەڤرۆ","ckb","en","Today"),("سبەهی","ckb","en","Tomorrow"),
               ("ئارۆ چا مەنۆشوو","gor","ckb","ئەمڕۆ چا دەخۆمەوە")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_typos(self):
        for wrong,right in {"وەلامم":"وەڵامم","گالتە":"گاڵتە",
                            "بیرمچوو":"بیرم چوو","قەیناکه":"قەیناکە",
                            "ئەڤرو":"ئەڤرۆ","رێگادام":"ڕێگادام",
                            "لینکەکه":"لینکەکە"}.items():
            with self.subTest(wrong=wrong):
                r=core.correct_sorani(wrong)
                self.assertEqual(r.text,right); self.assertTrue(r.meaningful)
        # Colloquial/dialect forms are valid, not misspellings.
        self.assertFalse(core.correct_sorani("قەیناکە").meaningful)
        self.assertFalse(core.correct_sorani("تو چ دکەی؟").meaningful)


class TestNightly20261225_2243(unittest.TestCase):
    """Nightly daily/social/dialect/typo batch."""
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 1038)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 654)  # cycle-1 audit removed valid words
        self.assertGreaterEqual(len(core.GORANI_ROWS), 201)
    def test_daily_social(self):
        cases=[("سەلامەت بیت","ckb","en","Stay safe"),("دەستخۆش","ckb","en","Well done"),
               ("دڵنیا نیم","ckb","en","I am not sure"),("هێشتا","ckb","en","Still"),
               ("پێکەوە","ckb","en","Together"),("پەلەمە","ckb","en","I am in a hurry"),
               ("ڕۆژی لەدایکبوونت پیرۆز","ckb","en","Happy birthday"),
               ("خۆشحاڵم بە بینینت","ckb","en","Happy to see you"),
               ("well done","en","ckb","دەستت خۆش بێت")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_dialects(self):
        cases=[("لۆ نایەی؟","ckb","en","Why are you not coming"),
               ("ئەنگۆ لە کوێن؟","ckb","en","Where are you all"),
               ("گەلەک سوپاس","ckb","en","Thank you very much"),
               ("ئەز دێ سبەهی هێم","ckb","en","I will come tomorrow"),
               ("ئیسە هەوا وەشا","gor","ckb","ئێستا هەوا خۆشە")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_typos(self):
        for wrong,right in {"دڵنیانیم":"دڵنیا نیم","جارێکیتر":"جارێکی تر",
                            "پیرۆزبای":"پیرۆزبایی","خۆشحالم":"خۆشحاڵم",
                            "سەرکەوتوبیت":"سەرکەوتوو بیت",
                            "چاوەرێ":"چاوەڕێ",}.items():
            with self.subTest(wrong=wrong):
                r=core.correct_sorani(wrong)
                self.assertEqual(r.text,right); self.assertTrue(r.meaningful)
        self.assertFalse(core.correct_sorani("سەلامەت بیت").meaningful)
        self.assertFalse(core.correct_sorani("گەلەک سوپاس").meaningful)


class TestNightly20261225_2343(unittest.TestCase):
    """Nightly home/chat/dialect/typo batch."""
    def test_counts(self):
        self.assertGreaterEqual(len(core._PHRASE_ROWS), 1081)
        self.assertGreaterEqual(len(core.MISSPELLINGS), 654)  # cycle-1 audit removed valid words
        self.assertGreaterEqual(len(core.GORANI_ROWS), 204)
    def test_home_chat(self):
        cases=[("چا دەخۆیتەوە؟","ckb","en","Would you like tea"),
               ("چا ئەخۆیتەوە؟","ckb","en","Would you like tea"),
               ("برسیتە؟","ckb","en","Are you hungry"),
               ("تینووتە؟","ckb","en","Are you thirsty"),
               ("خەوت دێت؟","ckb","en","Are you sleepy"),
               ("بەخێربێیتەوە","ckb","en","Welcome back"),
               ("تێگەیشتم","ckb","en","I understood"),
               ("تێنەگەیشتم","ckb","en","I did not understand"),
               ("هێواش قسە بکە","ckb","en","Speak slowly"),
               ("ئامادەیت؟","ckb","en","Are you ready"),
               ("با دەست پێبکەین","ckb","en","Let us start"),
               ("لە سلێمانیم","ckb","en","I am in sulaymaniyah"),
               ("are you ready","en","ckb","ئامادەیت؟")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_dialects(self):
        cases=[("لۆ نەهاتی؟","ckb","en","Why did you not come"),
               ("ئەنگۆ دەچنە کوێ؟","ckb","en","Where are you all going"),
               ("وەرە ڤێرێ","ckb","en","Come here"),
               ("ڕوونە","ckb","en","Sit down"),
               ("رابە","ckb","en","Stand up"),
               ("چا دخوەی؟","ckb","en","Would you like tea"),
               ("ئیسە هەوا گەرمەن","gor","ckb","ئێستا هەوا گەرمە")]
        for text,src,tgt,exp in cases:
            with self.subTest(text=text):
                self.assertEqual(core.phrase_translate(text,src,tgt),exp)
    def test_typos(self):
        for wrong,right in {"چادەخۆیتەوە":"چا دەخۆیتەوە","برسیتەە":"برسیتە",
                            "مالئاوا":"ماڵئاوا","زورخراپە":"زۆر خراپە",
                            "تێنەگەیشتمم":"تێنەگەیشتم","هێواشقسە":"هێواش قسە",
                            "سلێمانیمم":"سلێمانیم","تەواوبوویت":"تەواو بوویت",
                            "لۆنەهاتی":"لۆ نەهاتی","وەرەڤێرێ":"وەرە ڤێرێ"}.items():
            with self.subTest(wrong=wrong):
                r=core.correct_sorani(wrong)
                self.assertEqual(r.text,right); self.assertTrue(r.meaningful)
        self.assertFalse(core.correct_sorani("بەخێربێیتەوە").meaningful)
        self.assertFalse(core.correct_sorani("وەرە ڤێرێ").meaningful)


class TestValidWordsNotCorrected(unittest.TestCase):
    """Audit 2026-12-25: correct Kurdish words are never 'corrected'."""
    def test_user_examples_unchanged(self):
        for w in ["پێم", "نەکڕی", "بەرد", "پێم بڵێ", "بەردەکە گەورەیە"]:
            with self.subTest(w=w):
                r = core.correct_sorani(w)
                self.assertEqual(r.text, w)
                self.assertFalse(r.meaningful)
    def test_removed_valid_keys_unchanged(self):
        for w in ["دەستت", "پردە", "برۆ", "گۆل", "مال", "زور", "سەفەر",
                  "هەینی", "مەلەکە", "کاتژمێرە", "جێگە", "بازار", "ئەچم",
                  "چیە", "ببورە", "دەمم", "جوانن", "وڵاتت", "ڕاستت"]:
            with self.subTest(w=w):
                self.assertNotIn(w, core.MISSPELLINGS)
                r = core.correct_sorani(w)
                self.assertEqual(r.text, w)
                self.assertFalse(r.meaningful)
    def test_true_typos_still_corrected(self):
        for wrong, right in {"دەمەیت": "دەمەوێت", "کیردوا": "کردووە",
                             "سلەو": "سڵاو"}.items():
            r = core.correct_sorani(wrong)
            self.assertEqual(r.text, right)
            self.assertTrue(r.meaningful)



class TestCycleDSpeedChunking(unittest.TestCase):
    """Cycle D 2026-12-26: chunk order, cache, Telegram splitting."""

    def test_long_sentence_keeps_order(self):
        # Before cycle D the first sentence was moved after the long one.
        text = ("First sentence here. " + " ".join(["word"] * 300)
                + ". Last sentence.")
        chunks = bot.split_sentences(text)
        self.assertTrue(chunks[0].startswith("First sentence here."))
        self.assertTrue(chunks[-1].endswith("Last sentence."))
        self.assertTrue(all(len(c) <= 800 for c in chunks))

    def test_no_space_run_is_hard_split(self):
        chunks = bot.split_sentences("x" * 2000)
        self.assertEqual([len(c) for c in chunks], [800, 800, 400])

    def test_split_empty_and_short(self):
        self.assertEqual(bot.split_sentences("   "), [])
        self.assertEqual(bot.split_sentences("سڵاو چۆنیت؟"),
                         ["سڵاو چۆنیت؟"])

    def test_paragraph_breaks_preserved(self):
        # Phrase-path lines: no model needed, breaks must survive.
        out = bot.translate_text("سڵاو\n\nسوپاس", "ckb", "en")
        self.assertIn("\n\n", out)

    def test_translate_cache_hit_and_bound(self):
        bot._translate_cache.clear()
        first = bot.translate_text("سڵاو", "ckb", "en")
        self.assertIn(("سڵاو", "ckb", "en"), bot._translate_cache)
        self.assertEqual(bot.translate_text("سڵاو", "ckb", "en"), first)
        self.assertLessEqual(len(bot._translate_cache),
                             bot._TRANSLATE_CACHE_MAX)

    def test_split_telegram(self):
        self.assertEqual(bot.split_telegram(""), [])
        self.assertEqual(bot.split_telegram("سڵاو"), ["سڵاو"])
        long_text = "\n\n".join(["ڕستە " * 200] * 6)
        chunks = bot.split_telegram(long_text)
        self.assertTrue(all(0 < len(c) <= 4000 for c in chunks))
        self.assertGreater(len(chunks), 1)
        no_space = bot.split_telegram("y" * 9000)
        self.assertEqual([len(c) for c in no_space], [4000, 4000, 1000])


class TestCycleD2ChunkCacheTelegram(unittest.TestCase):
    """Cycle D 2026-12-26 05:43: chunk cache/dedupe, Telegram sends."""

    def test_split_telegram_no_whitespace_chunk(self):
        chunks = bot.split_telegram(" " * 1500 + "x" * 4000)
        self.assertTrue(chunks)
        self.assertTrue(all(c.strip() for c in chunks))
        self.assertEqual("".join(chunks), "x" * 4000)
        self.assertEqual(bot.split_telegram(" \n\n "), [])

    def test_split_telegram_small_limit_prefers_break(self):
        text = " ".join(["word"] * 60)
        chunks = bot.split_telegram(text, limit=100)
        self.assertTrue(all(len(c) <= 100 for c in chunks))
        self.assertTrue(all(not c.startswith(" ") for c in chunks))

    def test_repeated_chunks_translated_once_and_cached(self):
        sentence = ("The committee published its annual report about "
                    "schools and hospitals in the region today. ")
        text = sentence * 30  # identical ~800-char chunks
        calls = []

        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                calls.append(list(texts))
                return ["وەرگێڕان"] * len(texts)

        real_get_engine = bot.get_engine
        bot.get_engine = lambda: FakeEngine()
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        try:
            out = bot.translate_text(text.strip(), "en", "ckb")
            self.assertIn("وەرگێڕان", out)
            sent = sum(len(c) for c in calls)
            self.assertLess(sent, len(bot.split_sentences(text.strip())))
            # Second time (whole-message cache cleared): chunk cache
            # must serve it without touching the model again.
            bot._translate_cache.clear()
            calls.clear()
            out2 = bot.translate_text(text.strip(), "en", "ckb")
            self.assertEqual(out2, out)
            self.assertEqual(calls, [])
        finally:
            bot.get_engine = real_get_engine
            bot._chunk_cache.clear()
            bot._translate_cache.clear()

    def test_send_text_retries_transient_and_never_raises(self):
        import unittest.mock as mock
        seq = [{"ok": False, "error_code": 502}, {"ok": True}]
        with mock.patch.object(bot, "tg_call",
                               side_effect=lambda m, p: seq.pop(0)), \
                mock.patch.object(bot.time, "sleep", lambda s: None):
            bot.send_text(1, "سڵاو")  # 502 then ok: no raise
        seq = [RuntimeError("boom"), {"ok": True}]

        def flaky(method, payload):
            item = seq.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        with mock.patch.object(bot, "tg_call", side_effect=flaky), \
                mock.patch.object(bot.time, "sleep", lambda s: None):
            bot.send_text(1, "سڵاو")  # network error then ok
        with mock.patch.object(
                bot, "tg_call",
                return_value={"ok": False, "error_code": 400}), \
                mock.patch.object(bot.time, "sleep", lambda s: None):
            bot.send_text(1, "سڵاو")  # permanent error: logged, no raise

if __name__ == "__main__":
    unittest.main(verbosity=2)
