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
        "دەچم بو بازار", "چایەکم بو بێنە", "شاز بو", "گەڕام",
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
            ("دەستت خۆش بێت", "ckb", "en", "Thank you"),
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
        self.assertGreaterEqual(len(core.MISSPELLINGS), 642)  # cycle A 14:43 پێستت (your skin) is valid, removed from typos
        self.assertGreaterEqual(len(core.GORANI_ROWS), 198)
    def test_chat_colloquial(self):
        # قەینا = No worries (Gemini Batch 3 supersedes It is okay)
        cases=[("قەیناکە","ckb","en","It is okay"),("قەینا","ckb","en","No worries"),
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
        self.assertGreaterEqual(len(core.MISSPELLINGS), 642)  # cycle A 14:43 پێستت (your skin) is valid, removed from typos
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
        self.assertGreaterEqual(len(core.MISSPELLINGS), 642)  # cycle A 14:43 پێستت (your skin) is valid, removed from typos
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
                               side_effect=lambda m, p, timeout=35: seq.pop(0)), \
                mock.patch.object(bot.time, "sleep", lambda s: None):
            bot.send_text(1, "سڵاو")  # 502 then ok: no raise
        seq = [RuntimeError("boom"), {"ok": True}]

        def flaky(method, payload, timeout=35):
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


class TestCycleD3CrossBlockBatch(unittest.TestCase):
    """Cycle D 2026-12-26 09:43: batch across lines, partial failure."""

    def setUp(self):
        self._engine = bot.get_engine
        self._fallback = bot._fallback
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot._fallback = self._fallback
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def test_many_lines_one_batch_breaks_kept(self):
        calls = []

        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                calls.append(list(texts))
                return [f"T{i}" for i in range(len(texts))]

        bot.get_engine = lambda: FakeEngine()
        lines = "\n".join(
            f"The committee met in city number {i} to discuss the "
            f"new school building project and its annual budget."
            for i in range(40))
        out = bot.translate_text(lines, "en", "ckb")
        # 40 lines -> sub-batches of 32+8, not 40 single calls.
        self.assertEqual([len(c) for c in calls], [32, 8])
        self.assertEqual(out.count("\n"), 39)  # line breaks preserved

    def test_fallback_failure_keeps_chunk_not_whole_message(self):
        class EmptyEngine:
            def translate_many(self, texts, src, tgt):
                return [""] * len(texts)

        class BoomFallback:
            def translate(self, text, src, tgt):
                raise RuntimeError("cooling down")

        bot.get_engine = lambda: EmptyEngine()
        bot._fallback = BoomFallback()
        # Nothing translatable at all -> raise (apology, not echo).
        with self.assertRaises(RuntimeError):
            bot.translate_text(
                "The weather is sunny today in the high mountains "
                "near the old village and the wide river.", "en", "ckb")
        # Mixed: cached chunk survives, failed chunk stays original.
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        good = ("People are walking in the park near the river "
                "this morning.")
        bot._chunk_cache_put(good, "en", "ckb", "خەڵک دەڕۆن")
        out = bot.translate_text(
            good + "\nThe weather is sunny today in the high "
            "mountains near the old village.", "en", "ckb")
        self.assertIn("خەڵک دەڕۆن", out)
        self.assertIn("sunny", out)  # original kept, message not lost
        # The kept-original chunk must not be cached as a translation.
        self.assertIsNone(bot._chunk_cache_get(
            "The weather is sunny today in the high mountains "
            "near the old village.", "en", "ckb"))

    def test_engine_down_not_retried_per_block(self):
        calls = []

        class RaiseEngine:
            def translate_many(self, texts, src, tgt):
                calls.append(len(texts))
                raise RuntimeError("model oom")

        class OkFallback:
            def translate(self, text, src, tgt):
                # distinct values: the Sorani polisher collapses
                # many identical repeated lines by design
                return "وەرگێڕان " + text.split()[2]

        bot.get_engine = lambda: RaiseEngine()
        bot._fallback = OkFallback()
        text = "\n".join(
            f"Sentence number {i} talks about the history of the "
            f"old city and its people many years ago."
            for i in range(30))
        out = bot.translate_text(text, "en", "ckb")
        self.assertEqual(len(calls), 1)  # one failed batch, not 30
        self.assertEqual(out.count("وەرگێڕان"), 30)


class TestCycleD1343TelegramUtf16(unittest.TestCase):
    """Cycle D 2026-12-26 13:43: UTF-16 split, bounded rate map,
    cache-key normalization."""

    def test_split_telegram_emoji_within_utf16_cap(self):
        chunks = bot.split_telegram("😀" * 5000)
        self.assertEqual([bot._utf16_len(c) for c in chunks],
                         [4000, 4000, 2000])
        mixed = bot.split_telegram("وشە 😀 " * 1500)
        self.assertTrue(all(bot._utf16_len(c) <= 4000 for c in mixed))
        self.assertTrue(all(c.strip() for c in mixed))

    def test_rate_map_prunes_expired_users(self):
        import time as _time
        bot._rate.clear()
        old = _time.time() - 3600
        for i in range(1500):
            bot._rate[str(i)] = [old]
        self.assertFalse(bot.rate_limited("new-user"))
        self.assertLessEqual(len(bot._rate), 2)
        bot._rate.clear()

    def test_cache_key_whitespace_normalized(self):
        self.assertEqual(bot._cache_key_text("  hello   world \t "),
                         "hello world")
        self.assertEqual(bot._cache_key_text("a  b\n\nc   d"),
                         "a b\n\nc d")
        bot._chunk_cache.clear()
        bot._chunk_cache_put("hello   world", "en", "ckb", "سڵاو جیهان")
        self.assertEqual(bot._chunk_cache_get("hello world", "en", "ckb"),
                         "سڵاو جیهان")
        bot._chunk_cache.clear()


class TestCycleD1743SpeedTelegram(unittest.TestCase):
    """Cycle D 2026-12-26 17:43: correction memo/prune, partial-result
    cache, MyMemory error guard, caption, rate notice, send stop."""

    def setUp(self):
        self._engine = bot.get_engine
        self._fallback = bot._fallback
        self._send = bot.send_text
        self._tg = bot.tg_call
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot._fallback = self._fallback
        bot.send_text = self._send
        bot.tg_call = self._tg
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        bot._rate.clear()
        bot._rate_notice.clear()

    def test_correction_unchanged_and_memoised(self):
        # Unknown-but-correct long words stay untouched (zero false
        # positives) and the second lookup is served from the memo.
        for word in ("باشترکردنی", "پلانێکی", "ڕاگەیەندرا"):
            self.assertEqual(core._correct_token(word), (word, False))
            self.assertIn(word, core._CORRECT_CACHE)
            self.assertEqual(core._correct_token(word), (word, False))
        self.assertEqual(core.correct_sorani("سلەو جۆنی").text,
                         "سڵاو چۆنیت")
        long_ckb = ("حکومەتی هەرێمی کوردستان پلانێکی نوێی ڕاگەیاند "
                    "بۆ باشترکردنی قوتابخانە و نەخۆشخانەکان لە هەموو "
                    "شارەکاندا. ") * 20
        result = core.correct_sorani(long_ckb.strip())
        self.assertEqual(result.text, long_ckb.strip())
        self.assertFalse(result.meaningful)
        self.assertLessEqual(len(core._CORRECT_CACHE),
                             core._CORRECT_CACHE_MAX)

    def test_partial_result_not_cached(self):
        class EmptyEngine:
            def translate_many(self, texts, src, tgt):
                return [""] * len(texts)

        class BoomFallback:
            def translate(self, text, src, tgt):
                raise RuntimeError("cooling down")

        class OkFallback:
            def translate(self, text, src, tgt):
                return "وەرگێڕدرا"

        bot.get_engine = lambda: EmptyEngine()
        bot._fallback = BoomFallback()
        good = ("People are walking in the park near the river "
                "this morning.")
        bad = ("The weather is sunny today in the high mountains "
               "near the old village.")
        bot._chunk_cache_put(good, "en", "ckb", "خەڵک دەڕۆن")
        out = bot.translate_text(good + "\n" + bad, "en", "ckb")
        self.assertIn("sunny", out)  # partial: original kept
        self.assertEqual(len(bot._translate_cache), 0)  # not cached
        # Next identical message retries and now succeeds fully.
        bot._fallback = OkFallback()
        out = bot.translate_text(good + "\n" + bad, "en", "ckb")
        self.assertIn("وەرگێڕدرا", out)
        self.assertNotIn("sunny", out)
        self.assertEqual(len(bot._translate_cache), 1)

    def test_mymemory_error_not_a_translation(self):
        fb = bot.WebFallbackEngine()
        fb._get_json = lambda url: {
            "responseStatus": "403",
            "responseData": {"translatedText":
                             "QUERY LENGTH LIMIT EXCEEDED. MAX ALLOWED "
                             "QUERY : 500 CHARS"}}
        self.assertEqual(fb._mymemory("hello", "en", "ckb"), "")
        fb._get_json = lambda url: {
            "responseStatus": 200,
            "responseData": {"translatedText": "سڵاو"}}
        self.assertEqual(fb._mymemory("hello", "en", "ckb"), "سڵاو")

    def test_caption_translated_and_rate_notice_once(self):
        import time as _time
        sent = []
        bot.send_text = lambda chat_id, text, reply_markup=None: \
            sent.append(text)
        bot.tg_call = lambda method, payload=None, timeout=35: \
            {"ok": True}
        msg = {"chat": {"id": 111, "type": "private"},
               "from": {"id": 910001}, "caption": "Good morning"}
        bot.handle_message(msg, {"offset": 0, "users": {}})
        self.assertIn("بەیانی باش", sent[0])
        # Rate-limited user gets one warning, not one per message.
        bot._rate["910002"] = [_time.time()] * 20
        for _ in range(3):
            bot.handle_message(
                {"chat": {"id": 111, "type": "private"},
                 "from": {"id": 910002}, "text": "hello"},
                {"offset": 0, "users": {}})
        warnings = [t for t in sent if "هێواشتر" in t]
        self.assertEqual(len(warnings), 1)

    def test_send_text_stops_after_failed_chunk(self):
        import unittest.mock as mock
        calls = []

        def fail(method, payload, timeout=35):
            calls.append(payload["text"])
            return {"ok": False, "error_code": 400}

        long_text = "\n\n".join("وشە " * 900 for _ in range(3))
        with mock.patch.object(bot, "tg_call", side_effect=fail), \
                mock.patch.object(bot.time, "sleep", lambda s: None):
            bot.send_text(1, long_text)
        self.assertEqual(len(calls), 1)  # no chunks after the hole
        # Two transient failures then success: third attempt sends.
        seq = [{"ok": False, "error_code": 502},
               {"ok": False, "error_code": 503}, {"ok": True}]
        with mock.patch.object(bot, "tg_call",
                               side_effect=lambda m, p, timeout=35: seq.pop(0)), \
                mock.patch.object(bot.time, "sleep", lambda s: None):
            bot.send_text(1, "سڵاو")
        self.assertEqual(seq, [])


class TestCycleD2143VerbatimSpeed(unittest.TestCase):
    """Cycle D 2026-12-26 21:43: verbatim spans, no-letter passthrough,
    idiom prefilter, length-sorted batches, fallback cap, token cap."""

    def setUp(self):
        self._engine = bot.get_engine
        self._fallback = bot._fallback
        self._send = bot.send_text
        self._tg = bot.tg_call
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot._fallback = self._fallback
        bot.send_text = self._send
        bot.tg_call = self._tg
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        bot._rate.clear()

    def _fake_engine(self, calls=None):
        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                if calls is not None:
                    calls.append(list(texts))
                return ["وەرگێڕدرا"] * len(texts)
        bot.get_engine = lambda: FakeEngine()

    def test_no_letter_passthrough_no_model(self):
        calls = []
        self._fake_engine(calls)
        for text in ("😀😀😀", "12345", "+964 750 123 4567",
                     "2026-12-26", "12:30", "★★★★★"):
            self.assertEqual(bot.translate_text(text, "en", "ckb"), text)
        self.assertEqual(calls, [])  # model never touched

    def test_url_email_mention_code_preserved(self):
        self._fake_engine()
        out = bot.translate_text(
            "Visit https://example.com/news?id=42. Tell me later "
            "please.", "en", "ckb")
        self.assertIn("https://example.com/news?id=42", out)
        self.assertNotIn("⟦KT", out)
        out = bot.translate_text(
            "Send `print(x)` to ahmad@example.com or "
            "@givara_channel_bot today please", "en", "ckb")
        self.assertIn("`print(x)`", out)
        self.assertIn("ahmad@example.com", out)
        self.assertIn("@givara_channel_bot", out)
        # Code block spacing/blank lines survive the polisher.
        out = bot.translate_text(
            "Run this:\n```\nx  =  1\n\n\ny = 2\n```\nDone now please",
            "en", "ckb")
        self.assertIn("x  =  1\n\n\ny = 2", out)
        # Trailing sentence punctuation stays outside the link.
        protected, verbatim = bot._extract_verbatim(
            "see (https://example.com/a).")
        self.assertEqual(list(verbatim.values()),
                         ["https://example.com/a"])

    def test_lone_link_or_emoji_echoed_without_header(self):
        sent = []
        bot.send_text = lambda chat_id, text, reply_markup=None: \
            sent.append(text)
        bot.tg_call = lambda method, payload=None, timeout=35: \
            {"ok": True}
        for i, text in enumerate(
                ("https://example.com/news?id=42", "😀😀😀", "12345")):
            bot.handle_message(
                {"chat": {"id": 111, "type": "private"},
                 "from": {"id": 920000 + i}, "text": text},
                {"offset": 0, "users": {}})
            self.assertEqual(sent[-1], text)  # no language header

    def test_idiom_prefilter_still_matches(self):
        # Turkish uppercase I/ı: lower() alone split this pair.
        _, ph = core.protect_idioms("KOLAYLIKLAR DILERIM", "tr", "ckb")
        self.assertEqual(len(ph), 1)
        _, ph = core.protect_idioms(
            "I can’t wrap my head around it", "en", "ckb")
        self.assertEqual(len(ph), 1)
        protected, ph = core.protect_idioms(
            "Hello, how are you today?", "en", "ckb")
        self.assertEqual(ph, {})
        self.assertEqual(protected, "Hello, how are you today?")
        # Arabic definite/proclitic forms still scan fully.
        _, ph = core.protect_idioms("ومجلس الأمن الدولي", "ar", "ckb")
        self.assertEqual(len(ph), 1)

    def test_batches_sorted_by_length_order_kept(self):
        calls = []

        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                calls.append(list(texts))
                return [f"T{len(t)}" for t in texts]

        bot.get_engine = lambda: FakeEngine()
        lines = [
            "The committee met in the city to discuss the new "
            "school building project and its annual budget"
            + " today" * i + "."
            for i in range(40)]
        out = bot.translate_text("\n".join(lines), "en", "ckb")
        self.assertEqual([len(c) for c in calls], [32, 8])
        for batch in calls:  # similar lengths together (less padding)
            lengths = [len(t) for t in batch]
            self.assertEqual(lengths, sorted(lengths, reverse=True))
        # Message order is the input order, not the batch order.
        # Batch 108: final source period is restored on output.
        self.assertEqual(out.split("\n"),
                         [f"T{len(line)}" for line in lines[:-1]]
                         + [f"T{len(lines[-1])}."])

    def test_fallback_stops_after_two_failures(self):
        class EmptyEngine:
            def translate_many(self, texts, src, tgt):
                return [""] * len(texts)

        calls = []

        class BoomFallback:
            def translate(self, text, src, tgt):
                calls.append(text)
                raise RuntimeError("network down")

        bot.get_engine = lambda: EmptyEngine()
        bot._fallback = BoomFallback()
        good = ("People are walking in the park near the river "
                "this morning.")
        bot._chunk_cache_put(good, "en", "ckb", "خەڵک دەڕۆن")
        bad = [f"The weather report number {i} describes sunny "
               f"mountains near the old village and river."
               for i in range(6)]
        out = bot.translate_text("\n".join([good] + bad), "en", "ckb")
        self.assertIn("خەڵک دەڕۆن", out)
        self.assertEqual(len(calls), 2)  # not 6 x 2 endpoints

    def test_engine_splits_over_token_cap(self):
        engine = object.__new__(bot.NLLBEngine)

        class FakeSP:
            def encode(self, text, out_type=str):
                return list(text)  # one token per char

            def decode(self, tokens):
                return "".join(tokens)

        seen = []

        class FakeTranslator:
            def translate_batch(self, sources, target_prefix,
                                beam_size, max_decoding_length):
                seen.extend(len(s) for s in sources)

                class R:
                    pass
                out = []
                for s, prefix in zip(sources, target_prefix):
                    r = R()
                    r.hypotheses = [prefix + s[1:-1]]
                    out.append(r)
                return out

        engine.sp = FakeSP()
        engine.translator = FakeTranslator()
        import threading
        engine.lock = threading.Lock()
        out = engine.translate_many(["x" * 1000, "hello world"],
                                    "en", "ckb")
        self.assertTrue(all(n <= 422 for n in seen))  # 420 + src + </s>
        self.assertEqual(out[0].count("x"), 1000)  # nothing truncated
        self.assertEqual(out[1], "hello world")


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestCycleD0143FormattingChunking(unittest.TestCase):
    """Cycle D 2026-12-27 01:43: idiom line breaks, hashtag verbatim,
    no-letter chunks, grapheme-safe Telegram split, abbreviation and
    clause-aware chunking, exact commands, callback rate limit,
    state backup."""

    def setUp(self):
        self._engine = bot.get_engine
        self._send = bot.send_text
        self._tg = bot.tg_call
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        bot._rate.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot.send_text = self._send
        bot.tg_call = self._tg
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        bot._rate.clear()

    def _fake_engine(self, calls=None):
        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                if calls is not None:
                    calls.append(list(texts))
                return [t.upper() for t in texts]
        bot.get_engine = lambda: FakeEngine()

    def test_idiom_keeps_line_and_paragraph_breaks(self):
        self._fake_engine()
        out = bot.translate_text(
            "first line here\nbreak the ice\nlast line here",
            "en", "ckb")
        self.assertEqual(out.count("\n"), 2)
        out = bot.translate_text(
            "first para here\n\nbreak the ice", "en", "ckb")
        self.assertIn("\n\n", out)
        out = bot.translate_text(
            "break the ice\n\nsecond para here", "en", "ckb")
        self.assertIn("\n\n", out)

    def test_hashtag_verbatim_number_sign_not(self):
        self._fake_engine()
        out = bot.translate_text(
            "We visited #Erbil yesterday with friends", "en", "ckb")
        self.assertIn("#Erbil", out)
        self.assertNotIn("#ERBIL", out)
        protected, verbatim = bot._extract_verbatim(
            "see #هەولێر and #123 and a#b today")
        self.assertEqual(list(verbatim.values()), ["#هەولێر"])

    def test_no_letter_lines_skip_model(self):
        calls = []
        self._fake_engine(calls)
        out = bot.translate_text(
            "Hello there friend\n!!!\n12345\nHow are you today",
            "en", "ckb")
        flat = [t for batch in calls for t in batch]
        self.assertNotIn("!!!", flat)
        self.assertNotIn("12345", flat)
        self.assertIn("12345", out)

    def test_split_telegram_grapheme_safe_and_indent_kept(self):
        family = "👨‍👩‍👧‍👦"
        chunks = bot.split_telegram(family * 3000)
        self.assertTrue(all(bot._utf16_len(c) <= 4000 for c in chunks))
        for c in chunks:  # no chunk starts/ends mid-grapheme
            self.assertFalse(c.startswith("\u200d"))
            self.assertFalse(c.endswith("\u200d"))
        self.assertEqual("".join(chunks), family * 3000)
        flag = "🇮🇶"
        chunks = bot.split_telegram(flag * 2500, limit=3999)
        self.assertEqual("".join(chunks), flag * 2500)
        self.assertTrue(all(len(c) % 2 == 0 for c in chunks))
        code = "\n".join(f"    x{i} = {i}" for i in range(600))
        chunks = bot.split_telegram(code)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(chunks[1].startswith("    x"))

    def test_abbreviation_not_a_chunk_boundary(self):
        text = ("Dr. Smith met Mr. Jones in Washington. " * 30).strip()
        chunks = bot.split_sentences(text)
        for c in chunks:
            self.assertFalse(c.endswith(("Dr.", "Mr.")))
        text = ("The U.S. Army said e.g. this works well. " * 30).strip()
        for c in bot.split_sentences(text):
            self.assertFalse(c.endswith(("U.S.", "e.g.")))

    def test_hard_split_breaks_at_clause_not_mid_item(self):
        text = ", ".join(f"item number {i} from the market"
                          for i in range(80))
        chunks = bot.split_sentences(text)
        self.assertTrue(all(len(c) <= 800 for c in chunks))
        # Words preserved in order; chunks end at an item boundary.
        self.assertEqual(" ".join(chunks).split(), text.split())
        for c in chunks[:-1]:
            self.assertTrue(c.endswith(","), c[-40:])

    def test_exact_commands_and_to_usage(self):
        sent = []
        bot.send_text = lambda chat_id, text, reply_markup=None: \
            sent.append(text)
        bot.tg_call = lambda method, payload=None, timeout=35: \
            {"ok": True}
        state = {"offset": 0, "users": {}}
        cases = [
            ("/startxyz", "ئەو فەرمانە ناناسم"),
            ("/helpme", "ئەو فەرمانە ناناسم"),
            ("/start@givara_channel_bot", "سڵاو"),
            ("/start payload", "سڵاو"),
            ("/to en", "بەکارهێنان"),
            ("/to xx سڵاو", "بەکارهێنان"),
        ]
        for i, (text, expect) in enumerate(cases):
            bot._rate.clear()
            bot.handle_message(
                {"chat": {"id": 1, "type": "private"},
                 "from": {"id": 930000 + i}, "text": text}, state)
            self.assertIn(expect, sent[-1], text)

    def test_callback_rate_limited(self):
        sent = []
        bot.send_text = lambda chat_id, text, reply_markup=None: \
            sent.append(text)
        bot.tg_call = lambda method, payload=None, timeout=35: \
            {"ok": True}
        state = {"offset": 0, "users": {}}
        for i in range(30):
            bot.handle_callback(
                {"id": str(i), "data": "lang:en",
                 "from": {"id": 940000},
                 "message": {"chat": {"id": 1, "type": "private"}}},
                state)
        self.assertLessEqual(len(sent), 20)

    def test_state_backup_recovers_offset(self):
        import json
        import tempfile
        old = bot.STATE_FILE
        try:
            with tempfile.TemporaryDirectory() as tmp:
                bot.STATE_FILE = os.path.join(tmp, "state.json")
                bot.save_state({"offset": 41, "users": {}})
                bot.save_state({"offset": 42, "users": {}})
                with open(bot.STATE_FILE, "w") as fh:
                    fh.write("{corrupt")
                self.assertEqual(bot.load_state()["offset"], 41)
        finally:
            bot.STATE_FILE = old


class TestCycleD0543NumbersCommands(unittest.TestCase):
    """Cycle D 2026-12-27 05:43: structured numbers verbatim,
    markdown link target, own-bot commands, tab/NBSP hard split,
    Telegram CRLF/indent."""

    def setUp(self):
        self._engine = bot.get_engine
        self._send = bot.send_text
        self._tg = bot.tg_call
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        bot._rate.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot.send_text = self._send
        bot.tg_call = self._tg
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        bot._rate.clear()

    def _fake_engine(self, calls=None):
        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                if calls is not None:
                    calls.append(list(texts))
                return [t.upper() for t in texts]
        bot.get_engine = lambda: FakeEngine()

    def test_structured_numbers_verbatim_small_numbers_not(self):
        self._fake_engine()
        out = bot.translate_text(
            "Call +964 750 123 4567 on 27/12/2026 at 14:30 please",
            "en", "ckb")
        for span in ("+964 750 123 4567", "27/12/2026", "14:30"):
            self.assertIn(span, out)
        out = bot.translate_text(
            "It costs $1,250.50, tax 25%, account 1234567890 today",
            "en", "ckb")
        for span in ("$1,250.50", "25%", "1234567890"):
            self.assertIn(span, out)
        # A plain small number still reaches the model.
        calls = []
        self._fake_engine(calls)
        bot.translate_text("I have 3 brothers at home", "en", "ckb")
        self.assertIn("3", " ".join(t for b in calls for t in b))

    def test_markdown_link_target_kept_text_translates(self):
        self._fake_engine()
        out = bot.translate_text(
            "Read [the news](https://example.com/a_(b)) now please",
            "en", "ckb")
        self.assertIn("](https://example.com/a_(b))", out)
        self.assertIn("[THE NEWS](", out)  # text translated, no gap

    def test_own_bot_commands_only(self):
        sent = []
        bot.send_text = lambda chat_id, text, reply_markup=None: \
            sent.append(text)
        bot.tg_call = lambda method, payload=None, timeout=35: \
            {"ok": True}
        state = {"offset": 0, "users": {}}
        cases = [
            ("/to@givara_channel_bot en سڵاو", "Hello"),
            ("/lang@OtherBot", "ئەو فەرمانە ناناسم"),
            ("/start@OtherBot", "ئەو فەرمانە ناناسم"),
        ]
        for i, (text, expect) in enumerate(cases):
            bot._rate.clear()
            bot.handle_message(
                {"chat": {"id": 1, "type": "private"},
                 "from": {"id": 950000 + i}, "text": text}, state)
            self.assertIn(expect, sent[-1], text)

    def test_hard_split_tab_and_nbsp_not_mid_word(self):
        for sep in ("\t", "\u00a0"):
            text = sep.join(["word"] * 200)
            chunks = bot.split_sentences(text, max_len=97)
            self.assertTrue(all(len(c) <= 97 for c in chunks))
            self.assertEqual(" ".join(chunks).split(), ["word"] * 200)

    def test_split_telegram_crlf_and_first_indent(self):
        chunks = bot.split_telegram("line one\r\n" * 400)
        self.assertTrue(all("\r" not in c for c in chunks))
        code = "\n".join(f"    x{i} = {i}" for i in range(600))
        chunks = bot.split_telegram(code)
        self.assertTrue(chunks[0].startswith("    x0"))
        self.assertTrue(chunks[1].startswith("    x"))


class TestCycleD0943BatchVerbatimCache(unittest.TestCase):
    """Cycle D 2026-12-27 09:43: fragment batching, local phone /
    IP / grouped-number verbatim, code-spacing cache key, CR
    normalisation, quoted sentence ends, tab/NBSP Telegram breaks."""

    def setUp(self):
        self._engine = bot.get_engine
        self._fallback = bot._fallback
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot._fallback = self._fallback
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def _fake_engine(self, calls=None):
        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                if calls is not None:
                    calls.append(list(texts))
                return [f"<{t}>" for t in texts]
        bot.get_engine = lambda: FakeEngine()

        class BoomFallback:
            def translate(self, text, src, tgt):
                raise RuntimeError("network down")
        bot._fallback = BoomFallback()

    def test_many_links_share_batched_model_calls(self):
        calls = []
        self._fake_engine(calls)
        text = " ".join(
            f"link{i} https://example.com/{i} word{i}"
            for i in range(20))
        out = bot.translate_text(text, "en", "ckb")
        # 41 fragments, but one batched model call, not 41.
        self.assertEqual(len(calls), 1)
        for i in range(20):
            self.assertIn(f"https://example.com/{i}", out)

    def test_local_phone_ip_grouped_numbers_verbatim(self):
        cases = {
            "Call me on 0750 123 4567 tomorrow": "0750 123 4567",
            "Call me on +9647501234567 tomorrow": "+9647501234567",
            "The server is at 192.168.1.1 now": "192.168.1.1",
            "Version 2.5.1.3 is out now": "2.5.1.3",
            "It costs 50,000 dinars today": "50,000",
            "It costs 1,250.50 dollars today": "1,250.50",
            "Meet at 2:30pm tomorrow please": "2:30pm",
            "Meet at 14:30:05.123 exactly": "14:30:05.123",
            "Date is 2026-12-27T09:43 today": "2026-12-27T09:43",
            "My IBAN is IQ98NBIQ850123456789012 today":
                "IQ98NBIQ850123456789012",
            "Coordinates are 36.1901 exactly": "36.1901",
            'Read [the news](https://example.com/a "the title") today':
                '](https://example.com/a "the title")',
            "Go to <https://example.com/path> please":
                "<https://example.com/path>",
        }
        for text, span in cases.items():
            with self.subTest(text=text):
                _protected, verbatim = bot._extract_verbatim(text)
                self.assertIn(span, list(verbatim.values()))

    def test_plain_small_numbers_still_translate(self):
        _protected, verbatim = bot._extract_verbatim(
            "I have 3 brothers and 25 percent left")
        self.assertEqual(verbatim, {})

    def test_cache_key_code_spacing_not_collapsed(self):
        self._fake_engine()
        first = bot.translate_text("Run `x  =  1` now please",
                                   "en", "ckb")
        second = bot.translate_text("Run `x = 1` now please",
                                    "en", "ckb")
        self.assertIn("`x  =  1`", first)
        self.assertIn("`x = 1`", second)
        self.assertNotIn("`x  =  1`", second)

    def test_cr_line_endings_normalised(self):
        self._fake_engine()
        out = bot.translate_text(
            "The committee met today\rThe budget was approved",
            "en", "ckb")
        self.assertNotIn("\r", out)
        self.assertIn("\n", out)

    def test_quoted_sentence_end_splits(self):
        text = ('He said "we are leaving the city tomorrow morning." '
                "Then everyone stood up and walked out of the hall.")
        chunks = bot.split_sentences(text, max_len=60)
        self.assertEqual(len(chunks), 2)
        self.assertTrue(chunks[0].endswith('morning."'))
        chunks = bot.split_sentences(
            "سڵاو!چۆنیت ئەمڕۆ هاوڕێکەم", max_len=800)
        self.assertEqual(chunks, ["سڵاو! چۆنیت ئەمڕۆ هاوڕێکەم"])

    def test_split_telegram_tab_nbsp_breaks(self):
        for sep in ("\t", "\u00a0"):
            text = sep.join(["alpha", "beta"] * 200)
            chunks = bot.split_telegram(text, limit=50)
            self.assertTrue(chunks)
            for chunk in chunks:
                self.assertLessEqual(bot._utf16_len(chunk), 50)
                for token in chunk.replace(sep, " ").split():
                    self.assertIn(token, ("alpha", "beta"))
        self.assertEqual(
            bot.split_telegram("hello" + " " * 5000 + "world"),
            ["hello", "world"])

    def test_fragment_all_fail_raises_not_echo(self):
        class EmptyEngine:
            def translate_many(self, texts, src, tgt):
                return [""] * len(texts)
        bot.get_engine = lambda: EmptyEngine()

        class BoomFallback:
            def translate(self, text, src, tgt):
                raise RuntimeError("network down")
        bot._fallback = BoomFallback()
        with self.assertRaises(RuntimeError):
            bot.translate_text(
                "The committee discussed the budget "
                "https://example.com/a during the meeting",
                "en", "ckb")



class TestCycleD1343IdentifiersFormattingCache(unittest.TestCase):
    """Cycle D 2026-12-27 13:43: structured identifiers and
    markdown markers verbatim, CJK sentence splits, cache-key
    normalisation, code-fence Telegram chunks, MyMemory pieces."""

    def setUp(self):
        self._engine = bot.get_engine
        self._fallback = bot._fallback
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot._fallback = self._fallback
        bot._chunk_cache.clear()
        bot._translate_cache.clear()

    def _fake_engine(self, calls=None):
        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                if calls is not None:
                    calls.append(list(texts))
                return [f"<{t}>" for t in texts]
        bot.get_engine = lambda: FakeEngine()

        class BoomFallback:
            def translate(self, text, src, tgt):
                raise RuntimeError("network down")
        bot._fallback = BoomFallback()

    def test_structured_identifiers_verbatim(self):
        cases = {
            "Card 4111 1111 1111 1111 expires soon":
                "4111 1111 1111 1111",
            "Card 3782-822463-10005 expires soon":
                "3782-822463-10005",
            "IBAN IQ98 NBIQ 8501 2345 6789 01 please":
                "IQ98 NBIQ 8501 2345 6789 01",
            "UUID 550e8400-e29b-41d4-a716-446655440000 here":
                "550e8400-e29b-41d4-a716-446655440000",
            "Wallet 0x742d35Cc6634C0532925a3b844Bc454e4438f44e here":
                "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
            "MAC 00:1B:44:11:3A:B7 here": "00:1B:44:11:3A:B7",
            "DOI 10.1000/xyz123 here": "10.1000/xyz123",
            "ISBN 978-3-16-148410-0 here": "978-3-16-148410-0",
            "Open report.pdf please": "report.pdf",
            "Path /home/ali/documents/file.txt here":
                "/home/ali/documents/file.txt",
            "Home ~/documents/file.txt here": "~/documents/file.txt",
            "Run --verbose with $HOME and ${PATH} now": "--verbose",
            "Call (0750) 123-4567 today": "(0750) 123-4567",
            "Call +964 (750) 123 4567 today": "+964 (750) 123 4567",
            "Time zone UTC+03:00 here": "UTC+03:00",
            "At 36.1901° N today": "36.1901° N",
            "It is 25°C today": "25°C",
            "Speed 100 km/h today": "100 km/h",
            "Version v1.2 is out": "v1.2",
            "Use &amp; entity": "&amp;",
        }
        for text, span in cases.items():
            with self.subTest(text=text):
                _protected, verbatim = bot._extract_verbatim(text)
                self.assertIn(span, list(verbatim.values()))
        _protected, verbatim = bot._extract_verbatim(
            r"Path C:\Users\Ali\Documents\file.txt here")
        self.assertIn(r"C:\Users\Ali\Documents\file.txt",
                      list(verbatim.values()))
        # Ordinary prose is not captured.
        _protected, verbatim = bot._extract_verbatim(
            "I have 3 brothers and we left on 27/12/2026 together")
        self.assertNotIn("3", list(verbatim.values()))

    def test_markdown_markers_kept_text_translates(self):
        self._fake_engine()
        out = bot.translate_text(
            "# Title here\n- Buy milk\n1. Call mom\n> Quote here",
            "en", "ckb")
        self.assertTrue(out.startswith("# "))
        self.assertIn("\n- <", out)
        self.assertIn("\n1. <", out)
        self.assertIn("\n> <", out)
        out = bot.translate_text("**Hello** world today", "en", "ckb")
        self.assertTrue(out.startswith("**"))
        self.assertIn("** <", out)
        out = bot.translate_text("Hello <b>world</b> today",
                                 "en", "ckb")
        self.assertIn("<b>", out)
        self.assertIn("</b>", out)
        out = bot.translate_text("| Name | Age |", "en", "ckb")
        self.assertTrue(out.startswith("|"))
        self.assertTrue(out.endswith("|"))

    def test_cjk_sentences_split_and_clause_cut(self):
        text = "、".join(["你好世界这是一个测试"] * 200) + "。"
        chunks = bot.split_sentences(text, max_len=200)
        self.assertTrue(all(len(c) <= 200 for c in chunks))
        self.assertTrue(all(c.endswith(("、", "。"))
                            for c in chunks))
        chunks = bot.split_sentences(
            "你好世界。今天天气很好。明天我们去学校。", max_len=12)
        self.assertEqual(len(chunks), 3)
        chunks = bot.split_sentences(
            "Wait...then we left the hall together", max_len=12)
        self.assertTrue(chunks[0].startswith("Wait..."))

    def test_cache_key_variants_share_entry(self):
        import unicodedata
        self.assertEqual(bot._cache_key_text("café today"),
                         bot._cache_key_text(
                             unicodedata.normalize("NFD",
                                                   "café today")))
        self.assertEqual(bot._cache_key_text("don't go"),
                         bot._cache_key_text("don’t go"))
        self.assertEqual(bot._cache_key_text("می‌خواهم"),
                         bot._cache_key_text("می خواهم"))
        # Chunk cache folds ي/ك; whole-message key must not, so a
        # verbatim hashtag keeps the sender's own spelling.
        self.assertEqual(
            bot._cache_key_text("سلام عليكم", fold_arabic=True),
            bot._cache_key_text("سلام علیکم", fold_arabic=True))
        self.assertNotEqual(bot._cache_key_text("سلام عليكم"),
                            bot._cache_key_text("سلام علیکم"))

    def test_split_telegram_code_fence_closed_reopened(self):
        text = "```python\n" + "x = 1\n" * 1000 + "```"
        chunks = bot.split_telegram(text)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(bot._utf16_len(chunk), 4000)
            self.assertTrue(chunk.startswith("```python"))
            self.assertTrue(chunk.rstrip().endswith("```"))
        joined = "\n".join(chunks)
        self.assertEqual(joined.count("x = 1"), 1000)

    def test_mymemory_long_chunk_sent_in_pieces(self):
        engine = bot.WebFallbackEngine()
        seen = []

        def fake_google(text, src, tgt):
            raise RuntimeError("google down")

        def fake_mymemory(text, src, tgt):
            seen.append(text)
            self.assertLessEqual(len(text.encode("utf-8")), 500)
            return f"<{text}>"

        engine._google = fake_google
        engine._mymemory = fake_mymemory
        text = " ".join(
            ["The committee discussed the annual budget today."] * 30)
        out = engine.translate(text, "en", "ckb")
        self.assertGreater(len(seen), 1)
        self.assertIn("committee", out)


class TestCycleD1743_1227VerbatimCache(unittest.TestCase):
    """Cycle D 2026-12-27 17:43: identifiers/units/domains verbatim,
    invisible-char cache keys."""

    def spans(self, text):
        return list(bot._extract_verbatim(text)[1].values())

    def test_ip_port_and_semver_tail(self):
        self.assertEqual(self.spans("server 192.168.1.1:8080 down"),
                         ["192.168.1.1:8080"])
        self.assertEqual(self.spans("v2.0.0-beta.1 released"),
                         ["v2.0.0-beta.1"])

    def test_negative_temperature_keeps_minus(self):
        self.assertEqual(self.spans("it is -5°C outside"), ["-5°C"])

    def test_files_and_bare_domains(self):
        self.assertEqual(
            self.spans("archive.tar.gz script.sh config.yaml data.db"),
            ["archive.tar.gz", "script.sh", "config.yaml", "data.db"])
        self.assertEqual(self.spans("visit example.com/path?q=1 now"),
                         ["example.com/path?q=1"])
        self.assertEqual(self.spans("go to t.me/kurdishglobalnews"),
                         ["t.me/kurdishglobalnews"])
        # Ordinary dotted words are not domains.
        self.assertEqual(self.spans("e.g. this one"), [])
        self.assertEqual(self.spans("U.S. Army base"), [])

    def test_codes_ranges_ratio_fraction_units(self):
        self.assertEqual(
            self.spans("order #12345 ticket ORD-2026-1234 flight EK215"),
            ["#12345", "ORD-2026-1234", "EK215"])
        self.assertEqual(self.spans("10-20 people, ratio 16:9, half 1/2"),
                         ["10-20", "16:9", "1/2"])
        self.assertEqual(self.spans("70kg and 180cm, 60km/h"),
                         ["70kg", "180cm", "60km/h"])
        self.assertEqual(self.spans("rgb(255, 87, 51) orange"),
                         ["rgb(255, 87, 51)"])
        self.assertEqual(
            self.spans("bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"),
            ["bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"])

    def test_dms_coordinates(self):
        self.assertEqual(self.spans("36°11'24\"N 44°00'34\"E"),
                         ["36°11'24\"N", "44°00'34\"E"])

    def test_invisible_chars_share_cache_key(self):
        self.assertEqual(bot._cache_key_text("hello\u200bworld"),
                         bot._cache_key_text("helloworld"))
        self.assertEqual(bot._cache_key_text("\ufeffhello world"),
                         bot._cache_key_text("hello world"))
        self.assertEqual(bot._cache_key_text("سڵاو\u0640 چۆنیت"),
                         bot._cache_key_text("سڵاو چۆنیت"))


class TestCycleD2143(unittest.TestCase):
    """Cycle D 2026-12-27 21:43: IPv6/hash/LaTeX/cashtag/arXiv/
    ORCID-ISSN-X/phone-ext/currency/semver/footnote verbatim,
    tag-flag + Hangul-jamo grapheme-safe Telegram splits."""

    def spans(self, text):
        return list(bot._extract_verbatim(text)[1].values())

    def test_ipv6_forms(self):
        self.assertEqual(
            self.spans("to 2001:db8:85a3::8a2e:370:7334 now"),
            ["2001:db8:85a3::8a2e:370:7334"])
        self.assertEqual(
            self.spans("to fe80::1ff:fe23:4567:890a%eth0 now"),
            ["fe80::1ff:fe23:4567:890a%eth0"])
        self.assertEqual(self.spans("local ::1 here"), ["::1"])
        self.assertEqual(
            self.spans("mapped ::ffff:192.168.1.1 here"),
            ["::ffff:192.168.1.1"])
        self.assertEqual(
            self.spans("at [2001:db8::1]:8080 here"),
            ["[2001:db8::1]:8080"])
        self.assertEqual(
            self.spans("full 2001:0db8:85a3:0000:0000:8a2e:0370:7334 x"),
            ["2001:0db8:85a3:0000:0000:8a2e:0370:7334"])
        # Prose :: and times/MACs are not IPv6.
        self.assertEqual(self.spans("std::vector and a::b"), [])
        self.assertEqual(self.spans("at 12:30:45 sharp"), ["12:30:45"])

    def test_hex_hashes(self):
        sha = ("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934"
               "ca495991b7852b855")
        self.assertEqual(self.spans(f"hash {sha} empty"), [sha])
        git = "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"
        self.assertEqual(self.spans(f"commit {git} fix"), [git])
        # Short / all-letter tokens stay ordinary words.
        self.assertEqual(self.spans("word deadbeefcafe here"), [])

    def test_latex_and_cashtag(self):
        self.assertEqual(self.spans("formula $E = mc^2$ famous"),
                         ["$E = mc^2$"])
        self.assertEqual(self.spans("$$x^2 + y^2 = z^2$$ here"),
                         ["$$x^2 + y^2 = z^2$$"])
        self.assertEqual(self.spans(r"math \(x^2+y^2\) here"),
                         [r"\(x^2+y^2\)"])
        self.assertEqual(self.spans(r"math \[E=mc^2\] here"),
                         [r"\[E=mc^2\]"])
        self.assertEqual(self.spans("buy $AAPL and $BRK.B today"),
                         ["$AAPL", "$BRK.B"])
        # Two prices are not swallowed as one math span.
        self.assertEqual(self.spans("prices $5 and $10 total"),
                         ["$5", "$10"])

    def test_arxiv_orcid_issn_x(self):
        self.assertEqual(self.spans("paper arXiv:2401.12345v2 out"),
                         ["arXiv:2401.12345v2"])
        self.assertEqual(self.spans("old hep-th/9901001 paper"),
                         ["hep-th/9901001"])
        self.assertEqual(
            self.spans("orcid 0000-0002-1825-009X here"),
            ["0000-0002-1825-009X"])
        self.assertEqual(self.spans("issn 2049-363X here"),
                         ["2049-363X"])

    def test_phone_extension_and_us_dashed(self):
        self.assertEqual(
            self.spans("call +1 555 123 4567 x123 please"),
            ["+1 555 123 4567 x123"])
        self.assertEqual(
            self.spans("call 555-123-4567 ext. 89 please"),
            ["555-123-4567 ext. 89"])
        self.assertEqual(
            self.spans("call +964 750 123 4567 ext 42 please"),
            ["+964 750 123 4567 ext 42"])

    def test_currency_symbols_and_suffix(self):
        self.assertEqual(
            self.spans("₹500 ₽2000 ₩5000 ₺300"),
            ["₹500", "₽2000", "₩5000", "₺300"])
        self.assertEqual(self.spans("500€ and 50¢ and 100₹"),
                         ["500€", "50¢", "100₹"])

    def test_semver_prerelease_and_ranges(self):
        self.assertEqual(self.spans("version 1.2.3-beta.1 alone"),
                         ["1.2.3-beta.1"])
        self.assertEqual(
            self.spans("needs >=1.2.3 and <2.0.0 or ^1.2.3 ~1.2"),
            [">=1.2.3", "<2.0.0", "^1.2.3", "~1.2"])
        # 4-part IP still whole, plain small numbers still free.
        self.assertEqual(self.spans("ip 192.168.1.1:8080 here"),
                         ["192.168.1.1:8080"])
        self.assertEqual(self.spans("3 cats and 5 dogs"), [])
        self.assertEqual(self.spans("#123 small"), [])

    def test_footnote_ref_spoiler_underline(self):
        self.assertEqual(self.spans("text[^1] and more[^note]"),
                         ["[^1]", "[^note]"])
        protected, verbatim = bot._extract_verbatim(
            "see [the guide][1] now")
        self.assertEqual(list(verbatim.values()), ["[", "][1]"])
        self.assertIn("the guide", protected)
        self.assertEqual(
            self.spans("||secret|| and __under__ text"),
            ["||", "||", "__", "__"])

    def test_split_telegram_tag_flag_and_jamo(self):
        england = ("\U0001f3f4\U000e0067\U000e0062\U000e0065"
                   "\U000e006e\U000e0067\U000e007f")
        chunks = bot.split_telegram(england * 1000)
        self.assertEqual("".join(chunks), england * 1000)
        for chunk in chunks:
            self.assertTrue(chunk.startswith("\U0001f3f4"))
            self.assertTrue(chunk.endswith("\U000e007f"))
        jamo = "\u1100\u1161\u11a8"
        chunks = bot.split_telegram(jamo * 3000)
        self.assertEqual("".join(chunks), jamo * 3000)
        for chunk in chunks:
            self.assertTrue(chunk.startswith("\u1100"))
            self.assertTrue(chunk.endswith("\u11a8"))


class TestAudit20261227LongText(unittest.TestCase):
    """22:45: quotes/bot/from-now-on/check + natural phrases must
    survive embedded in a long paragraph, not only standalone."""

    LONG = ("ئەمە دەقێکی درێژە بۆ تاقیکردنەوە و دەمەوێت بزانم ئایا "
            "وەرگێڕانەکە دروستە یان نا، بە قوربانت، دەستت خۆش بۆ "
            "یارمەتییەکەت، سەرت مەیەشینە ئەگەر درەنگ بوو، لەم ساتەوە "
            "بۆتەکە بپشکنە و پێم بڵێ «باشە» یان نا، چونکە ئەمە گرنگە "
            "بۆ هەموومان.")

    def setUp(self):
        self._engine = bot.get_engine

        class FakeEngine:
            name = "fake"

            def translate_many(self, texts, src, tgt):
                return ["[EN:" + t + "]" for t in texts]

        bot.get_engine = lambda: FakeEngine()
        bot._translate_cache.clear()
        bot._chunk_cache.clear()

    def tearDown(self):
        bot.get_engine = self._engine
        bot._translate_cache.clear()
        bot._chunk_cache.clear()

    def test_quoted_phrase_keeps_quotes(self):
        self.assertEqual(
            bot.translate_text("«باشە»", "ckb", "en"), "\"It's okay\"")

    def test_long_paragraph_embedded(self):
        out = bot.translate_text(self.LONG, "ckb", "en")
        for expected in ["my dear, thank you",
                         "don't worry about it", "from now on",
                         "check the bot", "\"It's okay\""]:
            self.assertIn(expected, out)
        for wrong in ["bottle", "sacrificing", "waving",
                      "shaking your head", "from this year",
                      "⁇", "«", "»", "my dear،"]:
            self.assertNotIn(wrong, out)

    def test_standalone_sentence(self):
        self.assertEqual(
            bot.translate_text("لەم ساتەوە بۆتەکە بپشکنە", "ckb", "en"),
            "From now on, check the bot")


class TestAudit20261227_2250LongText(unittest.TestCase):
    """4-sentence long text: no sentence may vanish, no ⟧ leak."""

    TEXT_EN = ("The committee approved the budget on Tuesday "
               "morning. Farmers in the village planted wheat "
               "before the rain arrived. The old bridge connects "
               "the two sides of the river. Students gathered in "
               "the library to prepare for the exam.")

    def _with_fake_engine(self, fn):
        calls = []

        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                calls.append(list(texts))
                return ["وەرگێڕان."] * len(texts)

        real = bot.get_engine
        bot.get_engine = lambda: FakeEngine()
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        try:
            return fn(calls)
        finally:
            bot.get_engine = real
            bot._chunk_cache.clear()
            bot._translate_cache.clear()

    def test_one_sentence_per_model_chunk(self):
        chunks = bot.split_sentences(self.TEXT_EN, per_sentence=True)
        self.assertEqual(len(chunks), 4)
        for chunk in chunks:
            self.assertTrue(chunk.endswith("."), chunk)
            self.assertNotIn(". ", chunk)

    def test_four_sentences_in_four_out(self):
        def run(calls):
            out = bot.translate_text(self.TEXT_EN, "en", "ckb")
            # Every sentence reached the model as its own chunk...
            sent = [c for batch in calls for c in batch]
            self.assertEqual(len(sent), 4, sent)
            # ...and every sentence is present in the output.
            self.assertEqual(out.count("وەرگێڕان."), 4, out)
            self.assertNotIn("⟧", out)
            self.assertNotIn("⟦", out)
        self._with_fake_engine(run)

    def test_idiom_long_text_no_marker_leak(self):
        text = ("دوێنێ شەو دەمویست بۆتەکە ڕێک بخەم، بەڵام هێڵی "
                "ئینتەرنێت دەبڕا و سیستەمەکە قورس بووە. لە ناکاو "
                "خەبەری داوە کە هەڵکردنەکە نەما و بەڕادەیەک سەرم "
                "لێ دەرناچوو. بە قوربانت دەستت خۆش، سەرت "
                "مەیەشینە، لەم ساتەوە بۆتەکە بپشکنە. سبەی "
                "بەیەکەوە دەچین بۆ بازاڕ و «باشە» دەڵێین.")

        def run(calls):
            out = bot.translate_text(text, "ckb", "en")
            self.assertNotIn("⟧", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("KT", out)
            for expected in ("kept disconnecting", "became slow",
                             "make sense of it", "My dear",
                             "thank you", "don't worry about it",
                             "from now on", "check the bot",
                             "\"It's okay\""):
                self.assertIn(expected, out)
            # No chunk sent to the model packs two sentences.
            for batch in calls:
                for chunk in batch:
                    self.assertNotIn(". ", chunk.rstrip("."), chunk)
        self._with_fake_engine(run)


class TestGeminiBatch1(unittest.TestCase):
    """Gemini Batch 1 six texts: exact outputs, no model needed
    (dictionary/segment paths), no metadata or comma leaks."""

    def _run(self, text):
        corrected = core.correct_sorani(text).text
        return bot.translate_text(corrected, "ckb", "en")

    def test_text1_question_preserved(self):
        self.assertEqual(
            self._run("سلاو هاوری گیان بەرەستی زۆر بیرت دەکەم، "
                      "کەی یەیتەوە بۆ هەولیر با بە یەکەوە "
                      "دابنیشین؟"),
            "Hello, my dear friend, honestly, I miss you a lot, "
            "when are you coming back to Erbil so we can hang "
            "out together?")

    def test_text2_natural_not_literal(self):
        out = self._run(
            "واز لەم مەوزوعە بهینە و سەرت مەیەشینە، بە قوربانت بم "
            "خۆت تێک مەدە، هەموو شتیک چارەسەر دەبیت.")
        self.assertEqual(
            out, "Let this go, and don't worry about it, my dear, "
            "don't stress out, everything will work out.")
        self.assertNotIn("term of endearment", out)
        self.assertNotIn("تاێک", core.correct_sorani(
            "خۆت تێک مەدە").text)

    def test_text3_bot_slow_not_heavy(self):
        self.assertEqual(
            self._run("بۆتەکە ئەمرۆ تۆزیک قورس بووە، هەر کە "
                      "فایلەکەم بۆ نارد هێڵی ئینتەرنێتەکە دەبڕا و "
                      "ئەپدەیتەکە تەواو نەبو."),
            "The bot has been a bit slow today, as soon as I sent "
            "it the file, the internet kept disconnecting, and "
            "the update wasn't finished.")

    def test_text5_quotes_and_thanked(self):
        self.assertEqual(
            self._run("هاوڕێکەم پێی گوتم «ئەگەر بۆتەکە بە باشی "
                      "بپشکنیت، لەم ساتەوە هیچ هەڵەیەک نامێنێت» و "
                      "دەستی خۆش کرد."),
            'My friend told me, "If you check the bot well, from '
            'now on, there will be no errors" and he thanked me.')

    def test_polish_english(self):
        self.assertEqual(
            bot._polish_english(
                "my dear، thank you . the bot It was slow , "
                "Honestly I miss you"),
            "My dear, thank you. The bot it was slow, honestly "
            "I miss you")
        self.assertNotIn("،", bot._polish_english("hello، world"))

    def test_english_grammar_gemini_points(self):
        # 1. Although...but -> Although only.
        self.assertEqual(
            bot._polish_english(
                "Although my friend told me not to, but I have "
                "a gut feeling that it will fail."),
            "Although my friend told me not to, I have a gut "
            "feeling that it will fail.")
        # Gemini Batch 19: even though...but -> even though only.
        self.assertEqual(
            bot._polish_english(
                "Even though he didn't let it show, but it's "
                "better to talk to him."),
            "Even though he didn't let it show, it's better "
            "to talk to him.")
        # 2. No extra comma before that/whether/how.
        for raw, expected in [
                ("The system was so slow, that I could not work.",
                 "The system was so slow that I could not work."),
                ("I have a gut feeling, that this will go to waste.",
                 "I have a gut feeling that this will go to waste."),
                ("I don't know, whether he will take it back.",
                 "I don't know whether he will take it back."),
                ("Maybe you can tell me, how to fix this.",
                 "Maybe you can tell me how to fix this."),
                # Direct question keeps its comma.
                ("Tell me, how are you?",
                 "Tell me, how are you?")]:
            self.assertEqual(bot._polish_english(raw), expected, raw)
        # 3. Quoted/rhetorical question ends with ?
        self.assertEqual(
            bot._polish_english(
                'He said, "Can\'t you see the price is written '
                'on it."'),
            'He said, "Can\'t you see the price is written '
            'on it?"')
        self.assertEqual(
            bot._polish_english(
                "He said, can't you see the price is written "
                "on it."),
            "He said, can't you see the price is written on it?")

    def test_quote_spacing_batch3(self):
        # Gemini Batch 3: spaces around quotes were eaten
        # ('He said "hi" and' -> 'He said"Hi"And').
        cases = [
            ('He said "hello there" and left.',
             'He said "Hello there" and left.'),
            ('She asked "why?" quietly.',
             'She asked "Why?" quietly.'),
            ('It is "fine" now.', 'It is "fine" now.'),
            ('He said, "Can\'t you see it?"',
             'He said, "Can\'t you see it?"'),
            ('"Hello" she said.', '"Hello" she said.'),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)

class TestGeminiBatch4Polish(unittest.TestCase):
    def test_mid_sentence_capitals_and_unclosed_quote(self):
        cases = [
            ("the bot Is slow And The system Failed in Erbil",
             "The bot is slow and the system failed in Erbil"),
            ("Brother, How much is this phone? Honestly It is expensive",
             "Brother, how much is this phone? Honestly it is expensive"),
            ('I asked, "Is everything okay? What happened?',
             'I asked, "Is everything okay? What happened?"'),
            ('He said "hello and left', 'He said "Hello and left"'),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)

class TestGeminiBatch5Polish(unittest.TestCase):
    def test_comma_capitalisation_and_quote_spacing(self):
        cases = [
            ('He said, "Hello, How are you?"',
             'He said, "Hello, how are you?"'),
            ('He said ," hello " , and left.',
             'He said, "hello", and left.'),
            ("Tell me, Whether it will arrive within 24 hours, Please",
             "Tell me whether it will arrive within 24 hours, please"),
            ("Do not just Rush Through It, Please",
             "Do not just rush through it, please"),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)

class TestGeminiBatch6Polish(unittest.TestCase):
    def test_no_space_before_closing_quote(self):
        cases = [
            ('He said "hello " and left.',
             'He said "Hello" and left.'),
            ('She said "yes " , then left.',
             'She said "Yes", then left.'),
            ('He said "hello".', 'He said "Hello".'),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)
            self.assertNotIn(' "', bot._english_grammar(raw)
                             .replace('said "', 'said"'), raw)

class TestGeminiBatch13Polish(unittest.TestCase):
    def test_instagram_capitalised(self):
        self.assertEqual(
            bot._polish_english(
                "a short video for instagram, posted today"),
            "A short video for Instagram, posted today")

class TestGeminiBatch14Polish(unittest.TestCase):
    def test_google_drive_capitalised(self):
        self.assertEqual(
            bot._polish_english(
                "i uploaded them to google drive and sent "
                "you the link"),
            "I uploaded them to Google Drive and sent "
            "you the link")

class TestGeminiBatch23Polish(unittest.TestCase):
    def test_bluetooth_capitalised(self):
        self.assertEqual(
            bot._polish_english(
                "my new bluetooth headphones only connect "
                "on the right side"),
            "My new Bluetooth headphones only connect "
            "on the right side")

class TestGeminiBatch30Polish(unittest.TestCase):
    def test_quote_comma_after_day_phrase(self):
        # Gemini Batch 30: a time/place phrase between the
        # speech verb and the quote still takes the comma
        # ('told me on the first day "Good...' -> 'told me on
        # the first day, "Good...'), but a quoted object does
        # not ('told me the "truth"').
        cases = [
            ('My instructor told me on the first day "Good '
             'driving is not just about driving fast".',
             'My instructor told me on the first day, "Good '
             'driving is not just about driving fast".'),
            ('The manager told us yesterday "Your room is '
             'ready".',
             'The manager told us yesterday, "Your room is '
             'ready".'),
            ('She told them in the morning "Breakfast is at '
             'eight".',
             'She told them in the morning, "Breakfast is at '
             'eight".'),
            ('He told me the "truth" about it.',
             'He told me the "truth" about it.'),
            ('He said "hello there" and left.',
             'He said "Hello there" and left.'),
            ('My friend told me, "If you check the bot well".',
             'My friend told me, "If you check the bot well".'),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)

class TestGeminiBatch40Polish(unittest.TestCase):
    def test_quote_comma_after_before_clause(self):
        # Gemini Batch 40: comma before the quote even when a
        # before-clause intervenes; quoted object stays bare.
        cases = [
            ('He told us to stop at the factory before we '
             'started working "Mud like humans".',
             'He told us to stop at the factory before we '
             'started working, "Mud like humans".'),
            ('She said after we finished eating "Time to go".',
             'She said after we finished eating, "Time to go".'),
            ('He told me the "truth" about it.',
             'He told me the "truth" about it.'),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)

class TestGeminiBatch38Polish(unittest.TestCase):
    def test_though_yet_and_though_but(self):
        # Gemini Batch 38: though...yet (like Although...but)
        # keeps only the first conjunction; a plain yet in a
        # new clause or sentence is untouched.
        cases = [
            ("Though many thought he could not succeed in "
             "this work, yet by his deeds he silenced everyone.",
             "Though many thought he could not succeed in "
             "this work, by his deeds he silenced everyone."),
            ("Even though it rained, yet we went out.",
             "Even though it rained, we went out."),
            ("Although I swallowed water a few times, yet now "
             "I can swim.",
             "Although I swallowed water a few times, now "
             "I can swim."),
            ("Though tired, but he kept working.",
             "Though tired, he kept working."),
            ("He is tired, yet he keeps working.",
             "He is tired, yet he keeps working."),
            ("Although it rained, we went out. Yet the road "
             "was dry.",
             "Although it rained, we went out. Yet the road "
             "was dry."),
        ]
        for raw, expected in cases:
            self.assertEqual(bot._polish_english(raw), expected, raw)

class TestGeminiBatch108TerminalPeriod(unittest.TestCase):
    def test_final_period_restored(self):
        text = ("لەم دوو ڕۆژەدا دۆکی سەندەربۆڵتەکەم کاتێک لە نێوان "
                "دوو شاشەی OLEDدا دەیگۆڕم، هەندێک جار دەرچەی "
                "DisplayPort وێنە نانێرێت و مایکەکە دەپچڕێت؛ "
                "هەرچەندە کێبڵەکەیم گۆڕی و لەسەر پۆرتێکی تر "
                "تاقیم کردەوە، هێشتا لە کاتی گواستنەوەی ڤیدیۆدا "
                "پەیوەندییەکەی بۆ چەند چرکەیەک دەپچڕێت.")
        out = bot.translate_text(text, "ckb", "en")
        self.assertTrue(out.endswith("for a few seconds."), out)


class TestGeminiBatch203QuotedEnglish(unittest.TestCase):
    """Batch 203: «USB-C dock»ەکە بپشکنێتەوە etc. must not split
    at the quotes (person flips, "Heat heat", "all all")."""

    TEXTS = [
        ("کاتێک پێمان گوت «USB-C dock»ـەکە بپشکنێتەوە، یەکسەر گوتی "
         "«بە چاوان» و هەر زوو دەستی پێ کرد. بەڵام دوای نیو کاتژمێر "
         "هاتەوە و گوتی ئەو کارە بووە بە «کێرەی گەرم»، چونکە "
         "کابڵەکە لە بنەڕەتەوە پچڕابوو.",
         'When we told him to check the USB-C dock, he immediately '
         'said "With pleasure" and got right to work. But after '
         "half an hour he came back and said the job had turned "
         "into a chaotic mess, because the cable had snapped at "
         "the base."),
        ("هەرچەندە «compressor»ـی ساردکەرەوەکە تازە گۆڕدرابوو، "
         "دەنگێکی نامۆی دەردەکرد و لە نیوەی شەودا دەکوژایەوە. "
         "بەپێچەوانەی ئەوەی چاوەڕێ دەکرا، کاتێک پلەی گەرمیی "
         "ژوورەکە دادەبەزێت، کارەکەی بە جێگیری دەمێنێتەوە.",
         "Although the refrigerator's compressor had just been "
         "replaced, it made a strange noise and kept switching off "
         "in the middle of the night. Contrary to expectations, "
         "when the room temperature drops, its operation stays "
         "steady."),
        ("هەر لە سەرەتاوە گوتمان «extractor fan»ـەکە بەبێ "
         "«gasket»ـی نوێ دامەنێن، چونکە دووکەڵەکە دەگەڕێتەوە ناو "
         "چێشتخانەکە. ئێستا کە کەس گوێی نەگرت، هەموو دیوارەکان "
         "چەور بوون و هیچ کەسێک ناتوانێت بڵێت هۆکارەکەی نەزانراو بوو.",
         "From the start we said not to install the extractor fan "
         "without a new gasket, because the smoke would blow back "
         "into the kitchen. Now that nobody listened, all the "
         "walls are coated in grease and no one can say the cause "
         "was unknown."),
        ("ئەو برادەرەمان هەموو شتێک بە «تێپەڕین بەسەر پردی "
         "باریکدا» دەبینێت، بەتایبەت کاتێک باسی چاککردنەوەی "
         "«magnetron»ـی مایکرۆوەیڤەکە دەکرێت. بەڵام کە کارەکەی "
         "بە سەرکەوتوویی تەواو کرد، تەنانەت یەک وشەی شانازیشی "
         "نەگوت و بە بێدەنگی ڕۆیشت.",
         "That friend of ours sees everything as walking a "
         "tightrope, especially when it comes to repairing the "
         "microwave's magnetron. But when he completed the job "
         "successfully, he did not utter a single boastful word "
         "and left quietly."),
    ]

    def test_batch203_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch203_embedded_in_long_text(self):
        # Same sentences inside a longer message: no sentence lost,
        # no quote-split garble, no "all all".
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("all all", out)
            self.assertNotIn("Heat heat", out)

    def test_batch203_dedup(self):
        self.assertEqual(
            bot._polish_english("all all the walls are coated"),
            "All the walls are coated")
        self.assertEqual(
            bot._polish_english("he had had enough, very very tired"),
            "He had had enough, very very tired")


class TestGeminiBatch204QuotedEnglish(unittest.TestCase):
    """Batch 204: «steam oven»ەکە بپشکنێتەوە etc. must not split
    at the quotes (person flips, "lid full of water", Although
    in one sentence with But opening the next)."""

    TEXTS = [
        ("کاتێک پێمان گوت «steam oven»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گەڕایەوە و گوتی هەڵمەکە هەموو "
         "ژوورەکەی پڕ کردووە، چونکە دەرگاکەی بە تەواوی دانەخراوە.",
         'When we told him to check the steam oven, he answered '
         '"With pleasure" and got to work. But less than half an '
         "hour later he came back and said the steam had filled "
         "the whole room, because the door had not been fully "
         "closed."),
        ("هەرچەندە «freezer»ـەکە بە تازەیی ساردکەرەوەکەی پڕ "
         "کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی کەمێک بەهێزی "
         "هەبوو. بەڵام دوای ئەوەی پاراستنی ناوەوەی جێگیر بوو، بێ "
         "هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the freezer's cooling system had just been "
         "refilled, it vibrated a bit strongly at startup. After "
         "its internal balance settled, however, it kept running "
         "with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «coffee machine»ـەکە "
         "بەبێ فلتەری نوێ کار پێ نەکرێت، چونکە پاشماوەی قاوەکە "
         "بۆرییەکە دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "ڕێڕەوەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the coffee machine should "
         "not be operated without a new filter, because coffee "
         "residue clogs the pipe. Now that nobody listened, all "
         "the passages are clogged and no one can say it happened "
         "by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ «loudness» و "
         "«لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی پڕ لە ئاو دەبینێت. "
         "کاتێکیش تەرازووی دەنگەکەی بە بێدەنگی ڕێک خست، هیچ "
         "خۆهەڵکێشا تێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with loudness "
         "and the limiter as carrying a brimming glass of water. "
         "And when he quietly balanced the audio level, he showed "
         "no boastfulness at all and headed out right away."),
    ]

    def test_batch204_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch204_embedded_in_long_text(self):
        # Same sentences inside a longer message: no sentence
        # lost, no quote-split garble, no Although+But pair.
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("lid full of water", out)
            self.assertNotIn("Although", out.split(". But")[0]
                             if ". But" in out else "")

    def test_batch204_although_but_and_limiter(self):
        self.assertEqual(
            bot._polish_english(
                "Although it vibrated at startup. But it kept "
                "running."),
            "Although it vibrated at startup. However, it kept "
            "running.")
        self.assertEqual(
            bot._polish_english(
                'dealing with loudness and "Limiter" is hard'),
            'Dealing with loudness and "limiter" is hard')


class TestGeminiBatch205QuotedEnglish(unittest.TestCase):
    """Batch 205: «OLED displays»ەکان etc. must not split at the
    quotes (person/gender flips, "windows" for دەرچەکان,
    Although+However), and ەکان must not correct to ەکەن."""

    TEXTS = [
        ("کاتێک پێمان گوت «OLED displays»ـەکان بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی ڕەنگەکان تێکچوون و کارەکە "
         "بووە بە سەرئێشەیەکی گەورە، چونکە کابڵی گواستنەوە بە "
         "تەواوی جێگیر نەبوو.",
         'When we told him to check the OLED displays, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said the colors had got "
         "distorted and the job had become a major headache, "
         "because the transfer cable was not fully stable."),
        ("هەرچەندە «compressor»ـی سیستەمی ساردکەرەوەکە تازە پڕ "
         "کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی کەمێک بەهێزی "
         "هەبوو. بەڵام دوای ئەوەی هاوسەنگیی ناوەوەی جێگیر بوو، "
         "بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the refrigeration system's compressor had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it kept "
         "running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «extractor fan»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the extractor fan "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one can "
         "say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ «magnetron» و "
         "«USB-C dock»ـەکەدا وەک هەڵگرتنی پەرداخی پڕ لە ئاو "
         "دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک خست، هیچ "
         "خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "magnetron and the USB-C dock as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch205_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch205_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("windows", out)
            self.assertNotIn("she said", out)
            self.assertNotIn("However", out)

    def test_batch205_suffix_not_corrected(self):
        corrected = core.correct_sorani(
            "«OLED displays»ـەکان بپشکنێتەوە")
        self.assertFalse(corrected.meaningful)
        self.assertIn("ەکان", corrected.text)
        self.assertNotIn("ەکەن", corrected.text)


class TestGeminiBatch206QuotedEnglish(unittest.TestCase):
    """Batch 206: «coffee machine»ەکە etc. must not split at
    the quotes (person/gender flips, "when it was fired",
    spurious "dealing with us" / "data is stored")."""

    TEXTS = [
        ("کاتێک پێمان گوت «coffee machine»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی تامەکەی تاڵ بوو و کارەکە "
         "بووە بە سەرئێشەیەکی گەورە، چونکە پەستانی ئاوەکە بە "
         "تەواوی جێگیر نەبوو.",
         'When we told him to check the coffee machine, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its taste was bitter "
         "and the job had become a major headache, because the "
         "water pressure was not fully stable."),
        ("هەرچەندە «freezer»ـەکە تازە ساردکەرەوەکەی پڕ "
         "کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی کەمێک بەهێزی "
         "هەبوو. بەڵام دوای ئەوەی هاوسەنگیی ناوەوەی جێگیر بوو، "
         "بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the freezer's cooling system had just been "
         "refilled, it vibrated a bit strongly at startup. "
         "After its internal balance settled, it kept running "
         "with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «steam oven»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the steam oven should "
         "not be operated without a new gasket, because the "
         "grease clogs the passages. Now that nobody listened, "
         "all the outlets are blocked and no one can say it "
         "happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«OLED displays» و «لمیتر»ـەکەدا وەک هەڵگرتنی "
         "پەرداخی پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی "
         "دۆخەکەی ڕێک خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو "
         "بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "OLED displays and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch206_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch206_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("data is stored", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("fired", out)


class TestGeminiBatch207QuotedEnglish(unittest.TestCase):
    """Batch 207: «USB-C dock»ەکە etc. must not split at
    the quotes (person/gender flips, "the load", spurious
    "dealing with us" / "data is stored")."""

    TEXTS = [
        ("کاتێک پێمان گوت «USB-C dock»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی پەیوەندییەکەی دەپچڕێت و "
         "کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە "
         "بارگاویکردنەکە بە تەواوی جێگیر نەبوو.",
         'When we told him to check the USB-C dock, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its connection keeps "
         "dropping and the job had become a major headache, "
         "because the charging was not fully stable."),
        ("هەرچەندە «compressor»ـی ساردکەرەوەکە تازە پڕ "
         "کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی کەمێک بەهێزی "
         "هەبوو. بەڵام دوای ئەوەی هاوسەنگیی ناوەوەی جێگیر بوو، "
         "بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the refrigerator's compressor had just been "
         "refilled, it vibrated a bit strongly at startup. "
         "After its internal balance settled, it kept running "
         "with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «magnetron»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the magnetron should "
         "not be operated without a new gasket, because the "
         "grease clogs the passages. Now that nobody listened, "
         "all the outlets are blocked and no one can say it "
         "happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«extractor fan» و «لمیتر»ـەکەدا وەک هەڵگرتنی "
         "پەرداخی پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی "
         "دۆخەکەی ڕێک خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو "
         "بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "extractor fan and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch207_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch207_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("data is stored", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("the load was", out)


class TestGeminiBatch208QuotedEnglish(unittest.TestCase):
    """Batch 208: «steam oven»ەکە etc. must not split at
    the quotes (gender flip, spurious "dealing with us" /
    "data is stored")."""

    TEXTS = [
        ("کاتێک پێمان گوت «steam oven»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی هەڵمەکە هەموو ژوورەکەی پڕ "
         "کردووە و کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە "
         "دەرگاکەی بە تەواوی دانەخراوە.",
         'When we told him to check the steam oven, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said the steam had filled "
         "the whole room and the job had become a major "
         "headache, because the door had not been fully "
         "closed."),
        ("هەرچەندە «freezer»ـەکە تازە ساردکەرەوەکەی پڕ "
         "کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی کەمێک بەهێزی "
         "هەبوو. بەڵام دوای ئەوەی هاوسەنگیی ناوەوەی جێگیر بوو، "
         "بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the freezer's cooling system had just been "
         "refilled, it vibrated a bit strongly at startup. "
         "After its internal balance settled, it kept running "
         "with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «coffee machine»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the coffee machine "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«OLED displays» و «USB-C dock»ـەکەدا وەک هەڵگرتنی "
         "پەرداخی پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی "
         "دۆخەکەی ڕێک خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو "
         "بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "OLED displays and the USB-C dock as carrying a "
         "brimming glass of water. And when he quietly sorted "
         "the situation out, he showed no boastfulness at all "
         "and headed out right away."),
    ]

    def test_batch208_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch208_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("data is stored", out)
            self.assertNotIn("dealing with us", out)


class TestGeminiBatch209QuotedEnglish(unittest.TestCase):
    """Batch 209: «extractor fan»ەکە etc. must not split at
    the quotes (person/gender flip, دووکەڵەکە=pregnancy,
    spurious "dealing with us" / "data is stored")."""

    TEXTS = [
        ("کاتێک پێمان گوت «extractor fan»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی دووکەڵەکە هەموو ژوورەکەی پڕ "
         "کردووە و کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە "
         "دەرچەکەی بە تەواوی دانەخرابوو.",
         'When we told him to check the extractor fan, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said the smoke had filled "
         "the whole room and the job had become a major "
         "headache, because its outlet had not been fully "
         "closed."),
        ("هەرچەندە «magnetron»ـەکە تازە سیستەمی ساردکەرەوەکەی "
         "پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی کەمێک بەهێزی "
         "هەبوو. بەڵام دوای ئەوەی هاوسەنگیی ناوەوەی جێگیر بوو، "
         "بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the magnetron's cooling system had just been "
         "refilled, it vibrated a bit strongly at startup. "
         "After its internal balance settled, it kept running "
         "with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «USB-C dock»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the USB-C dock "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«compressor» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی پڕ "
         "لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک خست، "
         "هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "compressor and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch209_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch209_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("pregnancy", out)
            self.assertNotIn("data is stored", out)
            self.assertNotIn("dealing with us", out)


class TestGeminiBatch210QuotedEnglish(unittest.TestCase):
    """Batch 210: «freezer»ەکە etc. must not split at the
    quotes (person flip, سەرماکەی=capital, spurious
    "dealing with us" / "data is stored")."""

    TEXTS = [
        ("کاتێک پێمان گوت «freezer»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی سەرماکەی بە تەواوی ڕۆیشتووە "
         "و کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە دەرگاکەی "
         "بە تەواوی دانەخرابوو.",
         'When we told him to check the freezer, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said it had completely "
         "lost its cold and the job had become a major "
         "headache, because its door had not been fully "
         "closed."),
        ("هەرچەندە «coffee machine»ـەکە تازە سیستەمی "
         "ساردکەرەوەکەی پڕ کرابووەوە، لە کاتی هەڵکردندا "
         "لەرزینێکی کەمێک بەهێزی هەبوو. بەڵام دوای ئەوەی "
         "هاوسەنگیی ناوەوەی جێگیر بوو، بێ هیچ دەنگێکی زیادە "
         "بەردەوام بوو.",
         "Although the coffee machine's cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «OLED displays»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وا بوو.",
         "From the start we warned that the OLED displays "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«steam oven» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی پڕ "
         "لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک خست، "
         "هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "steam oven and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch210_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch210_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("capital", out)
            self.assertNotIn("data is stored", out)
            self.assertNotIn("dealing with us", out)


class TestGeminiBatch211QuotedEnglish(unittest.TestCase):
    """Batch 211: «compressor»ەکە etc. must not split at the
    quotes (person/gender flip, فشارەکەی fragmented,
    spurious "dealing with us" / "data is stored")."""

    TEXTS = [
        ("کاتێک پێمان گوت «compressor»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی فشارەکەی بە تەواوی دابەزیوە "
         "و کارەکە بووەتە سەرئێشەیەکی گەورە، چونکە دەرگاکەی "
         "بە تەواوی دانەخراوە.",
         'When we told him to check the compressor, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its pressure had "
         "dropped completely and the job had become a major "
         "headache, because its door had not been fully "
         "closed."),
        ("هەرچەندە «extractor fan»ـەکە تازە سیستەمی "
         "ساردکەرەوەکەی پڕ کرابووەوە، لە کاتی هەڵکردندا "
         "لەرزینێکی کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی "
         "ناوەکییەکەی جێگیر بوو، بەبێ دەنگی زیادە بەردەوام بوو "
         "لە کارکردن.",
         "Although the extractor fan's cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «magnetron»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و کەسیش ناتوانێت بڵێت خۆی بووە.",
         "From the start we warned that the magnetron "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«USB-C dock» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی پڕ "
         "لە ئاو دەبینێت. کاتێکیش بە بێدەنگی بارودۆخەکەی "
         "ڕێکخست، هیچ خۆهەڵکێشانێکی نەکرد و دەستبەجێ بەڕێ "
         "کەوت.",
         "That friend of ours always sees dealing with the "
         "USB-C dock and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch211_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch211_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("it was him", out)
            self.assertNotIn("data is stored", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("ran away", out)


class TestGeminiBatch212QuotedEnglish(unittest.TestCase):
    """Batch 212: «magnetron»ەکە etc. must not split at the
    quotes (person/gender flip, وزەکەی fragmented,
    "gate the microwave ... installed", "he was")."""

    TEXTS = [
        ("کاتێک پێمان گوت «magnetron»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی وزەکەی بە تەواوی دابەزیوە "
         "و کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە دەرگای "
         "مایکرۆوەیڤەکە بە تەواوی دانەخرابوو.",
         'When we told him to check the magnetron, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its power had "
         "dropped completely and the job had become a major "
         "headache, because the microwave door had not been "
         "fully closed."),
        ("هەرچەندە «OLED displays»ـەکە تازە سیستەمی "
         "ساردکەرەوەکەی پڕ کرابووەوە، لە کاتی هەڵکردندا "
         "لەرزینێکی کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی "
         "ناوەوەی جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the OLED displays' cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «compressor»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the compressor "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«coffee machine» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "coffee machine and the limiter as carrying a "
         "brimming glass of water. And when he quietly sorted "
         "the situation out, he showed no boastfulness at all "
         "and headed out right away."),
    ]

    def test_batch212_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch212_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("gate the microwave", out)
            self.assertNotIn("new system", out)
            self.assertNotIn("say he was", out)


class TestGeminiBatch213QuotedEnglish(unittest.TestCase):
    """Batch 213: «USB-C dock»ەکە etc. must not split at the
    quotes ("communication outlet wasn't fully installed",
    "It's a new system", "The new one will not work")."""

    TEXTS = [
        ("کاتێک پێمان گوت «USB-C dock»ـەکە بپشکنێتەوە، بە "
         "«بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام دوای "
         "کەمتر لە نیو کاتژمێر گوتی وزەکەی بە تەواوی دابەزیوە "
         "و کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە دەرچەی "
         "پەیوەندییەکەی بە تەواوی جێگیر نەکرابوو.",
         'When we told him to check the USB-C dock, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its power had "
         "dropped completely and the job had become a major "
         "headache, because its connection port had not been "
         "fully secured."),
        ("هەرچەندە «steam oven»ـەکە تازە سیستەمی "
         "ساردکەرەوەکەی پڕ کرابووەوە، لە کاتی هەڵکردندا "
         "لەرزینێکی کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی "
         "ناوەوەی جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the steam oven's cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «freezer»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the freezer "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«extractor fan» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "extractor fan and the limiter as carrying a "
         "brimming glass of water. And when he quietly sorted "
         "the situation out, he showed no boastfulness at all "
         "and headed out right away."),
    ]

    def test_batch213_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch213_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("communication outlet", out)
            self.assertNotIn("fully installed", out)
            self.assertNotIn("new system", out)
            self.assertNotIn("new one will not work", out)


class TestGeminiBatch214QuotedEnglish(unittest.TestCase):
    """Batch 214: «OLED displays»ەکان / «compressor»ەکە must
    not flip gender or split at the quotes ("her lights
    were on. Has dropped completely", "It's new")."""

    TEXTS = [
        ("کاتێک پێمان گوت «OLED displays»ـەکان بپشکنێتەوە، "
         "بە «بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام "
         "دوای کەمتر لە نیو کاتژمێر گوتی ڕووناکییەکەی بە "
         "تەواوی دابەزیوە و کارەکە بووە بە سەرئێشەیەکی گەورە، "
         "چونکە دەرچەی پەیوەندییەکەی بە تەواوی جێگیر نەبوو.",
         'When we told him to check the OLED displays, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its brightness had "
         "dropped completely and the job had become a major "
         "headache, because its connection port was not fully "
         "stable."),
        ("هەرچەندە «compressor»ـەکە تازە سیستەمی "
         "ساردکەرەوەکەی پڕ کرابووەوە، لە کاتی هەڵکردندا "
         "لەرزینێکی کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی "
         "ناوەوەی جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the compressor's cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «coffee machine»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the coffee machine "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«magnetron» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "magnetron and the limiter as carrying a "
         "brimming glass of water. And when he quietly sorted "
         "the situation out, he showed no boastfulness at all "
         "and headed out right away."),
    ]

    def test_batch214_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch214_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("her lights", out)
            self.assertNotIn("It's new", out)
            self.assertNotIn("new system", out)


class TestGeminiBatch215QuotedEnglish(unittest.TestCase):
    """Batch 215: سیستەمی ساردکەرەوەی «USB-C dock»ەکە must
    keep izafa attachment, not split at the quotes
    ('the refrigeration system "USB-C dock" It had just
    been filled')."""

    TEXTS = [
        ("کاتێک پێمان گوت «freezer»ـەکە بپشکنێتەوە، "
         "بە «بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام "
         "دوای کەمتر لە نیو کاتژمێر گوتی سەرماکەی بە تەواوی "
         "ڕۆیشتووە و کارەکە بووە بە سەرئێشەیەکی گەورە، چونکە "
         "دەرگاکەی بە تەواوی دانەخراوە.",
         'When we told him to check the freezer, he answered '
         '"With pleasure" and got to work. But less than half '
         "an hour later he said it had completely lost its "
         "cold and the job had become a major headache, "
         "because the door had not been fully closed."),
        ("هەرچەندە سیستەمی ساردکەرەوەی «USB-C dock»ـەکە "
         "تازە پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی "
         "کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی ناوەوەی "
         "جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the USB-C dock's cooling system had just "
         "been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «extractor fan»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the extractor fan "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«steam oven» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "steam oven and the limiter as carrying a "
         "brimming glass of water. And when he quietly sorted "
         "the situation out, he showed no boastfulness at all "
         "and headed out right away."),
    ]

    def test_batch215_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch215_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("refrigeration system", out)
            self.assertNotIn("just been filled", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("data is stored", out)


class TestGeminiBatch216QuotedEnglish(unittest.TestCase):
    """Batch 216: پەستانی ئاوەکەی must stay water pressure
    (not 'she was depressed'), سەرە تانکەکەی tank lid,
    plural کار پێ نەکرێن should not be operated."""

    TEXTS = [
        ("کاتێک پێمان گوت «coffee machine»ـەکە بپشکنێتەوە، "
         "بە «بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام "
         "دوای کەمتر لە نیو کاتژمێر گوتی پەستانی ئاوەکەی بە "
         "تەواوی دابەزیوە و کارەکە بووە بە سەرئێشەیەکی گەورە، "
         "چونکە سەرە تانکەکەی بە تەواوی دانەخرابوو.",
         'When we told him to check the coffee machine, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its water pressure "
         "had dropped completely and the job had become a "
         "major headache, because its tank lid had not been "
         "fully closed."),
        ("هەرچەندە سیستەمی ساردکەرەوەی «magnetron»ـەکە "
         "تازە پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی "
         "کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی ناوەوەی "
         "جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the magnetron's cooling system had just "
         "been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «OLED displays»ـەکان "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێن، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the OLED displays "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«freezer» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "freezer and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch216_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch216_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("depressed", out)
            self.assertNotIn("tank head", out)
            self.assertNotIn("new ones are not working", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("data is stored", out)


class TestGeminiHourly1443QuotedEnglish(unittest.TestCase):
    """Hourly 14:43 full Gemini texts: no ڕێوی, no
    pregnancy/nuclear/accident/unlock/disappointed."""

    TEXTS = [
        ("لەم ساتەوە با «بۆتەکە» بپشکنە بزانین چۆن مامەڵە "
         "لەگەڵ دەقە تێکەڵەکان دەکات. کاتێک پێم گوت دەستکاریی "
         "«steam oven»ـەکە مەکە، بە «بە قوربانت» وەڵامی دایەوە "
         "و دەستی بە کار کرد. دەستت خۆش بێت بۆ ڕێکخستنی "
         "سیستەمەکە، بەڵام سەرت مەیەشینە بەو هەڵانەی کە لە ناو "
         "ڕستە درێژەکاندا دەردەکەون. هەرچەندە «freezer»ـەکە "
         "تازە چاک کرابووەوە، لە کاتی هەڵکردندا دەنگێکی زۆری "
         "لێوە دەهات و هێشتا ساردییەکەی بە تەواوی دابەزیبوو. "
         "لە کۆتاییدا زانیمان کە دەرگاکە بە باشی دانەخرابوو، "
         "بۆیە دوای داخستنەوەی هەموو شتێک وەک خۆی لێ هاتەوە.",
         "From now on, let's check the bot to see how it "
         "handles mixed texts. When I told him not to touch "
         'the steam oven, he replied "My dear" and got to '
         "work. Thank you for setting up the system, but "
         "don't worry about the errors that appear in long "
         "sentences. Although the freezer had just been "
         "repaired, it was making a lot of noise at startup "
         "and its coldness had completely dropped. In the "
         "end we knew that the door had not been closed "
         "properly, so after closing it everything returned "
         "to normal."),
        ("لەم ساتەوە «بۆت»ـەکە بپشکنە و بزانە لە دۆخی "
         "لۆکاڵدا چۆن کار دەکات. هەرچەندە «compressor»ـەکە "
         "تازە پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی "
         "کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی ناوەکیی "
         "جێگیر بوو، بەبێ دەنگی زیادە بەردەوام بوو لە "
         "کارکردن. کاتێک پێمان گوت دەست لە «gasket»ـەکە "
         "بدات، گوتی «دەستت خۆش» و بە ڕێکوپێکی دەستی پێ "
         "کرد. بەڵام سەرت مەیەشینە ئەگەر لە سەرەتادا هەندێک "
         "نیشانەی سەیر دەربکەون، چونکە هەموویان لە کۆتاییدا "
         "ڕاست دەبنەوە.",
         "From now on, check the bot and see how it works "
         "in local mode. Although the compressor had just "
         "been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise. When we told "
         'him to touch the gasket, he said "Thank you" and '
         "started neatly. But don't worry if some strange "
         "signs appear at first, because they will all be "
         "corrected in the end."),
        ("تکایە لەم ساتەوە «بۆتەکە» بپشکنە بۆ دڵنیابوون لە "
         "یەکپارچەیی ڕەگەز لە ناو دەقە درێژەکاندا. کاتێک "
         "پێمان گوت چاودێریی «extractor fan»ـەکە بکات، بە "
         "«بە قوربانت» وەڵامی دایەوە و دەستی بە کار کرد. "
         "هەرچەندە سیستەمەکە تازە پاک کرابووەوە، هێشتا "
         "بۆنێکی کەمی دووکەڵی لێ دەهات. دەستت خۆش بێت بۆ "
         "ئارامگرتنەکەت، بەڵام سەرت مەیەشینە بە گەڕان بەدوای "
         "هەڵەی بچووکدا لە کاتی تێستەکەدا. لە کۆتاییدا "
         "کارەکەی تەواو کرد و بەبێ هیچ خۆهەڵکێشانێک ڕێی "
         "خۆی گرت و ڕۆیشت.",
         "Please check the bot from now on to ensure gender "
         "consistency in long texts. When we told him to "
         'check the extractor fan, he replied "My dear" '
         "and got to work. Although the system had just "
         "been cleaned, there was still a slight smell of "
         "smoke from it. Thank you for your patience, but "
         "don't worry about searching for minor errors "
         "during the test. In the end he finished his work "
         "and, without any boasting, went on his way."),
    ]

    def test_hourly1443_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_hourly1443_no_bad_words(self):
        for text, _expected in self.TEXTS:
            out = bot.translate_text(text, "ckb", "en")
            for bad in ("pregnancy", "nuclear", "accident",
                        "unlock", "disappointed", "For you",
                        "⁇", "⟧", "⟦"):
                self.assertNotIn(bad, out)


class TestGeminiBatch217QuotedEnglish(unittest.TestCase):
    """Batch 217: هێزی ڕاکێشانەکەی must stay suction power
    (not 'gravitational pull'), دەرچەی هەواکەی air outlet
    had not been fully closed."""

    TEXTS = [
        ("کاتێک پێمان گوت «extractor fan»ـەکە بپشکنێتەوە، "
         "بە «بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام "
         "دوای کەمتر لە نیو کاتژمێر گوتی هێزی ڕاکێشانەکەی بە "
         "تەواوی دابەزیوە و کارەکە بووە بە سەرئێشەیەکی گەورە، "
         "چونکە دەرچەی هەواکەی بە تەواوی دانەخرابوو.",
         'When we told him to check the extractor fan, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its suction power "
         "had dropped completely and the job had become a "
         "major headache, because its air outlet had not been "
         "fully closed."),
        ("هەرچەندە سیستەمی ساردکەرەوەی «freezer»ـەکە "
         "تازە پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی "
         "کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی ناوەوەی "
         "جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the freezer's cooling system had just "
         "been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «USB-C dock»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the USB-C dock "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«compressor» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "compressor and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch217_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch217_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("gravitational", out)
            self.assertNotIn("air intake", out)
            self.assertNotIn("she said", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("data is stored", out)


class TestGeminiBatch218QuotedEnglish(unittest.TestCase):
    """Batch 218: هێزی هەڵمەکەی its steam power had
    dropped (not 'his steam power. Has'), دەرچەی هەڵمەکەی
    steam outlet had not been fully closed, coffee
    machine cooling izafa."""

    TEXTS = [
        ("کاتێک پێمان گوت «steam oven»ـەکە بپشکنێتەوە، "
         "بە «بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام "
         "دوای کەمتر لە نیو کاتژمێر گوتی هێزی هەڵمەکەی بە "
         "تەواوی دابەزیوە و کارەکە بووە بە سەرئێشەیەکی گەورە، "
         "چونکە دەرچەی هەڵمەکەی بە تەواوی دانەخرابوو.",
         'When we told him to check the steam oven, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its steam power "
         "had dropped completely and the job had become a "
         "major headache, because its steam outlet had not "
         "been fully closed."),
        ("هەرچەندە سیستەمی ساردکەرەوەی «coffee machine»ـەکە "
         "تازە پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی "
         "کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی ناوەوەی "
         "جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the coffee machine's cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «magnetron»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the magnetron "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«OLED displays» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "OLED displays and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch218_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch218_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("his steam power", out)
            self.assertNotIn("fully installed", out)
            self.assertNotIn("refrigeration system", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("data is stored", out)


class TestGeminiBatch219QuotedEnglish(unittest.TestCase):
    """Batch 219: پەستانەکەی بە تەواوی دابەزیوە its
    pressure had dropped completely (not she said /
    has dropped)."""

    TEXTS = [
        ("کاتێک پێمان گوت «compressor»ـەکە بپشکنێتەوە، "
         "بە «بە چاوان» وەڵامی دایەوە و دەستی بە کار کرد. بەڵام "
         "دوای کەمتر لە نیو کاتژمێر گوتی پەستانەکەی بە "
         "تەواوی دابەزیوە و کارەکە بووە بە سەرئێشەیەکی گەورە، "
         "چونکە دەرچەی هەواکەی بە تەواوی دانەخرابوو.",
         'When we told him to check the compressor, he '
         'answered "With pleasure" and got to work. But less '
         "than half an hour later he said its pressure had "
         "dropped completely and the job had become a major "
         "headache, because its air outlet had not been "
         "fully closed."),
        ("هەرچەندە سیستەمی ساردکەرەوەی «extractor fan»ـەکە "
         "تازە پڕ کرابووەوە، لە کاتی هەڵکردندا لەرزینێکی "
         "کەمێک بەهێزی هەبوو. دوای ئەوەی هاوسەنگیی ناوەوەی "
         "جێگیر بوو، بێ هیچ دەنگێکی زیادە بەردەوام بوو.",
         "Although the extractor fan's cooling system had "
         "just been refilled, it vibrated a bit strongly at "
         "startup. After its internal balance settled, it "
         "kept running with no extra noise."),
        ("لە سەرەتاوە هۆشداریمان دا کە «steam oven»ـەکە "
         "بەبێ «gasket»ـی نوێ کار پێ نەکرێت، چونکە چەورییەکە "
         "ڕێڕەوەکان دەگرێت. ئێستا کە کەس گوێی نەگرت، هەموو "
         "دەرچەکان گیراون و هیچ کەسێک ناتوانێت بڵێت لە خۆوە "
         "وابوو.",
         "From the start we warned that the steam oven "
         "should not be operated without a new gasket, because "
         "the grease clogs the passages. Now that nobody "
         "listened, all the outlets are blocked and no one "
         "can say it happened by itself."),
        ("ئەو هاوڕێیەمان هەمیشە مامەڵەکردن لەگەڵ "
         "«USB-C dock» و «لمیتر»ـەکەدا وەک هەڵگرتنی پەرداخی "
         "پڕ لە ئاو دەبینێت. کاتێکیش بە بێدەنگی دۆخەکەی ڕێک "
         "خست، هیچ خۆهەڵکێشانێکی نەکرد و هەر زوو بەڕێ کەوت.",
         "That friend of ours always sees dealing with the "
         "USB-C dock and the limiter as carrying a brimming "
         "glass of water. And when he quietly sorted the "
         "situation out, he showed no boastfulness at all and "
         "headed out right away."),
    ]

    def test_batch219_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch219_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("she said", out)
            self.assertNotIn("has dropped", out)
            self.assertNotIn("dealing with us", out)
            self.assertNotIn("data is stored", out)


class TestGeminiBatch222QuotedEnglish(unittest.TestCase):
    """Batch 222: all 4 Fail, 22 errors, 1 correction false
    positive («thermal throttling»ـەوە). Standalone clock
    ١١:١٥ must not block sentence-split idiom handling."""

    TEXTS = [
        ("کاتێک لە کاژێر ٠٨:٣٠ـدا «NVMe SSD»ـەکەی هاوڕێکەمان پشکنرا، دەرکەوت کە بەهۆی «thermal throttling»ـەوە خێراییەکەی نەگەیشتووەتە ٢٤٠٠ مێگابایت لە چرکەیەکدا. لەگەڵ ئەوەشدا هیچ داتایەک لە ناو «RAID array»ـەکەدا لەدەست نەچوو، چونکە ڕێکخستنی پاشەکەوتکردنەکە پێشتر بە دروستی چالاک نەکرابوو.",
         "When our friend's NVMe SSD was checked at 08:30, it turned out that due to thermal throttling, its speed had not reached 2,400 megabytes per second. Nevertheless, no data was lost inside the RAID array, because the backup configuration had not been properly activated beforehand."),
        ("لە ماوەی ٤٥ خولەکدا «oscilloscope»ـەکەی تاقیگە نەیتوانی «voltage ripple»ـی سەر «power supply»ـەکە بە تەواوی تۆمار بکات. تەنانەت دوای گۆڕینی «probe»ـەکەش، شەپۆلەکان جێگیر نەبوون و هیچ نیشانەیەکی چاکبوونەوە لەسەر شاشەکە دەرنەکەوت.",
         "Within 45 minutes, the lab's oscilloscope could not accurately capture the voltage ripple on the power supply. Even after replacing the probe, the waveforms remained unstable and no signs of recovery appeared on the screen."),
        ("سەرەڕای ئەوەی «firmware»ـی «router»ـەکە لە کاتژمێر ١١:١٥ نوێ کرایەوە، «DNS resolver»ـەکەی هێشتا بەردەوام نەبوو لە وەڵامدانەوە. پێش دووبارە هەڵکردنەوەی، تەنها ٣ پۆرتی «VLAN» چالاک بوون و هیچ کامێکیان نەیانتوانی پەیوەندیی دەرەکی دروست بکەن.",
         "Despite the router's firmware being updated at 11:15, its DNS resolver still failed to respond. Before restarting it, only 3 VLAN ports were active, and none of them could establish an external connection."),
        ("لە کاتی پشکنینی «lidar sensor»ـەکەی ئۆتۆمبێلەکەدا، «point cloud»ـەکەی لە مەودای ١٢ مەترەوە ورد نەبوو و «calibration»ـەکەی بە سەرکەوتوویی تەواو نەبوو. بەڵام کاتێک «IMU»ـەکە دووبارە ڕێک خرایەوە، هیچ کێشەیەکی تری «latency» لە سیستەمەکەدا نەمایەوە.",
         "During the inspection of the car's lidar sensor, its point cloud was inaccurate beyond 12 meters and its calibration did not complete successfully. However, when the IMU was recalibrated, no further latency issues remained in the system."),
    ]

    def test_batch222_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch222_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Refurbished", out)
            self.assertNotIn("One per hour", out)
            self.assertNotIn("There you go", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch223QuotedEnglish(unittest.TestCase):
    """Batch 223: all 4 Fail, 26 errors, 4 correction false
    positives (ـەکەوە / ـێک after quoted terms). Conditional
    ئەگەر...ئەوا, dates/clocks/percents must survive intact."""

    TEXTS = [
        ('ئەگەر لە ڕۆژی ٢٠٢٦/١٢/٢٨ـدا کاتژمێر ٠٩:١٥ «pulse oximeter»ـەکە نیشانی نەدا کە ڕێژەی ئۆکسجین لە ٩٢٪ نزمترە، ئەوا پەرستارەکە لە ناو «triage»ـەکەدا هیچ هەنگاوێکی دەستبەجێ نانێت. ئەگەر دوای ٤٥ خولەک «telemetry»ـەکەوە «artifact»ـی تێدا نەبێت، ئەوا پزیشکەکە بە دەنگی بەرز دەڵێت هێشتا بۆ نەخۆشەکە هیچ مەترسییەکی گەورە نییە.',
         'On 2026/12/28 at 09:15, if the pulse oximeter did not show that the oxygen level was below 92%, the nurse in triage will take no immediate action. If after 45 minutes there is no artifact in the telemetry, the doctor will say loudly that there is still no major risk to the patient.'),
        ('ئەگەر تا ١٥/٠١/٢٠٢٧ کاژێر ١٤:٠٠ «arbitration»ـەکە لە لایەن «legal counsel»ـەکەوە پەسەند نەکرێت، ئەوا دادگاکە لە ناو «injunction»ـەکەدا هیچ بڕیارێکی کاتی دەرناکات. ئەگەر لە «court docket»ـەکەدا کاتەکە بە ١٠:٣٠ تۆمار نەکرابێت، ئەوا پارێزەرەکە دەڵێت لەوێدا «force majeure» بە هیچ شێوەیەک کاریگەریی لەسەر دۆسیەکە نابێت.',
         'If the arbitration is not approved by legal counsel by 15/01/2027 at 14:00, the court will not issue any temporary decision under the injunction. If the time had not been recorded as 10:30 in the court docket, the lawyer says that force majeure there will not affect the case in any way.'),
        ('ئەگەر لە ٢٨/١٢/٢٠٢٦ کاتژمێر ١٦:٠٠ «inflation hedge»ـەکە لە ناو «portfolio»ـەکەدا دابەزینێکی لە ١٨٪ زیاتری تێدا نەبێت، ئەوا بازرگانەکە لە «liquidity pool»ـەکەدا هیچ پارەیەک دەرناهێنێت. ئەگەر تا کۆتاییی مانگەکە «margin call»ـەکە نەدرێت، ئەوا لە بازاڕەکەدا هیچ «settlement»ـێک لە کاتی خۆیدا ئەنجام نادرێت.',
         'On 28/12/2026 at 16:00, if the inflation hedge in the portfolio does not show a drop of more than 18%, the trader will withdraw no funds from the liquidity pool. If the margin call is not issued by the end of the month, no settlement will be completed on time in the market.'),
        ('ئەگەر لە وەرزی ٢٠٢٦ـدا لە ڕێکەوتی ١٠/٠٥ کاتژمێر ٠٦:٤٥ «drip irrigation»ـەکە لە ناو «soil moisture»ـەکەدا ئاستی شێی بە ٪٣٥ نەگەیاند، ئەوا جووتیارەکە بە «بە چاوان» گوتی هیچ «crop rotation»ـێک لەوێدا سوودی نابێت. ئەگەر لە کۆتاییی هەفتەکەشدا «pest control»ـەکە بە کار نەهێنرێت، ئەوا هیچ بەرهەمێک لە کێڵگەکەدا نامێنێتەوە.',
         'In the 2026 season, on 10/05 at 06:45, if the drip irrigation did not bring the soil moisture level to 35%, the farmer said "With pleasure" that no crop rotation would be useful there. If pest control is not applied by the end of the weekend, no crops will remain in the field.'),
    ]

    def test_batch223_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch223_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("milk", out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch224QuotedEnglish(unittest.TestCase):
    """Batch 224: all 4 Fail, 26 errors, 1 correction false
    positive (خەرج -> خەرجی). Conditional ئەگەر...ئەوا,
    dates/clocks/percents/units must survive intact."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٦/١٢/٢٩ کاژێر ٠٧:٣٠ «edge gateway»ـەکە لە ناو «telemetry pipeline»ـەکەدا نیشانی نەدا کە «packet loss» لە ١.٥٪ کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failover»ـێک پێویست نییە و لەوێدا «load balancer»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٣٠ خولەک «TLS handshake»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «session token»ـێک لە «cache cluster»ـەکەدا تۆمار ناکرێت.',
         'On 2026/12/29 at 07:30, if the edge gateway in the telemetry pipeline did not show that packet loss had fallen below 1.5%, the engineer said "With pleasure" that no failover was needed and the load balancer would not stop there. Also, if the TLS handshake does not complete successfully after 30 minutes, no session token will be recorded in the cache cluster.'),
        ('ئەگەر تا ٢٠/٠١/٢٠٢٧ کاژێر ١٦:١٥ «audit trail»ـەکە لە لایەن «compliance officer»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «chargeback»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە شێوەیەکی ڕوون نەسەلمێنرێت، ئەوا هیچ قەرەبووکردنەوەیەک لە «settlement fund»ـەکەدا خەرج ناکرێت.',
         "If the audit trail is not approved by the compliance officer by 20/01/2027 at 16:15, the escrow account will make no payout there, and don't worry—no chargeback will be processed either. However, if the indemnity clause is not clearly proven in the meeting, no compensation will be paid out from the settlement fund."),
        ('ئەگەر لە ٣١/١٢/٢٠٢٦ کاژێر ١٩:٠٠ «cold chain»ـەکە لە ناو «warehouse sensor»ـەکەدا پلەی گەرمیی بە ٤°C نەگەیاند، ئەوا بەرپرسی کۆگاکە بە دەستت خۆشییەوە گوتی هیچ «batch recall»ـێک پێویست نییە و لەوێدا «inventory ledger»ـەکە ناگۆڕدرێت. ئەگەر لە ماوەی ٦ کاتژمێردا «humidity log»ـەکە جێگیر نەکرێت، ئەوا هیچ بارێک لە «dispatch dock»ـەکەدا ناڕوات.',
         'On 31/12/2026 at 19:00, if the cold chain did not bring the temperature in the warehouse sensor to 4°C, the warehouse manager said gratefully that no batch recall was needed and the inventory ledger would not be changed there. If the humidity log is not stabilized within 6 hours, no shipment will leave the dispatch dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٤/٠٢ کاژێر ٠٨:٠٠ «solar inverter»ـەکە لە ناو «grid sync»ـەکەدا «voltage sag»ـەکەی لە ٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ وزەیەک لە «microgrid»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 04/02 at 08:00, if the solar inverter\'s voltage sag in the grid sync was not more than 5%, the technician said "With pleasure" that no load shedding would be implemented there. If the battery bank is not recharged by the end of the day, no energy will remain in the microgrid.'),
    ]

    def test_batch224_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch224_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch225QuotedEnglish(unittest.TestCase):
    """Batch 225: all 4 Fail, 25 errors, 0 correction false
    positives. Conditional ئەگەر...ئەوا / Although,
    dates/clocks/percents/units must survive intact."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠١/٠٥ کاژێر ١٠:٢٠ «packet broker»ـەکە لە ناو «mirror port»ـەکەدا نیشانی نەدا کە «jitter» لە ٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «reroute»ـێک پێویست نییە و لەوێدا «NAT gateway»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠ خولەک «certificate chain»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «API key»ـێک لە «vault»ـەکەدا تۆمار ناکرێت.',
         'On 2027/01/05 at 10:20, if the packet broker inside the mirror port did not show that jitter had fallen below 8 milliseconds, the engineer said "With pleasure" that no reroute was needed and the NAT gateway would not stop there. Also, if the certificate chain does not complete properly after 20 minutes, no API key will be recorded in the vault.'),
        ('ئەگەر تا ٢٥/٠١/٢٠٢٧ کاژێر ١٣:٤٥ «custody log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «retainer account»ـەکە هیچ «refund»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «dispute»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «waiver clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the custody log is not approved by the auditor by 25/01/2027 at 13:45, the retainer account will issue no refund there, and don't worry—no dispute will be processed either. However, if the waiver clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٢/٠١/٢٠٢٧ کاژێر ١٧:٣٠ «cold storage»ـەکە لە ناو «sensor array»ـەکەدا پلەی گەرمیی بە ٢°C گەیاند، «telemetry drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 02/01/2027 at 17:30 the cold storage reached 2°C inside the sensor array, its telemetry drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٢/٠٢ کاژێر ٠٦:١٥ «grid controller»ـەکە لە ناو «frequency lock»ـەکەدا «phase shift»ـەکەی لە ٣٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «substation»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 12/02 at 06:15, if the grid controller\'s phase shift in the frequency lock was not more than 3%, the technician said "With pleasure" that no curtailment would be implemented there. If the capacitor bank is not recharged by the end of the day, no charge will remain in the substation.'),
    ]

    def test_batch225_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch225_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch226QuotedEnglish(unittest.TestCase):
    """Batch 226: all 4 Fail, 25 errors, 0 correction false
    positives. Conditional ئەگەر...ئەوا / Although,
    dates/clocks/percents/units must survive intact."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠١/١٢ کاژێر ٠٩:٤٠ «syslog forwarder»ـەکە لە ناو «ingest queue»ـەکەدا نیشانی نەدا کە «clock skew» لە ١٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failback»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٥ خولەک «key rotation»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'On 2027/01/12 at 09:40, if the syslog forwarder inside the ingest queue did not show that clock skew had fallen below 12 milliseconds, the engineer said "With pleasure" that no failback was needed and the rate limiter would not stop there. Also, if the key rotation does not complete properly after 15 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٣٠/٠١/٢٠٢٧ کاژێر ١٥:١٠ «chain of custody»ـەکە لە لایەن «inspector»ـەکەوە پەسەند نەکرێت، ئەوا «trust account»ـەکە هیچ «rebate»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «appeal»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «severability clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «contingency fund»ـەکەدا خەرج ناکرێت.',
         "If the chain of custody is not approved by the inspector by 30/01/2027 at 15:10, the trust account will issue no rebate there, and don't worry—no appeal will be processed either. However, if the severability clause is not clearly proven in the meeting, no amount will be disbursed from the contingency fund."),
        ('هەرچەندە لە ٠٨/٠١/٢٠٢٧ کاژێر ١٨:٢٠ «blast chiller»ـەکە لە ناو «probe matrix»ـەکەدا پلەی گەرمیی بە -18°C گەیاند، «sensor offset»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «staging area»ـەکەدا نەما.',
         'Although on 08/01/2027 at 18:20 the blast chiller reached -18°C inside the probe matrix, its sensor offset was still ongoing. After the compressor and the limiter were recalibrated, no hold tag remained in the staging area.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٩/٠٢ کاژێر ٠٧:٠٥ «tap changer»ـەکە لە ناو «busbar sync»ـەکەدا «harmonic distortion»ـەکەی لە ٢.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «island mode»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «flywheel bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 19/02 at 07:05, if the tap changer\'s harmonic distortion in the busbar sync was not more than 2.5%, the technician said "With pleasure" that no island mode would be implemented there. If the flywheel bank is not recharged by the end of the day, no charge will remain in the feeder.'),
    ]

    def test_batch226_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch226_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("Seerability", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch227QuotedEnglish(unittest.TestCase):
    """Batch 227: all 4 Fail, 24 errors, 0 correction false
    positives. Conditional ئەگەر...ئەوا / Although,
    dates/clocks/percents/units must survive intact."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠١/١٨ کاژێر ١١:٠٥ «metric scraper»ـەکە لە ناو «scrape buffer»ـەکەدا نیشانی نەدا کە «jitter buffer» لە ٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «drain»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٥ خولەک «revocation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «KMS»ـەکەدا تۆمار ناکرێت.',
         'On 2027/01/18 at 11:05, if the metric scraper inside the scrape buffer did not show that the jitter buffer had fallen below 6 milliseconds, the engineer said "With pleasure" that no drain was needed and the burst limiter would not stop there. Also, if the revocation check does not complete properly after 25 minutes, no lease token will be recorded in the KMS.'),
        ('ئەگەر تا ٠٥/٠٢/٢٠٢٧ کاژێر ١٤:٥٠ «manifest log»ـەکە لە لایەن «reviewer»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit note»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the manifest log is not approved by the reviewer by 05/02/2027 at 14:50, the clearing account will issue no credit note there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٤/٠١/٢٠٢٧ کاژێر ٢٠:١٠ «cryo tunnel»ـەکە لە ناو «thermocouple grid»ـەکەدا پلەی گەرمیی بە -40°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «docking bay»ـەکەدا نەما.',
         'Although on 14/01/2027 at 20:10 the cryo tunnel reached -40°C inside the thermocouple grid, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the docking bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٦/٠٢ کاژێر ٠٨:٣٥ «phase regulator»ـەکە لە ناو «synchroscope»ـەکەدا «voltage dip»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «derating»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «supercapacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 26/02 at 08:35, if the phase regulator\'s voltage dip in the synchroscope was not more than 1.8%, the technician said "With pleasure" that no derating would be implemented there. If the supercapacitor bank is not recharged by the end of the day, no charge will remain in the switchgear.'),
    ]

    def test_batch227_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch227_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("proof", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch228QuotedEnglish(unittest.TestCase):
    """Batch 228: all 4 Fail, 24 errors, 0 correction false
    positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠١/٢٤ کاژێر ١٠:١٥ «trace collector»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «tail latency» لە ٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «token limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨ خولەک «attestation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «nonce token»ـێک لە «enclave»ـەکەدا تۆمار ناکرێت.',
         'On 2027/01/24 at 10:15, if the trace collector inside the ring buffer did not show that tail latency had fallen below 4 milliseconds, the engineer said "With pleasure" that no flush was needed and the token limiter would not stop there. Also, if the attestation check does not complete properly after 18 minutes, no nonce token will be recorded in the enclave.'),
        ('ئەگەر تا ١١/٠٢/٢٠٢٧ کاژێر ١٦:٠٥ «ledger snapshot»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «settlement account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «escrow reserve»ـەکەدا خەرج ناکرێت.',
         "If the ledger snapshot is not approved by the verifier by 11/02/2027 at 16:05, the settlement account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the escrow reserve."),
        ('هەرچەندە لە ٢١/٠١/٢٠٢٧ کاژێر ١٩:٤٥ «vacuum chamber»ـەکە لە ناو «sensor bus»ـەکەدا پلەی گەرمیی بە -25°C گەیاند، «calibration drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer bay»ـەکەدا نەما.',
         'Although on 21/01/2027 at 19:45 the vacuum chamber reached -25°C inside the sensor bus, its calibration drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٣/٠٣ کاژێر ٠٧:٥٠ «voltage regulator»ـەکە لە ناو «phasor meter»ـەکەدا «frequency dip»ـەکەی لە ١.٢٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «throttling»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery rack»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «transformer bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 03/03 at 07:50, if the voltage regulator\'s frequency dip in the phasor meter was not more than 1.2%, the technician said "With pleasure" that no throttling would be implemented there. If the battery rack is not recharged by the end of the day, no charge will remain in the transformer bay.'),
    ]

    def test_batch228_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch228_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("proof", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch229QuotedEnglish(unittest.TestCase):
    """Batch 229: all 4 Fail, 28 errors, 0 correction false
    positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠١/٢٩ کاژێر ٠٩:٢٥ «span exporter»ـەکە لە ناو «batch queue»ـەکەدا نیشانی نەدا کە «p99 latency» لە ٥ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «drop»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٢ خولەک «key exchange»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «ephemeral token»ـێک لە «keystore»ـەکەدا تۆمار ناکرێت.',
         'On 2027/01/29 at 09:25, if the span exporter inside the batch queue did not show that p99 latency had fallen below 5 milliseconds, the engineer said "With pleasure" that no drop was needed and the quota limiter would not stop there. Also, if the key exchange does not complete properly after 12 minutes, no ephemeral token will be recorded in the keystore.'),
        ('ئەگەر تا ١٧/٠٢/٢٠٢٧ کاژێر ١٥:٤٠ «audit log»ـەکە لە لایەن «controller»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـیەک لەوێدا دەرناکات و خەمت نەبێت، هیچ «dispute»ـێکیش جێبەجێ ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «termination clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «reserve account»ـەکە خەرج ناکرێت.',
         "If the audit log is not approved by the controller by 17/02/2027 at 15:40, the clearing account will issue no credit memo there, and don't worry—no dispute will be processed either. However, if the termination clause is not clearly proven in the meeting, no amount will be disbursed from the reserve account."),
        ('هەرچەندە لە ٢٧/٠١/٢٠٢٧ کاژێر ١٨:٥٥ «environmental chamber»ـەکە لە ناو «telemetry bus»ـەکەدا پلەی گەرمیی بە -٣٥°C گەیاند، بەڵام «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «limiter»ـەکە دووبارە ڕێک خرانەوە، هیچ «quarantine tag»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 27/01/2027 at 18:55 the environmental chamber reached -35°C inside the telemetry bus, its thermal drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine tag remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٩/٠٣ کاژێر ٠٨:١٥ «load regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage swell»ـەکەی لە ٠.٩٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load transfer»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر تا کۆتایی ڕۆژەکە «battery string»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێت.',
         'In the 2027 season, on 09/03 at 08:15, if the load regulator\'s voltage swell in the PMU meter was not more than 0.9%, the technician said "With pleasure" that no load transfer would be implemented there. If the battery string is not recharged by the end of the day, no charge will remain in the feeder bay.'),
    ]

    def test_batch229_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch229_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("spanish", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch230QuotedEnglish(unittest.TestCase):
    """Batch 230: all 4 Fail, 26 errors, 0 correction false
    positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٢/٠٢ کاژێر ١٠:٥٠ «log shipper»ـەکە لە ناو «wal buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٩ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «replay»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٦ خولەک «certificate renewal»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «refresh token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'On 2027/02/02 at 10:50, if the log shipper inside the wal buffer did not show that ack latency had fallen below 9 milliseconds, the engineer said "With pleasure" that no replay was needed and the burst limiter would not stop there. Also, if the certificate renewal does not complete properly after 16 minutes, no refresh token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٢/٠٢/٢٠٢٧ کاژێر ١٦:٢٥ «compliance log»ـەکە لە لایەن «registrar»ـەکەوە پەسەند نەکرێت، ئەوا «settlement account»ـەکە هیچ «debit note»ـێک لەوێدا دەرناکات و خەمت نەبێت، هیچ «appeal»ـێکیش جێبەجێ ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «arbitration clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «escrow account»ـەکە خەرج ناکرێت.',
         "If the compliance log is not approved by the registrar by 22/02/2027 at 16:25, the settlement account will issue no debit note there, and don't worry—no appeal will be processed either. However, if the arbitration clause is not clearly proven in the meeting, no amount will be disbursed from the escrow account."),
        ('هەرچەندە لە ٠١/٠٢/٢٠٢٧ کاژێر ١٩:١٥ «test chamber»ـەکە لە ناو «daq bus»ـەکەدا پلەی گەرمیی بە -20°C گەیاند، بەڵام «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «limiter»ـەکە دووبارە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «staging dock»ـەکەدا نەما.',
         'Although on 01/02/2027 at 19:15 the test chamber reached -20°C inside the daq bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold tag remained in the staging dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٥/٠٣ کاژێر ٠٧:٣٥ «bus regulator»ـەکە لە ناو «SCADA meter»ـەکەدا «voltage sag»ـەکەی لە ١.١٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «trip»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «inverter bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switch bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 15/03 at 07:35, if the bus regulator\'s voltage sag in the SCADA meter was not more than 1.1%, the technician said "With pleasure" that no trip would be implemented there. If the inverter bank is not recharged by the end of the day, no charge will remain in the switch bay.'),
    ]

    def test_batch230_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch230_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch231QuotedEnglish(unittest.TestCase):
    """Batch 231: all 4 Fail, 25 errors, 0 correction false
    positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٢/٠٧ کاژێر ١١:٢٠ «agent relay»ـەکە لە ناو «spool buffer»ـەکەدا نیشانی نەدا کە «queue latency» لە ١٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «token limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨ خولەک «mTLS handshake»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «nonce token»ـێک لە «enclave»ـەکەدا تۆمار ناکرێت.',
         'On 2027/02/07 at 11:20, if the agent relay inside the spool buffer did not show that queue latency had fallen below 10 milliseconds, the engineer said "With pleasure" that no flush was needed and the token limiter would not stop there. Also, if the mTLS handshake does not complete properly after 18 minutes, no nonce token will be recorded in the enclave.'),
        ('ئەگەر تا ٢٧/٠٢/٢٠٢٧ کاژێر ١٧:٠٥ «intake log»ـەکە لە لایەن «notary»ـەکەوە پەسەند نەکرێت، ئەوا «clearing ledger»ـەکە هیچ «credit note»ـێک لەوێدا دەرناکات و سەرت مەیەشێنە، هیچ «objection»ـێکیش جێبەجێ ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «stabilization fund»ـەکە خەرج ناکرێت.',
         "If the intake log is not approved by the notary by 27/02/2027 at 17:05, the clearing ledger will issue no credit note there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٥/٠٢/٢٠٢٧ کاژێر ٢٠:٣٠ «thermal chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -15°C گەیاند، بەڵام «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «limiter»ـەکە دووبارە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading dock»ـەکەدا نەما.',
         'Although on 05/02/2027 at 20:30 the thermal chamber reached -15°C inside the CAN bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢١/٠٣ کاژێر ٠٨:٤٥ «line regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage flicker»ـەکەی لە ١.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «lockout»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «UPS bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «breaker bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 21/03 at 08:45, if the line regulator\'s voltage flicker in the RTU meter was not more than 1.4%, the technician said "With pleasure" that no lockout would be implemented there. If the UPS bank is not recharged by the end of the day, no charge will remain in the breaker bay.'),
    ]

    def test_batch231_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch231_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch232QuotedEnglish(unittest.TestCase):
    """Batch 232: all 4 Fail, 22 errors, 0 correction false
    positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٢/١٢ کاژێر ١٠:٠٥ «proxy daemon»ـەکە لە ناو «replay buffer»ـەکەدا نیشانی نەدا کە «drain latency» لە ١١ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠ خولەک «key rotation»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «KMS»ـەکەدا تۆمار ناکرێت.',
         'On 2027/02/12 at 10:05, if the proxy daemon inside the replay buffer did not show that drain latency had fallen below 11 milliseconds, the engineer said "With pleasure" that no purge was needed and the rate limiter would not stop there. Also, if the key rotation does not complete properly after 20 minutes, no lease token will be recorded in the KMS.'),
        ('ئەگەر تا ٠٤/٠٣/٢٠٢٧ کاژێر ١٦:٤٠ «dispatch log»ـەکە لە لایەن «mediator»ـەکەوە پەسەند نەکرێت، ئەوا «escrow ledger»ـەکە هیچ «debit memo»ـیەک لەوێدا دەرناکات و خەمت نەبێت، هیچ «challenge»ـێکیش جێبەجێ ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «reserve fund»ـەکە خەرج ناکرێت.',
         "If the dispatch log is not approved by the mediator by 04/03/2027 at 16:40, the escrow ledger will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٠/٠٢/٢٠٢٧ کاژێر ١٩:٣٥ «climate chamber»ـەکە لە ناو «LIN bus»ـەکەدا پلەی گەرمیی بە -28°C گەیاند، «calibration drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە دووبارە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 10/02/2027 at 19:35 the climate chamber reached -28°C inside the LIN bus, its calibration drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٨/٠٣ کاژێر ٠٧:٢٥ «step regulator»ـەکە لە ناو «IED meter»ـەکەدا «voltage droop»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «bypass»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 28/03 at 07:25, if the step regulator\'s voltage droop in the IED meter was not more than 1.6%, the technician said "With pleasure" that no bypass would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch232_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch232_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("voltage drop", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch233QuotedEnglish(unittest.TestCase):
    """Batch 233: all 4 Fail, 25 errors, 0 correction false
    positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٢/١٨ کاژێر ١١:١٥ «ingest proxy»ـەکە لە ناو «ring queue»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «drain»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٢ خولەک «attestation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «ephemeral token»ـێک لە «enclave»ـەکەدا تۆمار ناکرێت.',
         'On 2027/02/18 at 11:15, if the ingest proxy inside the ring queue did not show that ack latency had fallen below 12 milliseconds, the engineer said "With pleasure" that no drain was needed and the quota limiter would not stop there. Also, if the attestation check does not complete properly after 22 minutes, no ephemeral token will be recorded in the enclave.'),
        ('ئەگەر تا ١٠/٠٣/٢٠٢٧ کاژێر ١٥:٥٥ «settlement log»ـەکە لە لایەن «arbiter»ـەکەوە پەسەند نەکرێت، ئەوا «trust account»ـەکە هیچ «credit memo»ـیەک لەوێدا دەرناکات و سەرت مەیەشێنە، هیچ «objection»ـێکیش جێبەجێ ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «severability clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «contingency fund»ـەکە خەرج ناکرێت.',
         "If the settlement log is not approved by the arbiter by 10/03/2027 at 15:55, the trust account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the severability clause is not clearly proven in the meeting, no amount will be disbursed from the contingency fund."),
        ('هەرچەندە لە ١٦/٠٢/٢٠٢٧ کاژێر ٢٠:٠٥ «stability chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -22°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە دووبارە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «staging dock»ـەکەدا نەما.',
         'Although on 16/02/2027 at 20:05 the stability chamber reached -22°C inside the SPI bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the staging dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٢/٠٤ کاژێر ٠٨:١٠ «buck regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage ripple»ـەکەی لە ١.٩٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «derating»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «supercapacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 02/04 at 08:10, if the buck regulator\'s voltage ripple in the PMU meter was not more than 1.9%, the technician said "With pleasure" that no derating would be implemented there. If the supercapacitor bank is not recharged by the end of the day, no charge will remain in the switchgear bay.'),
    ]

    def test_batch233_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(
                bot.translate_text(corrected.text, "ckb", "en"),
                expected, text)

    def test_batch233_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("Seerability", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch234QuotedEnglish(unittest.TestCase):
    """Batch 234: all 4 Fail, 22 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٢/٢٤ کاژێر ١٠:٣٠ «stream relay»ـەکە لە ناو «frame buffer»ـەکەدا نیشانی نەدا کە «frame latency» لە ١٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «restart»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٥ خولەک «revocation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «KMS»ـەکەدا تۆمار ناکرێت.',
         'On 2027/02/24 at 10:30, if the stream relay inside the frame buffer did not show that frame latency had fallen below 14 milliseconds, the engineer said "With pleasure" that no restart was needed and the burst limiter would not stop there. Also, if the revocation check does not complete properly after 25 minutes, no lease token will be recorded in the KMS.'),
        ('ئەگەر تا ١٦/٠٣/٢٠٢٧ کاژێر ١٦:١٠ «custody log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout»ـێک لەوێدا ناکات و سەرت مەیەشێنە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the custody log is not approved by the verifier by 16/03/2027 at 16:10, the escrow account will make no payout there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٢/٠٢/٢٠٢٧ کاژێر ١٩:٥٠ «burn-in chamber»ـەکە لە ناو «I2C bus»ـەکەدا پلەی گەرمیی بە -26°C گەیاند، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 22/02/2027 at 19:50 the burn-in chamber reached -26°C inside the I2C bus, its thermal drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٨/٠٤ کاژێر ٠٧:٤٥ «boost regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage sag»ـەکەی لە ٢.١٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 08/04 at 07:45, if the boost regulator\'s voltage sag in the RTU meter was not more than 2.1%, the technician said "With pleasure" that no load shedding would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch234_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch234_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("proof", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch235QuotedEnglish(unittest.TestCase):
    """Batch 235: all 4 Fail, 22 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٣/٠٢ کاژێر ١١:٠٠ «edge relay»ـەکە لە ناو «chunk buffer»ـەکەدا نیشانی نەدا کە «chunk latency» لە ١٥ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٨ خولەک «key rotation»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'On 2027/03/02 at 11:00, if the edge relay inside the chunk buffer did not show that chunk latency had fallen below 15 milliseconds, the engineer said "With pleasure" that no flush was needed and the rate limiter would not stop there. Also, if the key rotation does not complete properly after 28 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢١/٠٣/٢٠٢٧ کاژێر ١٥:٣٠ «transfer log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit note»ـێک لەوێدا دەرناکات و سەرت مەیەشێنە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the transfer log is not approved by the auditor by 21/03/2027 at 15:30, the clearing account will issue no credit note there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٨/٠٢/٢٠٢٧ کاژێر ٢٠:٢٠ «conditioning chamber»ـەکە لە ناو «UART bus»ـەکەدا پلەی گەرمیی بە -24°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading dock»ـەکەدا نەما.',
         'Although on 28/02/2027 at 20:20 the conditioning chamber reached -24°C inside the UART bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٤/٠٤ کاژێر ٠٨:٢٠ «buck-boost regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 14/04 at 08:20, if the buck-boost regulator\'s voltage dip in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch235_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch235_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("air conditioning", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch236QuotedEnglish(unittest.TestCase):
    """Batch 236: all 4 Fail, 17 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٣/٠٨ کاژێر ١٠:٤٥ «ingress relay»ـەکە لە ناو «segment buffer»ـەکەدا نیشانی نەدا کە «segment latency» لە ١٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «drain»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٣٠ خولەک «attestation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «nonce token»ـێک لە «enclave»ـەکەدا تۆمار ناکرێت.',
         'On 2027/03/08 at 10:45, if the ingress relay inside the segment buffer did not show that segment latency had fallen below 16 milliseconds, the engineer said "With pleasure" that no drain was needed and the quota limiter would not stop there. Also, if the attestation check does not complete properly after 30 minutes, no nonce token will be recorded in the enclave.'),
        ('ئەگەر تا ٢٦/٠٣/٢٠٢٧ کاژێر ١٦:١٥ «shipment log»ـەکە لە لایەن «inspector»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the shipment log is not approved by the inspector by 26/03/2027 at 16:15, the escrow account will make no payout there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٥/٠٣/٢٠٢٧ کاژێر ١٩:٥٠ «burn-in chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -30°C گەیاند، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 05/03/2027 at 19:50 the burn-in chamber reached -30°C inside the SPI bus, its thermal drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٠/٠٤ کاژێر ٠٧:٥٥ «step-up regulator»ـەکە لە ناو «IED meter»ـەکەدا «voltage sag»ـەکەی لە ٢.٠٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 20/04 at 07:55, if the step-up regulator\'s voltage sag in the IED meter was not more than 2.0%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch236_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch236_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch237QuotedEnglish(unittest.TestCase):
    """Batch 237: all 4 Fail, 14 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٣/١٤ کاژێر ١١:٢٥ «egress relay»ـەکە لە ناو «packet buffer»ـەکەدا نیشانی نەدا کە «packet latency» لە ١٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «token limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٣٢ خولەک «key rotation»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'On 2027/03/14 at 11:25, if the egress relay inside the packet buffer did not show that packet latency had fallen below 18 milliseconds, the engineer said "With pleasure" that no flush was needed and the token limiter would not stop there. Also, if the key rotation does not complete properly after 32 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٣١/٠٣/٢٠٢٧ کاژێر ١٥:٤٥ «manifest log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit note»ـێک لەوێدا دەرناکات و سەرت مەیەشێنە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the manifest log is not approved by the auditor by 31/03/2027 at 15:45, the clearing account will issue no credit note there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١١/٠٣/٢٠٢٧ کاژێر ٢٠:١٥ «conditioning chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -34°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading dock»ـەکەدا نەما.',
         'Although on 11/03/2027 at 20:15 the conditioning chamber reached -34°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٦/٠٤ کاژێر ٠٨:٣٠ «tap regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٩٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 26/04 at 08:30, if the tap regulator\'s voltage dip in the PMU meter was not more than 1.9%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch237_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch237_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch238QuotedEnglish(unittest.TestCase):
    """Batch 238: all 4 Fail, 14 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٣/١٩ کاژێر ١٠:٥٥ «ingest relay»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «tail latency» لە ١٩ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «token limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٣٤ خولەک «attestation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «nonce token»ـێک لە «enclave»ـەکەدا تۆمار ناکرێت.',
         'On 2027/03/19 at 10:55, if the ingest relay inside the ring buffer did not show that tail latency had fallen below 19 milliseconds, the engineer said "With pleasure" that no flush was needed and the token limiter would not stop there. Also, if the attestation check does not complete properly after 34 minutes, no nonce token will be recorded in the enclave.'),
        ('ئەگەر تا ٠٤/٠٤/٢٠٢٧ کاژێر ١٦:٢٠ «ledger log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout»ـێک لەوێدا ناکات و سەرت مەیەشێنە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the ledger log is not approved by the verifier by 04/04/2027 at 16:20, the escrow account will make no payout there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٦/٠٣/٢٠٢٧ کاژێر ١٩:٤٠ «vacuum chamber»ـەکە لە ناو «sensor bus»ـەکەدا پلەی گەرمیی بە -29°C گەیاند، «calibration drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer bay»ـەکەدا نەما.',
         'Although on 16/03/2027 at 19:40 the vacuum chamber reached -29°C inside the sensor bus, its calibration drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٣٠/٠٤ کاژێر ٠٨:٠٥ «voltage regulator»ـەکە لە ناو «phasor meter»ـەکەدا «frequency dip»ـەکەی لە ١.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «throttling»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery rack»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «transformer bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 30/04 at 08:05, if the voltage regulator\'s frequency dip in the phasor meter was not more than 1.7%, the technician said "With pleasure" that no throttling would be implemented there. If the battery rack is not recharged by the end of the day, no charge will remain in the transformer bay.'),
    ]

    def test_batch238_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch238_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch239QuotedEnglish(unittest.TestCase):
    """Batch 239: all 4 Fail, 20 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٣/٢٥ کاژێر ١١:١٠ «trace collector»ـەکە لە ناو «wal buffer»ـەکەدا نیشانی نەدا کە «export latency» لە ٢٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «drain»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٣٦ خولەک «revocation check»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «KMS»ـەکەدا تۆمار ناکرێت.',
         'On 2027/03/25 at 11:10, if the trace collector inside the wal buffer did not show that export latency had fallen below 20 milliseconds, the engineer said "With pleasure" that no drain was needed and the burst limiter would not stop there. Also, if the revocation check does not complete properly after 36 minutes, no lease token will be recorded in the KMS.'),
        ('ئەگەر تا ١٠/٠٤/٢٠٢٧ کاژێر ١٥:٥٠ «audit log»ـەکە لە لایەن «registrar»ـەکەوە پەسەند نەکرێت، ئەوا «clearing ledger»ـەکە هیچ «credit memo»ـیەک لەوێدا دەرناکات و سەرت مەیەشێنە، هیچ «rebuttal»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «contingency reserve»ـەکەدا خەرج ناکرێت.',
         "If the audit log is not approved by the registrar by 10/04/2027 at 15:50, the clearing ledger will issue no credit memo there, and don't worry—no rebuttal will be processed either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be disbursed from the contingency reserve."),
        ('هەرچەندە لە ٢٢/٠٣/٢٠٢٧ کاژێر ٢٠:٠٥ «environmental chamber»ـەکە لە ناو «telemetry bus»ـەکەدا پلەی گەرمیی بە -31°C گەیاند، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine tag»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 22/03/2027 at 20:05 the environmental chamber reached -31°C inside the telemetry bus, its thermal drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine tag remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٥/٠٥ کاژێر ٠٨:٢٥ «load regulator»ـەکە لە ناو «SCADA meter»ـەکەدا «voltage excursion»ـەکەی لە ١.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «fuel cell bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 05/05 at 08:25, if the load regulator\'s voltage excursion in the SCADA meter was not more than 1.5%, the technician said "With pleasure" that no shedding would be implemented there. If the fuel cell bank is not recharged by the end of the day, no charge will remain in the switchgear bay.'),
    ]

    def test_batch239_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch239_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch240QuotedEnglish(unittest.TestCase):
    """Batch 240: all 4 Fail, 16 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٣/٣١ کاژێر ١٠:٤٠ «span shipper»ـەکە لە ناو «batch queue»ـەکەدا نیشانی نەدا کە «p99 latency» لە ٢٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٣٨ خولەک «key exchange»ـەکە بە دروستی تەواو نەبێت، ئەوا هیچ «ephemeral token»ـێک لە «keystore»ـەکەدا تۆمار ناکرێت.',
         'On 2027/03/31 at 10:40, if the span shipper inside the batch queue did not show that p99 latency had fallen below 22 milliseconds, the engineer said "With pleasure" that no purge was needed and the quota limiter would not stop there. Also, if the key exchange does not complete properly after 38 minutes, no ephemeral token will be recorded in the keystore.'),
        ('ئەگەر تا ١٥/٠٤/٢٠٢٧ کاژێر ١٦:٠٥ «compliance log»ـەکە لە لایەن «mediator»ـەکەوە پەسەند نەکرێت، ئەوا «escrow ledger»ـەکە هیچ «debit note»ـێک لەوێدا دەرناکات و سەرت مەیەشێنە، هیچ «counterclaim»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «contingency reserve»ـەکەدا خەرج ناکرێت.',
         "If the compliance log is not approved by the mediator by 15/04/2027 at 16:05, the escrow ledger will issue no debit note there, and don't worry—no counterclaim will be processed either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be disbursed from the contingency reserve."),
        ('هەرچەندە لە ٢٧/٠٣/٢٠٢٧ کاژێر ١٩:٣٠ «test chamber»ـەکە لە ناو «daq bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «zero drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 27/03/2027 at 19:30 the test chamber reached -36°C inside the daq bus, its zero drift was still ongoing. After the compressor and the limiter were recalibrated, no hold tag remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١١/٠٥ کاژێر ٠٧:٥٠ «bus regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٢٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «lockout»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 11/05 at 07:50, if the bus regulator\'s voltage sag in the RTU meter was not more than 1.2%, the technician said "With pleasure" that no lockout would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch240_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch240_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch241QuotedEnglish(unittest.TestCase):
    """Batch 241: all 4 Fail, 23 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٤/٠٥ کاژێر ١١:٠٥ «log forwarder»ـەکە لە ناو «wal buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٢٤ میلیچرکە کەمتر بووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «drain»ـێک پێویست نییە و «quota limiter»ـەکە لەوێ ناوەستێت. هەروەها ئەگەر دوای ٤٠ خولەک «key rotation»ـەکە بە تەواوی سەرکەوتوو نەبێت، هیچ «ephemeral token»ـێک لە ناو «keystore»ـەکەدا تۆمار ناکرێت.',
         'On 2027/04/05 at 11:05, if the log forwarder inside the wal buffer did not show that ack latency had fallen below 24 milliseconds, the engineer said "With pleasure" that no drain was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 40 minutes, no ephemeral token will be recorded in the keystore.'),
        ('ئەگەر تا ٢١/٠٤/٢٠٢٧ کاژێر ١٦:٣٠ «settlement log»ـەکە لە لایەن «registrar»ـەکەوە پەسەند نەکرێت، ئەوا «escrow ledger»ـەکە هیچ «debit note»ـێک لەوێ دەرناکات و خەمت نەبێت، هیچ «counterclaim»ـێکیش جێبەجێ ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، هیچ بڕە پارەیەک لە «contingency reserve»ـەکەوە خەرج ناکرێت.',
         "If the settlement log is not approved by the registrar by 21/04/2027 at 16:30, the escrow ledger will issue no debit note there, and don't worry—no counterclaim will be processed either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be disbursed from the contingency reserve."),
        ('هەرچەندە لە ٠٢/٠٤/٢٠٢٧ کاژێر ١٩:٤٥ «thermal chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -25°C گەیاند، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ڕێکخستنەوەی «compressor» و «limiter»ـەکە، هیچ «hold tag»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 02/04/2027 at 19:45 the thermal chamber reached -25°C inside the CAN bus, its thermal drift was still ongoing. After the compressor and the limiter were recalibrated, no hold tag remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٧/٠٥ کاژێر ٠٨:١٥ «line regulator»ـەکە لە ناو «SCADA meter»ـەکەدا «voltage sag»ـەکەی لە ١.٣٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «lockout»ـێک لەوێ جێبەجێ ناکرێت. ئەگەر تا کۆتایی ڕۆژەکە «battery bank»ـەکە بارگاوی نەکرێتەوە، هیچ بارگاوییەک لە «feeder bay»ـەکەدا نامێنێت.',
         'In the 2027 season, on 17/05 at 08:15, if the line regulator\'s voltage sag in the SCADA meter was not more than 1.3%, the technician said "With pleasure" that no lockout would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch241_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch241_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("unloaded", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch242QuotedEnglish(unittest.TestCase):
    """Batch 242: all 4 Fail, 12 errors, 0 correction false positives."""

    TEXTS = [
        ('ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٤/١١ کاژێر ١١:٢٠ «ingest agent»ـەکە لە ناو «spill buffer»ـەکەدا نیشانی نەدا کە «flush latency» لە ٢٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «trim»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٤٢ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'On 2027/04/11 at 11:20, if the ingest agent inside the spill buffer did not show that flush latency had fallen below 26 milliseconds, the engineer said "With pleasure" that no trim was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 42 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٧/٠٤/٢٠٢٧ کاژێر ١٦:٤٥ «clearing log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «waiver clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the clearing log is not approved by the verifier by 27/04/2027 at 16:45, the escrow account will issue no payout memo there, and don't worry—no objection will be processed either. However, if the waiver clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٨/٠٤/٢٠٢٧ کاژێر ٢٠:٠٠ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -29°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 08/04/2027 at 20:00 the climate chamber reached -29°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٣/٠٥ کاژێر ٠٨:٤٠ «step regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 23/05 at 08:40, if the step regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch242_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch242_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("proof", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch243QuotedEnglish(unittest.TestCase):
    """Batch 243: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٤/١٧ کاژێر ١١:٣٥ «egress agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٢٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٤٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/04/17 at 11:35, if the egress agent inside the ring buffer did not show that ack latency had fallen below 28 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 44 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٣/٠٥/٢٠٢٧ کاژێر ١٦:٥٥ «audit log»ـەکە لە لایەن «registrar»ـەکەوە پەسەند نەکرێت، ئەوا «clearing ledger»ـەکە هیچ «refund memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «appeal»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «contingency reserve»ـەکەدا خەرج ناکرێت.',
         "If the audit log is not approved by the registrar by 03/05/2027 at 16:55, the clearing ledger will issue no refund memo there, and don't worry—no appeal will be processed either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be disbursed from the contingency reserve."),
        ('هەرچەندە لە ١٤/٠٤/٢٠٢٧ کاژێر ٢٠:١٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -33°C گەیاند، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 14/04/2027 at 20:15 the environmental chamber reached -33°C inside the CAN bus, its thermal drift was still ongoing. After the compressor and the limiter were recalibrated, no hold tag remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٩/٠٥ کاژێر ٠٨:٥٠ «tap regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «lockout»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 29/05 at 08:50, if the tap regulator\'s voltage sag in the PMU meter was not more than 1.4%, the technician said "With pleasure" that no lockout would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch243_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch243_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch244QuotedEnglish(unittest.TestCase):
    """Batch 244: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٤/٢٣ کاژێر ١١:٥٠ «relay agent»ـەکە لە ناو «frame buffer»ـەکەدا نیشانی نەدا کە «frame latency» لە ٣٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٤٦ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/04/23 at 11:50, if the relay agent inside the frame buffer did not show that frame latency had fallen below 30 milliseconds, the engineer said "With pleasure" that no flush was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 46 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٩/٠٥/٢٠٢٧ کاژێر ١٧:٠٥ «custody log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the custody log is not approved by the verifier by 09/05/2027 at 17:05, the escrow account will issue no payout memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٠/٠٤/٢٠٢٧ کاژێر ٢٠:٣٠ «burn-in chamber»ـەکە لە ناو «I2C bus»ـەکەدا پلەی گەرمیی بە -31°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 20/04/2027 at 20:30 the burn-in chamber reached -31°C inside the I2C bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٤/٠٦ کاژێر ٠٩:٠٥ «boost regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٢٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 04/06 at 09:05, if the boost regulator\'s voltage dip in the RTU meter was not more than 1.2%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch244_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch244_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch245QuotedEnglish(unittest.TestCase):
    """Batch 245: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٤/٢٩ کاژێر ١١:١٥ «proxy agent»ـەکە لە ناو «slot buffer»ـەکەدا نیشانی نەدا کە «slot latency» لە ٣٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٤٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/04/29 at 11:15, if the proxy agent inside the slot buffer did not show that slot latency had fallen below 32 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 48 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٥/٠٥/٢٠٢٧ کاژێر ١٧:٢٠ «transfer log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the transfer log is not approved by the auditor by 15/05/2027 at 17:20, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٦/٠٤/٢٠٢٧ کاژێر ٢٠:٤٥ «conditioning chamber»ـەکە لە ناو «UART bus»ـەکەدا پلەی گەرمیی بە -27°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 26/04/2027 at 20:45 the conditioning chamber reached -27°C inside the UART bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٠/٠٦ کاژێر ٠٩:٢٠ «buck-boost regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 10/06 at 09:20, if the buck-boost regulator\'s voltage sag in the PMU meter was not more than 1.5%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch245_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch245_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch246QuotedEnglish(unittest.TestCase):
    """Batch 246: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٥/٠٥ کاژێر ١١:٣٠ «router agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٣٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٥٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/05/05 at 11:30, if the router agent inside the page buffer did not show that page latency had fallen below 34 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 50 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢١/٠٥/٢٠٢٧ کاژێر ١٧:٣٥ «shipment log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the shipment log is not approved by the verifier by 21/05/2027 at 17:35, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٢/٠٥/٢٠٢٧ کاژێر ٢١:٠٠ «test chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -32°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 02/05/2027 at 21:00 the test chamber reached -32°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٦/٠٦ کاژێر ٠٩:٣٥ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 16/06 at 09:35, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.4%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch246_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch246_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch247QuotedEnglish(unittest.TestCase):
    """Batch 247: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٥/١١ کاژێر ١١:٤٥ «broker agent»ـەکە لە ناو «chunk buffer»ـەکەدا نیشانی نەدا کە «chunk latency» لە ٣٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٥٢ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/05/11 at 11:45, if the broker agent inside the chunk buffer did not show that chunk latency had fallen below 36 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 52 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٧/٠٥/٢٠٢٧ کاژێر ١٧:٥٠ «manifest log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the manifest log is not approved by the auditor by 27/05/2027 at 17:50, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٨/٠٥/٢٠٢٧ کاژێر ٢١:١٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 08/05/2027 at 21:15 the environmental chamber reached -35°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٢/٠٦ کاژێر ٠٩:٥٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 22/06 at 09:50, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch247_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch247_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch248QuotedEnglish(unittest.TestCase):
    """Batch 248: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٥/١٧ کاژێر ١٢:٠٠ «mux agent»ـەکە لە ناو «slab buffer»ـەکەدا نیشانی نەدا کە «slab latency» لە ٣٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٥٤ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/05/17 at 12:00, if the mux agent inside the slab buffer did not show that slab latency had fallen below 38 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 54 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٢/٠٦/٢٠٢٧ کاژێر ١٨:٠٥ «ledger log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the ledger log is not approved by the verifier by 02/06/2027 at 18:05, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٤/٠٥/٢٠٢٧ کاژێر ٢١:٣٠ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -30°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 14/05/2027 at 21:30 the climate chamber reached -30°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٨/٠٦ کاژێر ١٠:٠٥ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 28/06 at 10:05, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch248_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch248_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch249QuotedEnglish(unittest.TestCase):
    """Batch 249: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٥/٢٣ کاژێر ١٢:١٥ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٤٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٥٦ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/05/23 at 12:15, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 40 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 56 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٨/٠٦/٢٠٢٧ کاژێر ١٨:٢٠ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 08/06/2027 at 18:20, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٠/٠٥/٢٠٢٧ کاژێر ٢١:٤٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -34°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 20/05/2027 at 21:45 the environmental chamber reached -34°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٤/٠٧ کاژێر ١٠:٢٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 04/07 at 10:20, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.7%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch249_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch249_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch250QuotedEnglish(unittest.TestCase):
    """Batch 250: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٥/٢٩ کاژێر ١٢:٣٠ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٤٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٥٨ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/05/29 at 12:30, if the tunnel agent inside the page buffer did not show that page latency had fallen below 42 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 58 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٤/٠٦/٢٠٢٧ کاژێر ١٨:٣٥ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 14/06/2027 at 18:35, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٦/٠٥/٢٠٢٧ کاژێر ٢٢:٠٠ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 26/05/2027 at 22:00 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٠/٠٧ کاژێر ١٠:٣٥ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٩٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 10/07 at 10:35, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.9%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch250_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch250_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch251QuotedEnglish(unittest.TestCase):
    """Batch 251: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٦/٠٤ کاژێر ١٢:٤٥ «gateway agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٤٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٦٠ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/06/04 at 12:45, if the gateway agent inside the ring buffer did not show that ack latency had fallen below 44 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 60 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٠/٠٦/٢٠٢٧ کاژێر ١٨:٥٠ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 20/06/2027 at 18:50, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠١/٠٦/٢٠٢٧ کاژێر ٢٢:١٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 01/06/2027 at 22:15 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٦/٠٧ کاژێر ١٠:٥٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 16/07 at 10:50, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch251_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch251_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch252QuotedEnglish(unittest.TestCase):
    """Batch 252: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٦/١٠ کاژێر ١٣:٠٠ «relay agent»ـەکە لە ناو «frame buffer»ـەکەدا نیشانی نەدا کە «frame latency» لە ٤٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٦٢ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/06/10 at 13:00, if the relay agent inside the frame buffer did not show that frame latency had fallen below 46 milliseconds, the engineer said "With pleasure" that no flush was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 62 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٦/٠٦/٢٠٢٧ کاژێر ١٩:٠٥ «custody log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «payout memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the custody log is not approved by the verifier by 26/06/2027 at 19:05, the escrow account will issue no payout memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٧/٠٦/٢٠٢٧ کاژێر ٢٢:٣٠ «burn-in chamber»ـەکە لە ناو «I2C bus»ـەکەدا پلەی گەرمیی بە -33°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 07/06/2027 at 22:30 the burn-in chamber reached -33°C inside the I2C bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٢/٠٧ کاژێر ١١:٠٥ «boost regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 22/07 at 11:05, if the boost regulator\'s voltage dip in the RTU meter was not more than 1.5%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch252_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch252_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch253QuotedEnglish(unittest.TestCase):
    """Batch 253: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٦/١٦ کاژێر ١٣:١٥ «proxy agent»ـەکە لە ناو «slot buffer»ـەکەدا نیشانی نەدا کە «slot latency» لە ٤٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٦٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/06/16 at 13:15, if the proxy agent inside the slot buffer did not show that slot latency had fallen below 48 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 64 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٢/٠٧/٢٠٢٧ کاژێر ١٩:٢٠ «transfer log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the transfer log is not approved by the auditor by 02/07/2027 at 19:20, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٣/٠٦/٢٠٢٧ کاژێر ٢٢:٤٥ «conditioning chamber»ـەکە لە ناو «UART bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 13/06/2027 at 22:45 the conditioning chamber reached -37°C inside the UART bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٨/٠٧ کاژێر ١١:٢٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 28/07 at 11:20, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.7%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch253_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch253_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("air conditioning chamber", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch254QuotedEnglish(unittest.TestCase):
    """Batch 254: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٦/٢٢ کاژێر ١٣:٣٠ «router agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٥٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٦٦ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/06/22 at 13:30, if the router agent inside the page buffer did not show that page latency had fallen below 50 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 66 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٨/٠٧/٢٠٢٧ کاژێر ١٩:٣٥ «shipment log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the shipment log is not approved by the verifier by 08/07/2027 at 19:35, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٩/٠٦/٢٠٢٧ کاژێر ٢٣:٠٠ «test chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -32°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 19/06/2027 at 23:00 the test chamber reached -32°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٣/٠٨ کاژێر ١١:٣٥ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 03/08 at 11:35, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch254_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch254_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch255QuotedEnglish(unittest.TestCase):
    """Batch 255: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٦/٢٨ کاژێر ١٣:٤٥ «broker agent»ـەکە لە ناو «chunk buffer»ـەکەدا نیشانی نەدا کە «chunk latency» لە ٥٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٦٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/06/28 at 13:45, if the broker agent inside the chunk buffer did not show that chunk latency had fallen below 52 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 68 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٤/٠٧/٢٠٢٧ کاژێر ١٩:٥٠ «manifest log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the manifest log is not approved by the auditor by 14/07/2027 at 19:50, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٥/٠٦/٢٠٢٧ کاژێر ٢٣:١٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 25/06/2027 at 23:15 the environmental chamber reached -36°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٩/٠٨ کاژێر ١١:٥٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 09/08 at 11:50, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch255_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch255_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch256QuotedEnglish(unittest.TestCase):
    """Batch 256: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٧/٠٤ کاژێر ١٤:٠٠ «mux agent»ـەکە لە ناو «slab buffer»ـەکەدا نیشانی نەدا کە «slab latency» لە ٥٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٧٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/07/04 at 14:00, if the mux agent inside the slab buffer did not show that slab latency had fallen below 54 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 70 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٠/٠٧/٢٠٢٧ کاژێر ٢٠:٠٥ «ledger log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the ledger log is not approved by the verifier by 20/07/2027 at 20:05, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠١/٠٧/٢٠٢٧ کاژێر ٢٣:٣٠ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -31°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 01/07/2027 at 23:30 the climate chamber reached -31°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٥/٠٨ کاژێر ١٢:٠٥ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 15/08 at 12:05, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch256_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch256_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch257QuotedEnglish(unittest.TestCase):
    """Batch 257: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٧/١٠ کاژێر ١٤:١٥ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٥٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٧٢ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/07/10 at 14:15, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 56 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 72 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٦/٠٧/٢٠٢٧ کاژێر ٢٠:٢٠ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 26/07/2027 at 20:20, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٧/٠٧/٢٠٢٧ کاژێر ٢٣:٤٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 07/07/2027 at 23:45 the environmental chamber reached -35°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢١/٠٨ کاژێر ١٢:٢٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 21/08 at 12:20, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch257_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch257_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch258QuotedEnglish(unittest.TestCase):
    """Batch 258: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٧/١٦ کاژێر ١٤:٣٠ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٥٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٧٤ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/07/16 at 14:30, if the tunnel agent inside the page buffer did not show that page latency had fallen below 58 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 74 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠١/٠٨/٢٠٢٧ کاژێر ٢٠:٣٥ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 01/08/2027 at 20:35, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٣/٠٧/٢٠٢٧ کاژێر ٢٤:٠٠ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -32°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 13/07/2027 at 00:00 the climate chamber reached -32°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٧/٠٨ کاژێر ١٢:٣٥ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 27/08 at 12:35, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch258_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch258_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch259QuotedEnglish(unittest.TestCase):
    """Batch 259: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٧/٢٢ کاژێر ١٤:٤٥ «gateway agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٦٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٧٦ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/07/22 at 14:45, if the gateway agent inside the ring buffer did not show that ack latency had fallen below 60 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 76 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٧/٠٨/٢٠٢٧ کاژێر ٢٠:٥٠ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 07/08/2027 at 20:50, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٩/٠٧/٢٠٢٧ کاژێر ٠٠:١٥ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 19/07/2027 at 00:15 the environmental chamber reached -37°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٢/٠٩ کاژێر ١٢:٥٠ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 02/09 at 12:50, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch259_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch259_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch260QuotedEnglish(unittest.TestCase):
    """Batch 260: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٧/٢٨ کاژێر ١٥:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٦٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٧٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/07/28 at 15:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 62 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 78 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٣/٠٨/٢٠٢٧ کاژێر ٢١:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 13/08/2027 at 21:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٥/٠٧/٢٠٢٧ کاژێر ٠٠:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -34°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 25/07/2027 at 00:30 the environmental chamber reached -34°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٨/٠٩ کاژێر ١٣:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 08/09 at 13:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.7%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch260_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch260_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch261QuotedEnglish(unittest.TestCase):
    """Batch 261: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٨/٠٣ کاژێر ١٥:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٦٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٨٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/08/03 at 15:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 64 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 80 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٩/٠٨/٢٠٢٧ کاژێر ٢١:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 19/08/2027 at 21:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٣١/٠٧/٢٠٢٧ کاژێر ٠٠:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 31/07/2027 at 00:45 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٤/٠٩ کاژێر ١٣:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 14/09 at 13:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.5%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch261_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch261_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch262QuotedEnglish(unittest.TestCase):
    """Batch 262: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٨/٠٩ کاژێر ١٥:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٦٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٨٢ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/08/09 at 15:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 66 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 82 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٥/٠٨/٢٠٢٧ کاژێر ٢١:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 25/08/2027 at 21:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٦/٠٨/٢٠٢٧ کاژێر ٠١:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 06/08/2027 at 01:00 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٠/٠٩ کاژێر ١٣:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 20/09 at 13:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch262_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch262_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch263QuotedEnglish(unittest.TestCase):
    """Batch 263: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٨/١٥ کاژێر ١٥:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٦٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٨٤ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/08/15 at 15:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 68 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 84 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٣١/٠٨/٢٠٢٧ کاژێر ٢١:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 31/08/2027 at 21:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٢/٠٨/٢٠٢٧ کاژێر ٠١:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -33°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 12/08/2027 at 01:15 the climate chamber reached -33°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٦/٠٩ کاژێر ١٣:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 26/09 at 13:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch263_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch263_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch264QuotedEnglish(unittest.TestCase):
    """Batch 264: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٨/٢١ کاژێر ١٦:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٧٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٨٦ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/08/21 at 16:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 70 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 86 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٦/٠٩/٢٠٢٧ کاژێر ٢٢:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 06/09/2027 at 22:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٨/٠٨/٢٠٢٧ کاژێر ٠١:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 18/08/2027 at 01:30 the environmental chamber reached -36°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٢/١٠ کاژێر ١٤:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 02/10 at 14:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch264_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch264_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch265QuotedEnglish(unittest.TestCase):
    """Batch 265: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٨/٢٧ کاژێر ١٦:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٧٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٨٨ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/08/27 at 16:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 72 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 88 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٢/٠٩/٢٠٢٧ کاژێر ٢٢:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 12/09/2027 at 22:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٤/٠٨/٢٠٢٧ کاژێر ٠١:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -34°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 24/08/2027 at 01:45 the climate chamber reached -34°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٨/١٠ کاژێر ١٤:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 08/10 at 14:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch265_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch265_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch266QuotedEnglish(unittest.TestCase):
    """Batch 266: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٩/٠٢ کاژێر ١٦:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٧٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٩٠ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/09/02 at 16:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 74 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 90 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٨/٠٩/٢٠٢٧ کاژێر ٢٢:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 18/09/2027 at 22:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٣٠/٠٨/٢٠٢٧ کاژێر ٠٢:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 30/08/2027 at 02:00 the environmental chamber reached -37°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٤/١٠ کاژێر ١٤:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 14/10 at 14:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch266_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch266_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch267QuotedEnglish(unittest.TestCase):
    """Batch 267: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٩/٠٨ کاژێر ١٦:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٧٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٩٢ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/09/08 at 16:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 76 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 92 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٤/٠٩/٢٠٢٧ کاژێر ٢٢:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 24/09/2027 at 22:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٥/٠٩/٢٠٢٧ کاژێر ٠٢:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 05/09/2027 at 02:15 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٠/١٠ کاژێر ١٤:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 20/10 at 14:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch267_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch267_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch268QuotedEnglish(unittest.TestCase):
    """Batch 268: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٩/١٤ کاژێر ١٧:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٧٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٩٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/09/14 at 17:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 78 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 94 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٣٠/٠٩/٢٠٢٧ کاژێر ٢٣:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 30/09/2027 at 23:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١١/٠٩/٢٠٢٧ کاژێر ٠٢:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 11/09/2027 at 02:30 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٦/١٠ کاژێر ١٥:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 26/10 at 15:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch268_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch268_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch269QuotedEnglish(unittest.TestCase):
    """Batch 269: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٩/٢٠ کاژێر ١٧:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٨٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٩٦ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/09/20 at 17:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 80 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 96 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٦/١٠/٢٠٢٧ کاژێر ٢٣:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 06/10/2027 at 23:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٧/٠٩/٢٠٢٧ کاژێر ٠٢:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 17/09/2027 at 02:45 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠١/١١ کاژێر ١٥:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 01/11 at 15:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch269_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch269_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch270QuotedEnglish(unittest.TestCase):
    """Batch 270: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/٠٩/٢٦ کاژێر ١٧:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٨٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٩٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/09/26 at 17:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 82 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 98 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٢/١٠/٢٠٢٧ کاژێر ٢٣:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 12/10/2027 at 23:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٣/٠٩/٢٠٢٧ کاژێر ٠٣:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -39°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 23/09/2027 at 03:00 the environmental chamber reached -39°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٧/١١ کاژێر ١٥:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 07/11 at 15:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch270_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch270_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch271QuotedEnglish(unittest.TestCase):
    """Batch 271: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٠/٠٢ کاژێر ١٧:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٨٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٠٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/10/02 at 17:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 84 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 100 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٨/١٠/٢٠٢٧ کاژێر ٢٣:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 18/10/2027 at 23:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٩/٠٩/٢٠٢٧ کاژێر ٠٣:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 29/09/2027 at 03:15 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٣/١١ کاژێر ١٥:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 13/11 at 15:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch271_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch271_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch272QuotedEnglish(unittest.TestCase):
    """Batch 272: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٠/٠٨ کاژێر ١٨:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٨٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٠٢ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/10/08 at 18:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 86 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 102 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٤/١٠/٢٠٢٧ کاژێر ٠٠:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 24/10/2027 at 00:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٥/١٠/٢٠٢٧ کاژێر ٠٣:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 05/10/2027 at 03:30 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٩/١١ کاژێر ١٦:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 19/11 at 16:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch272_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch272_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch273QuotedEnglish(unittest.TestCase):
    """Batch 273: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٠/١٤ کاژێر ١٨:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٨٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٠٤ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/10/14 at 18:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 88 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 104 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٣٠/١٠/٢٠٢٧ کاژێر ٠٠:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 30/10/2027 at 00:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١١/١٠/٢٠٢٧ کاژێر ٠٣:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 11/10/2027 at 03:45 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٥/١١ کاژێر ١٦:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 25/11 at 16:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch273_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch273_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch274QuotedEnglish(unittest.TestCase):
    """Batch 274: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٠/٢٠ کاژێر ١٨:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٩٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٠٦ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/10/20 at 18:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 90 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 106 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٥/١١/٢٠٢٧ کاژێر ٠٠:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 05/11/2027 at 00:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٧/١٠/٢٠٢٧ کاژێر ٠٤:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -40°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 17/10/2027 at 04:00 the environmental chamber reached -40°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠١/١٢ کاژێر ١٦:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 01/12 at 16:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch274_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch274_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch275QuotedEnglish(unittest.TestCase):
    """Batch 275: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٠/٢٦ کاژێر ١٨:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٩٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٠٨ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/10/26 at 18:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 92 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 108 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١١/١١/٢٠٢٧ کاژێر ٠٠:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 11/11/2027 at 00:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٣/١٠/٢٠٢٧ کاژێر ٠٤:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 23/10/2027 at 04:15 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٠٧/١٢ کاژێر ١٦:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 07/12 at 16:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch275_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch275_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch276QuotedEnglish(unittest.TestCase):
    """Batch 276: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١١/٠١ کاژێر ١٩:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٩٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١١٠ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/11/01 at 19:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 94 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 110 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٧/١١/٢٠٢٧ کاژێر ٠١:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 17/11/2027 at 01:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٩/١٠/٢٠٢٧ کاژێر ٠٤:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 29/10/2027 at 04:30 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٣/١٢ کاژێر ١٧:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 13/12 at 17:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch276_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch276_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch277QuotedEnglish(unittest.TestCase):
    """Batch 277: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١١/٠٧ کاژێر ١٩:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ٩٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١١٢ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/11/07 at 19:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 96 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 112 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٣/١١/٢٠٢٧ کاژێر ٠١:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 23/11/2027 at 01:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٤/١١/٢٠٢٧ کاژێر ٠٤:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 04/11/2027 at 04:45 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ١٩/١٢ کاژێر ١٧:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 19/12 at 17:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch277_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch277_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch278QuotedEnglish(unittest.TestCase):
    """Batch 278: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١١/١٣ کاژێر ١٩:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ٩٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١١٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/11/13 at 19:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 98 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 114 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٩/١١/٢٠٢٧ کاژێر ٠١:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 29/11/2027 at 01:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٠/١١/٢٠٢٧ کاژێر ٠٥:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -39°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 10/11/2027 at 05:00 the environmental chamber reached -39°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٢٥/١٢ کاژێر ١٧:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 25/12 at 17:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch278_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch278_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch279QuotedEnglish(unittest.TestCase):
    """Batch 279: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١١/١٩ کاژێر ١٩:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٠٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١١٦ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/11/19 at 19:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 100 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 116 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٥/١٢/٢٠٢٧ کاژێر ٠١:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 05/12/2027 at 01:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٦/١١/٢٠٢٧ کاژێر ٠٥:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 16/11/2027 at 05:15 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٧ـدا لە ڕێکەوتی ٣١/١٢ کاژێر ١٧:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2027 season, on 31/12 at 17:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch279_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch279_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch280QuotedEnglish(unittest.TestCase):
    """Batch 280: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١١/٢٥ کاژێر ٢٠:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٠٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١١٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/11/25 at 20:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 102 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 118 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١١/١٢/٢٠٢٧ کاژێر ٠٢:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 11/12/2027 at 02:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٢/١١/٢٠٢٧ کاژێر ٠٥:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -40°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 22/11/2027 at 05:30 the environmental chamber reached -40°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٦/٠١ کاژێر ١٨:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 06/01 at 18:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch280_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch280_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch281QuotedEnglish(unittest.TestCase):
    """Batch 281: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٢/٠١ کاژێر ٢٠:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٠٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٢٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/12/01 at 20:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 104 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 120 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٧/١٢/٢٠٢٧ کاژێر ٠٢:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 17/12/2027 at 02:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٨/١١/٢٠٢٧ کاژێر ٠٥:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 28/11/2027 at 05:45 the climate chamber reached -37°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٢/٠١ کاژێر ١٨:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 12/01 at 18:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch281_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch281_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch282QuotedEnglish(unittest.TestCase):
    """Batch 282: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٢/٠٧ کاژێر ٢٠:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٠٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٢٢ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/12/07 at 20:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 106 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 122 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٣/١٢/٢٠٢٧ کاژێر ٠٢:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 23/12/2027 at 02:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٤/١٢/٢٠٢٧ کاژێر ٠٦:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 04/12/2027 at 06:00 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٨/٠١ کاژێر ١٨:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 18/01 at 18:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch282_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch282_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch283QuotedEnglish(unittest.TestCase):
    """Batch 283: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٢/١٣ کاژێر ٢٠:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٠٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٢٤ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/12/13 at 20:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 108 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 124 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٩/١٢/٢٠٢٧ کاژێر ٠٢:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 29/12/2027 at 02:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٠/١٢/٢٠٢٧ کاژێر ٠٦:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 10/12/2027 at 06:15 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٤/٠١ کاژێر ١٨:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 24/01 at 18:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch283_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch283_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch284QuotedEnglish(unittest.TestCase):
    """Batch 284: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٢/١٩ کاژێر ٢١:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١١٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٢٦ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/12/19 at 21:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 110 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 126 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٤/٠١/٢٠٢٨ کاژێر ٠٣:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 04/01/2028 at 03:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٦/١٢/٢٠٢٧ کاژێر ٠٦:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -39°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 16/12/2027 at 06:30 the environmental chamber reached -39°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٣٠/٠١ کاژێر ١٩:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 30/01 at 19:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch284_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch284_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch285QuotedEnglish(unittest.TestCase):
    """Batch 285: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٢/٢٥ کاژێر ٢١:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١١٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٢٨ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/12/25 at 21:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 112 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 128 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٠/٠١/٢٠٢٨ کاژێر ٠٣:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 10/01/2028 at 03:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٢/١٢/٢٠٢٧ کاژێر ٠٦:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 22/12/2027 at 06:45 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٥/٠٢ کاژێر ١٩:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 05/02 at 19:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch285_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch285_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch286QuotedEnglish(unittest.TestCase):
    """Batch 286: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٧/١٢/٣١ کاژێر ٢١:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١١٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٣٠ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2027/12/31 at 21:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 114 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 130 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٦/٠١/٢٠٢٨ کاژێر ٠٣:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 16/01/2028 at 03:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٨/١٢/٢٠٢٧ کاژێر ٠٧:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -40°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 28/12/2027 at 07:00 the environmental chamber reached -40°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١١/٠٢ کاژێر ١٩:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 11/02 at 19:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch286_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch286_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch287QuotedEnglish(unittest.TestCase):
    """Batch 287: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠١/٠٦ کاژێر ٢١:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١١٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٣٢ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/01/06 at 21:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 116 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 132 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٢/٠١/٢٠٢٨ کاژێر ٠٣:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 22/01/2028 at 03:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٣/٠١/٢٠٢٨ کاژێر ٠٧:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 03/01/2028 at 07:15 the climate chamber reached -37°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٧/٠٢ کاژێر ١٩:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 17/02 at 19:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch287_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch287_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch288QuotedEnglish(unittest.TestCase):
    """Batch 288: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠١/١٢ کاژێر ٢٢:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١١٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٣٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/01/12 at 22:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 118 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 134 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٨/٠١/٢٠٢٨ کاژێر ٠٤:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 28/01/2028 at 04:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٩/٠١/٢٠٢٨ کاژێر ٠٧:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 09/01/2028 at 07:30 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٣/٠٢ کاژێر ٢٠:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 23/02 at 20:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch288_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch288_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch289QuotedEnglish(unittest.TestCase):
    """Batch 289: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠١/١٨ کاژێر ٢٢:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٢٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٣٦ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/01/18 at 22:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 120 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 136 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٣/٠٢/٢٠٢٨ کاژێر ٠٤:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 03/02/2028 at 04:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٥/٠١/٢٠٢٨ کاژێر ٠٧:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 15/01/2028 at 07:45 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٩/٠٢ کاژێر ٢٠:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 29/02 at 20:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch289_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch289_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch290QuotedEnglish(unittest.TestCase):
    """Batch 290: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠١/٢٤ کاژێر ٢٢:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٢٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٣٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/01/24 at 22:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 122 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 138 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٩/٠٢/٢٠٢٨ کاژێر ٠٤:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 09/02/2028 at 04:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢١/٠١/٢٠٢٨ کاژێر ٠٨:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -39°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 21/01/2028 at 08:00 the environmental chamber reached -39°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٦/٠٣ کاژێر ٢٠:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 06/03 at 20:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch290_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch290_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch291QuotedEnglish(unittest.TestCase):
    """Batch 291: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠١/٣٠ کاژێر ٢٢:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٢٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٤٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/01/30 at 22:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 124 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 140 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٥/٠٢/٢٠٢٨ کاژێر ٠٤:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 15/02/2028 at 04:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٧/٠١/٢٠٢٨ کاژێر ٠٨:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 27/01/2028 at 08:15 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٢/٠٣ کاژێر ٢٠:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 12/03 at 20:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch291_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch291_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch292QuotedEnglish(unittest.TestCase):
    """Batch 292: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٢/٠٥ کاژێر ٢٣:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٢٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٤٢ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/02/05 at 23:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 126 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 142 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢١/٠٢/٢٠٢٨ کاژێر ٠٥:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 21/02/2028 at 05:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٢/٠٢/٢٠٢٨ کاژێر ٠٨:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -40°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 02/02/2028 at 08:30 the environmental chamber reached -40°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٨/٠٣ کاژێر ٢١:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 18/03 at 21:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch292_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch292_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch293QuotedEnglish(unittest.TestCase):
    """Batch 293: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٢/١١ کاژێر ٢٣:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٢٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٤٤ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/02/11 at 23:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 128 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 144 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٧/٠٢/٢٠٢٨ کاژێر ٠٥:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 27/02/2028 at 05:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٨/٠٢/٢٠٢٨ کاژێر ٠٨:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 08/02/2028 at 08:45 the climate chamber reached -37°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٤/٠٣ کاژێر ٢١:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 24/03 at 21:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch293_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch293_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch294QuotedEnglish(unittest.TestCase):
    """Batch 294: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٢/١٧ کاژێر ٢٣:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٣٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٤٦ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/02/17 at 23:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 130 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 146 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٤/٠٣/٢٠٢٨ کاژێر ٠٥:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 04/03/2028 at 05:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ١٤/٠٢/٢٠٢٨ کاژێر ٠٩:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 14/02/2028 at 09:00 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٣٠/٠٣ کاژێر ٢١:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 30/03 at 21:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch294_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch294_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch295QuotedEnglish(unittest.TestCase):
    """Batch 295: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٢/٢٣ کاژێر ٢٣:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٣٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٤٨ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/02/23 at 23:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 132 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 148 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٠/٠٣/٢٠٢٨ کاژێر ٠٥:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 10/03/2028 at 05:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٠/٠٢/٢٠٢٨ کاژێر ٠٩:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -35°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 20/02/2028 at 09:15 the climate chamber reached -35°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٥/٠٤ کاژێر ٢١:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 05/04 at 21:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch295_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch295_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch296QuotedEnglish(unittest.TestCase):
    """Batch 296: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٢/٢٩ کاژێر ٠٠:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٣٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٥٠ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/02/29 at 00:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 134 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 150 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ١٦/٠٣/٢٠٢٨ کاژێر ٠٦:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 16/03/2028 at 06:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢٦/٠٢/٢٠٢٨ کاژێر ٠٩:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -39°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 26/02/2028 at 09:30 the environmental chamber reached -39°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١١/٠٤ کاژێر ٢٢:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 11/04 at 22:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch296_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch296_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch297QuotedEnglish(unittest.TestCase):
    """Batch 297: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٣/٠٦ کاژێر ٠٠:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٣٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٥٢ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/03/06 at 00:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 136 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 152 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٢٢/٠٣/٢٠٢٨ کاژێر ٠٦:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 22/03/2028 at 06:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٠٣/٠٣/٢٠٢٨ کاژێر ٠٩:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 03/03/2028 at 09:45 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٧/٠٤ کاژێر ٢٢:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 17/04 at 22:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch297_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch297_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch298QuotedEnglish(unittest.TestCase):
    """Batch 298: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٣/١٢ کاژێر ٠٠:٣٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٣٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٥٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/03/12 at 00:30, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 138 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 154 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٢٨/٠٣/٢٠٢٨ کاژێر ٠٦:٣٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 28/03/2028 at 06:35, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٠٩/٠٣/٢٠٢٨ کاژێر ١٠:٠٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -40°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 09/03/2028 at 10:00 the environmental chamber reached -40°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٣/٠٤ کاژێر ٢٢:٣٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 23/04 at 22:35, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch298_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch298_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch299QuotedEnglish(unittest.TestCase):
    """Batch 299: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٣/١٨ کاژێر ٠٠:٤٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٤٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٥٦ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/03/18 at 00:45, if the tunnel agent inside the page buffer did not show that page latency had fallen below 140 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 156 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٣/٠٤/٢٠٢٨ کاژێر ٠٦:٥٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 03/04/2028 at 06:50, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ١٥/٠٣/٢٠٢٨ کاژێر ١٠:١٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -37°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 15/03/2028 at 10:15 the climate chamber reached -37°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٩/٠٤ کاژێر ٢٢:٥٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 29/04 at 22:50, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch299_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch299_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch300QuotedEnglish(unittest.TestCase):
    """Batch 300: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٣/٢٤ کاژێر ٠١:٠٠ «bridge agent»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٤٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «evict»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٥٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease token»ـێک لە «vault store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/03/24 at 01:00, if the bridge agent inside the ring buffer did not show that ack latency had fallen below 142 milliseconds, the engineer said "With pleasure" that no evict was needed and the quota limiter would not stop there. Also, if the key rotation does not complete successfully after 158 minutes, no lease token will be recorded in the vault store.'),
        ('ئەگەر تا ٠٩/٠٤/٢٠٢٨ کاژێر ٠٧:٠٥ «settlement log»ـەکە لە لایەن «auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە هیچ «credit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «stabilization fund»ـەکەدا خەرج ناکرێت.',
         "If the settlement log is not approved by the auditor by 09/04/2028 at 07:05, the clearing account will issue no credit memo there, and don't worry—no objection will be processed either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be disbursed from the stabilization fund."),
        ('هەرچەندە لە ٢١/٠٣/٢٠٢٨ کاژێر ١٠:٣٠ «environmental chamber»ـەکە لە ناو «CAN bus»ـەکەدا پلەی گەرمیی بە -38°C گەیاند، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «hold notice»ـێک لە «transfer dock»ـەکەدا نەما.',
         'Although on 21/03/2028 at 10:30 the environmental chamber reached -38°C inside the CAN bus, its offset drift was still ongoing. After the compressor and the limiter were recalibrated, no hold notice remained in the transfer dock.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٥/٠٥ کاژێر ٢٣:٠٥ «voltage regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 05/05 at 23:05, if the voltage regulator\'s voltage sag in the PMU meter was not more than 1.8%, the technician said "With pleasure" that no curtailment would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch300_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch300_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch301QuotedEnglish(unittest.TestCase):
    """Batch 301: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٣/٣٠ کاژێر ٠١:١٥ «tunnel agent»ـەکە لە ناو «page buffer»ـەکەدا نیشانی نەدا کە «page latency» لە ١٤٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «purge»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٦٠ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/03/30 at 01:15, if the tunnel agent inside the page buffer did not show that page latency had fallen below 144 milliseconds, the engineer said "With pleasure" that no purge was needed and the burst limiter would not stop there. Also, if the attestation check does not complete successfully after 160 minutes, no signing token will be recorded in the HSM.'),
        ('ئەگەر تا ١٥/٠٤/٢٠٢٨ کاژێر ٠٧:٢٠ «reconciliation log»ـەکە لە لایەن «verifier»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە هیچ «debit memo»ـێک لەوێدا ناکات و سەرت مەیەشینە، هیچ «challenge»ـێکیش بەڕێوە نابردرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕەپارەیەک لە «reserve fund»ـەکەدا خەرج ناکرێت.',
         "If the reconciliation log is not approved by the verifier by 15/04/2028 at 07:20, the escrow account will issue no debit memo there, and don't worry—no challenge will be processed either. However, if the limitation clause is not clearly proven in the meeting, no amount will be disbursed from the reserve fund."),
        ('هەرچەندە لە ٢٧/٠٣/٢٠٢٨ کاژێر ١٠:٤٥ «climate chamber»ـەکە لە ناو «SPI bus»ـەکەدا پلەی گەرمیی بە -36°C گەیاند، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor» و «لمیتر»ـەکە ڕێک خرانەوە، هیچ «quarantine label»ـێک لە «loading bay»ـەکەدا نەما.',
         'Although on 27/03/2028 at 10:45 the climate chamber reached -36°C inside the SPI bus, its baseline drift was still ongoing. After the compressor and the limiter were recalibrated, no quarantine label remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١١/٠٥ کاژێر ٢٣:٢٠ «tap regulator»ـەکە لە ناو «RTU meter»ـەکەدا «voltage dip»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 11/05 at 23:20, if the tap regulator\'s voltage dip in the RTU meter was not more than 1.6%, the technician said "With pleasure" that no shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch301_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch301_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch302QuotedEnglish(unittest.TestCase):
    """Batch 302: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٤/٠٥ کاژێر ٠١:٣٠ «proxy daemon»ـەکە لە ناو «frame queue»ـەکەدا دەری نەخست کە «request latency»ـەکە لە ١٤٦ میلیچرکە کەمتر بووەتەوە، ئەندازیارەکە وتی «بە چاوان» کە پێویست بە «flush»ـێک ناکات و «throttle limiter»ـەکە لەوێ ناوەستێت. هەروەها ئەگەر «integrity check»ـەکە دوای ١٦٢ خولەک بە سەرکەوتوویی تەواو نەبێت، هیچ «access token»ـێک لە ناو «key vault»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/04/05 at 01:30, if the proxy daemon inside the frame queue did not show that the request latency had fallen below 146 milliseconds, the engineer said "With pleasure" that no flush was needed and the throttle limiter would not stop there. Also, if the integrity check does not complete successfully after 162 minutes, no access token will be recorded in the key vault.'),
        ('ئەگەر تا ٢١/٠٤/٢٠٢٨ کاژێر ٠٧:٣٥ «ledger report»ـەکە لە لایەن «compliance officer»ـەکەوە پەسەند نەکرێت، ئەوا «trust account»ـەکە لەوێ هیچ «payment order»ـێک دەرناکات، و سەرت مەیەشینە، هیچ «appeal»ـێکیش پرۆسێس ناکرێت. بەڵام ئەگەر «indemnity clause»ـەکە لە کۆبوونەوەکەدا بە ڕوونی نەسەلمێندرێت، هیچ بڕە پارەیەک لە «contingency fund»ـەکەوە خەرج ناکرێت.',
         "If the ledger report is not approved by the compliance officer by 21/04/2028 at 07:35, the trust account will issue no payment order there, and don't worry—no appeal will be processed either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be disbursed from the contingency fund."),
        ('هەرچەندە لە ٠٢/٠٤/٢٠٢٨ کاژێر ١١:٠٠ «thermal chamber»ـەکە لە ناو «I2C bus»ـەکەدا پلەی گەرمیی بە -41°C گەیشت، «sensor drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor»ـەکە و «limiter»ـەکە دووبارە ڕێکخرانەوە، هیچ «hold tag»ـێک لە «receiving bay»ـەکەدا نەمایەوە.',
         'Although on 02/04/2028 at 11:00 the thermal chamber reached -41°C inside the I2C bus, its sensor drift was still ongoing. After the compressor and the limiter were recalibrated, no hold tag remained in the receiving bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٧/٠٥ کاژێر ٢٣:٣٥ «load tap changer»ـەکە لە ناو «SCADA meter»ـەکەدا «voltage sag»ـەکەی لە ١.٧٪ زیاتر نەبووبێت، تەکنیکارەکە وتی «بە چاوان» کە هیچ «load shedding»ـێک لەوێ جێبەجێ ناکرێت. ئەگەر «battery bank»ـەکە تا کۆتایی ڕۆژەکە بارگاوی نەکرێتەوە، هیچ بارگاوییەک لە «substation bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 17/05 at 23:35, if the load tap changer\'s voltage sag in the SCADA meter was not more than 1.7%, the technician said "With pleasure" that no load shedding would be implemented there. If the battery bank is not recharged by the end of the day, no charge will remain in the substation bay.'),
    ]

    def test_batch302_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch302_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch303QuotedEnglish(unittest.TestCase):
    """Batch 303: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٤/١١ کاژێر ٠١:٤٥ «relay worker»ـەکە لە ناو «packet queue»ـەکەدا دەری نەخست کە «sync latency»ـەکە لە ١٤٨ میلیچرکە کەمتر بووەتەوە، ئەندازیارەکە وتی «بە چاوان» کە پێویست بە «purge»ـێک ناکات و «rate limiter»ـەکە لەوێ ناوەستێت. هەروەها ئەگەر «cert renewal»ـەکە دوای ١٦٤ خولەک بە سەرکەوتوویی تەواو نەبێت، هیچ «session token»ـێک لە ناو «KMS»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/04/11 at 01:45, if the relay worker inside the packet queue did not show that the sync latency had fallen below 148 milliseconds, the engineer said "With pleasure" that no purge was needed and the rate limiter would not stop there. Also, if the cert renewal does not complete successfully after 164 minutes, no session token will be recorded in the KMS.'),
        ('ئەگەر تا ٢٧/٠٤/٢٠٢٨ کاژێر ٠٧:٥٠ «audit ledger»ـەکە لە لایەن «risk officer»ـەکەوە پەسەند نەکرێت، ئەوا «holding account»ـەکە لەوێ هیچ «chargeback notice»ـێک دەرناکات، و سەرت مەیەشینە، هیچ «dispute»ـێکیش پرۆسێس ناکرێت. بەڵام ئەگەر «termination clause»ـەکە لە کۆبوونەوەکەدا بە ڕوونی نەسەلمێندرێت، هیچ بڕە پارەیەک لە «sinking fund»ـەکەوە خەرج ناکرێت.',
         "If the audit ledger is not approved by the risk officer by 27/04/2028 at 07:50, the holding account will issue no chargeback notice there, and don't worry—no dispute will be processed either. However, if the termination clause is not clearly proven in the meeting, no amount will be disbursed from the sinking fund."),
        ('هەرچەندە لە ٠٨/٠٤/٢٠٢٨ کاژێر ١١:١٥ «cryo chamber»ـەکە لە ناو «UART bus»ـەکەدا پلەی گەرمیی بە -42°C گەیشت، «phase drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «chiller»ـەکە و «limiter»ـەکە دووبارە ڕێکخرانەوە، هیچ «reject tag»ـێک لە «staging bay»ـەکەدا نەمایەوە.',
         'Although on 08/04/2028 at 11:15 the cryo chamber reached -42°C inside the UART bus, its phase drift was still ongoing. After the chiller and the limiter were recalibrated, no reject tag remained in the staging bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٣/٠٥ کاژێر ٢٣:٥٠ «auto transformer»ـەکە لە ناو «AMI meter»ـەکەدا «harmonic distortion»ـەکەی لە ١.٨٪ زیاتر نەبووبێت، تەکنیکارەکە وتی «بە چاوان» کە هیچ «load transfer»ـێک لەوێ جێبەجێ ناکرێت. ئەگەر «flywheel bank»ـەکە تا کۆتایی ڕۆژەکە بارگاوی نەکرێتەوە، هیچ بارگاوییەک لە «busbar bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 23/05 at 23:50, if the auto transformer\'s harmonic distortion in the AMI meter was not more than 1.8%, the technician said "With pleasure" that no load transfer would be implemented there. If the flywheel bank is not recharged by the end of the day, no charge will remain in the busbar bay.'),
    ]

    def test_batch303_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch303_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch304QuotedEnglish(unittest.TestCase):
    """Batch 304: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٤/١٧ کاژێر ٠٢:٠٠ «ingress agent»ـەکە لە ناو «stream buffer»ـەکەدا نیشانی نەدا کە «read latency» لە ١٥٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «eviction»ـێک پێویست نییە و لەوێدا «flow limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٦٦ خولەک «handshake check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «bearer token»ـێک لە «TPM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/04/17 at 02:00, if the ingress agent inside the stream buffer did not show that the read latency had not fallen below 150 milliseconds, then the engineer said "With pleasure" that no eviction was needed and the flow limiter would not stop there. Also, if after 166 minutes the handshake check does not complete successfully, no bearer token will be recorded in the TPM.'),
        ('ئەگەر تا ٠٣/٠٥/٢٠٢٨ کاژێر ٠٨:٠٥ «clearing log»ـەکە لە لایەن «underwriter»ـەکەوە پەسەند نەکرێت، ئەوا «custody account»ـەکە لەوێدا هیچ «refund notice»ـێک دەرناکات و خەم مەخۆ، هیچ «claim»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «exclusion clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «reserve pool»ـەکە خەرج ناکرێت.',
         "If the clearing log is not approved by the underwriter by 03/05/2028 at 08:05, the custody account will issue no refund notice there, and don't worry—no claim will be processed either. However, if the exclusion clause is not clearly proven in the meeting, no amount will be spent from the reserve pool."),
        ('هەرچەندە لە ١٤/٠٤/٢٠٢٨ کاژێر ١١:٣٠ «vacuum chamber»ـەکە لە ناو «RS485 bus»ـەکەدا پلەی گەرمیی بە -43°C گەیشت، «sensor drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «heater»ـەکە و «limiter»ـەکە دووبارە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «dispatch bay»ـەکەدا نەمابوو.',
         'Although on 14/04/2028 at 11:30 the vacuum chamber reached -43°C inside the RS485 bus, its sensor drift was still ongoing. After the heater and the limiter were readjusted, no hold tag had remained in the dispatch bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٩/٠٥ کاژێر ٠٠:٠٥ «step regulator»ـەکە لە ناو «IED meter»ـەکەدا «flicker index»ـەکەی لە ١.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «peak shaving»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «reactor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «breaker bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 29/05 at 00:05, if the step regulator\'s flicker index in the IED meter was not more than 1.4%, then the technician said "With pleasure" that no peak shaving would be implemented there. If, by the end of the day as well, the reactor bank is not recharged, no charge will remain in the breaker bay.'),
    ]

    def test_batch304_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch304_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)



class TestGeminiBatch305QuotedEnglish(unittest.TestCase):
    """Batch 305: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٤/٢٣ کاژێر ٠٢:١٥ «edge router»ـەکە لە ناو «packet buffer»ـەکەدا نیشانی نەدا کە «queue latency» لە ١٥٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «reroute»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٦٨ خولەک «attestation check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «access token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/04/23 at 02:15, if the edge router inside the packet buffer did not show that the queue latency had not fallen below 152 milliseconds, then the engineer said "With pleasure" that no reroute was needed and the rate limiter would not stop there. Also, if after 168 minutes the attestation check does not complete successfully, no access token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٩/٠٥/٢٠٢٨ کاژێر ٠٨:٢٠ «escrow log»ـەکە لە لایەن «compliance auditor»ـەکەوە پەسەند نەکرێت، ئەوا «settlement account»ـەکە لەوێدا هیچ «debit memo»ـێک دەرناکات و خەم مەخۆ، هیچ «dispute»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «contingency fund»ـەکە خەرج ناکرێت.',
         "If the escrow log is not approved by the compliance auditor by 09/05/2028 at 08:20, the settlement account will issue no debit memo there, and don't worry—no dispute will be resolved either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be spent from the contingency fund."),
        ('هەرچەندە لە ٢٠/٠٤/٢٠٢٨ کاژێر ١١:٤٥ «altitude chamber»ـەکە لە ناو «LIN bus»ـەکەدا پلەی گەرمیی بە -44°C گەیشت، «phase drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor»ـەکە و «limiter»ـەکە دووبارە ڕێک خرانەوە، هیچ «quarantine tag»ـێک لە «receiving bay»ـەکەدا نەمابوو.',
         'Although on 20/04/2028 at 11:45 the altitude chamber reached -44°C inside the LIN bus, its phase drift was still ongoing. After the compressor and the limiter were readjusted, no quarantine tag had remained in the receiving bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٤/٠٦ کاژێر ٠٠:٢٠ «line regulator»ـەکە لە ناو «phasor meter»ـەکەدا «voltage swell»ـەکەی لە ١.٣٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «island mode»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «ultracapacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «transformer bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 04/06 at 00:20, if the line regulator\'s voltage swell in the phasor meter was not more than 1.3%, then the technician said "With pleasure" that no island mode would be implemented there. If, by the end of the day as well, the ultracapacitor bank is not recharged, no charge will remain in the transformer bay.'),
    ]

    def test_batch305_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch305_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("acc latency", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)


class TestGeminiBatch306QuotedEnglish(unittest.TestCase):
    """Batch 306: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٤/٢٩ کاژێر ٠٢:٣٠ «gateway node»ـەکە لە ناو «jitter buffer»ـەکەدا نیشانی نەدا کە «buffer latency» لە ١٥٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failover»ـێک پێویست نییە و لەوێدا «flow limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٧٠ خولەک «key ceremony»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «refresh token»ـێک لە «vault»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/04/29 at 02:30, if the gateway node inside the jitter buffer did not show that the buffer latency had not fallen below 154 milliseconds, then the engineer said "With pleasure" that no failover was needed and the flow limiter would not stop there. Also, if after 170 minutes the key ceremony does not complete successfully, no refresh token will be recorded in the vault.'),
        ('ئەگەر تا ١٥/٠٥/٢٠٢٨ کاژێر ٠٨:٣٥ «disbursement log»ـەکە لە لایەن «external auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە لەوێدا هیچ «hold notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «grievance»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «arbitration clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «liquidity reserve»ـەکە خەرج ناکرێت.',
         "If the disbursement log is not approved by the external auditor by 15/05/2028 at 08:35, the clearing account will issue no hold notice there, and don't worry—no grievance will be resolved either. However, if the arbitration clause is not clearly proven in the meeting, no amount will be spent from the liquidity reserve."),
        ('هەرچەندە لە ٢٦/٠٤/٢٠٢٨ کاژێر ١٢:٠٠ «humidity chamber»ـەکە لە ناو «Modbus bus»ـەکەدا پلەی گەرمیی بە -45°C گەیشت، «humidity drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «dehumidifier»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «inspection tag»ـێک لە «shipping bay»ـەکەدا نەمابوو.',
         'Although on 26/04/2028 at 12:00 the humidity chamber reached -45°C inside the Modbus bus, its humidity drift was still ongoing. After the dehumidifier and the limiter were readjusted, no inspection tag had remained in the shipping bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٠/٠٦ کاژێر ٠٠:٣٥ «bus regulator»ـەکە لە ناو «harmonic meter»ـەکەدا «voltage unbalance»ـەکەی لە ١.٢٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «supercapacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «inverter bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 10/06 at 00:35, if the bus regulator\'s voltage unbalance in the harmonic meter was not more than 1.2%, then the technician said "With pleasure" that no load curtailment would be implemented there. If, by the end of the day as well, the supercapacitor bank is not recharged, no charge will remain in the inverter bay.'),
    ]

    def test_batch306_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch306_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)


class TestGeminiBatch307QuotedEnglish(unittest.TestCase):
    """Batch 307: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٥/٠٥ کاژێر ٠٢:٤٥ «mesh proxy»ـەکە لە ناو «ring queue»ـەکەدا نیشانی نەدا کە «tail latency» لە ١٥٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «rollback»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٧٢ خولەک «token rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «lease key»ـێک لە «key store»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/05/05 at 02:45, if the mesh proxy inside the ring queue did not show that the tail latency had not fallen below 156 milliseconds, then the engineer said "With pleasure" that no rollback was needed and the quota limiter would not stop there. Also, if after 172 minutes the token rotation does not complete successfully, no lease key will be recorded in the key store.'),
        ('ئەگەر تا ٢١/٠٥/٢٠٢٨ کاژێر ٠٨:٥٠ «settlement ledger»ـەکە لە لایەن «internal auditor»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە لەوێدا هیچ «freeze notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «contingency reserve»ـەکە خەرج ناکرێت.',
         "If the settlement ledger is not approved by the internal auditor by 21/05/2028 at 08:50, the escrow account will issue no freeze notice there, and don't worry—no objection will be resolved either. However, if the force majeure clause is not clearly proven in the meeting, no amount will be spent from the contingency reserve."),
        ('هەرچەندە لە ٠٢/٠٥/٢٠٢٨ کاژێر ١٢:١٥ «thermal chamber»ـەکە لە ناو «Profibus»ـەکەدا پلەی گەرمیی بە -46°C گەیشت، «zero drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «evaporator»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «quarantine tag»ـێک لە «receiving bay»ـەکەدا نەمابوو.',
         'Although on 02/05/2028 at 12:15 the thermal chamber reached -46°C inside the Profibus, its zero drift was still ongoing. After the evaporator and the limiter were readjusted, no quarantine tag had remained in the receiving bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٦/٠٦ کاژێر ٠٠:٥٠ «voltage regulator»ـەکە لە ناو «phasor meter»ـەکەدا «phase unbalance»ـەکەی لە ١.١٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «flywheel bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 16/06 at 00:50, if the voltage regulator\'s phase unbalance in the phasor meter was not more than 1.1%, then the technician said "With pleasure" that no load shedding would be implemented there. If, by the end of the day as well, the flywheel bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch307_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch307_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)


class TestGeminiBatch308QuotedEnglish(unittest.TestCase):
    """Batch 308: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٥/١١ کاژێر ٠٣:٠٠ «edge proxy»ـەکە لە ناو «frame buffer»ـەکەدا نیشانی نەدا کە «write latency» لە ١٥٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failback»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٧٤ خولەک «cert check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «session ticket»ـێک لە «secret vault»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/05/11 at 03:00, if the edge proxy inside the frame buffer did not show that the write latency had not fallen below 158 milliseconds, then the engineer said "With pleasure" that no failback was needed and the burst limiter would not stop there. Also, if after 174 minutes the cert check does not complete successfully, no session ticket will be recorded in the secret vault.'),
        ('ئەگەر تا ٢٧/٠٥/٢٠٢٨ کاژێر ٠٩:٠٥ «audit log»ـەکە لە لایەن «compliance officer»ـەکەوە پەسەند نەکرێت، ئەوا «trust account»ـەکە لەوێدا هیچ «hold order»ـێک دەرناکات و خەم مەخۆ، هیچ «dispute»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «reserve fund»ـەکە خەرج ناکرێت.',
         "If the audit log is not approved by the compliance officer by 27/05/2028 at 09:05, the trust account will issue no hold order there, and don't worry—no dispute will be resolved either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be spent from the reserve fund."),
        ('هەرچەندە لە ٠٨/٠٥/٢٠٢٨ کاژێر ١٢:٣٠ «cryo chamber»ـەکە لە ناو «EtherCAT»ـەکەدا پلەی گەرمیی بە -47°C گەیشت، «gain drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «condenser»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «reject tag»ـێک لە «loading bay»ـەکەدا نەمابوو.',
         'Although on 08/05/2028 at 12:30 the cryo chamber reached -47°C inside the EtherCAT, its gain drift was still ongoing. After the condenser and the limiter were readjusted, no reject tag had remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٢/٠٦ کاژێر ٠١:٠٥ «tap changer»ـەکە لە ناو «SCADA meter»ـەکەدا «voltage dip»ـەکەی لە ١.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «peak shaving»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 22/06 at 01:05, if the tap changer\'s voltage dip in the SCADA meter was not more than 1.5%, then the technician said "With pleasure" that no peak shaving would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch308_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch308_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)


class TestGeminiBatch309QuotedEnglish(unittest.TestCase):
    """Batch 309: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٥/١٧ کاژێر ٠٣:١٥ «ingress node»ـەکە لە ناو «packet ring»ـەکەدا نیشانی نەدا کە «read latency» لە ١٦٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failover»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٧٦ خولەک «key refresh»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «access token»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/05/17 at 03:15, if the ingress node inside the packet ring did not show that the read latency had not fallen below 160 milliseconds, then the engineer said "With pleasure" that no failover was needed and the rate limiter would not stop there. Also, if after 176 minutes the key refresh does not complete successfully, no access token will be recorded in the HSM.'),
        ('ئەگەر تا ٠٢/٠٦/٢٠٢٨ کاژێر ٠٩:٢٠ «reconciliation ledger»ـەکە لە لایەن «risk auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە لەوێدا هیچ «debit notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «claim»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «warranty clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «stabilization fund»ـەکە خەرج ناکرێت.',
         "If the reconciliation ledger is not approved by the risk auditor by 02/06/2028 at 09:20, the clearing account will issue no debit notice there, and don't worry—no claim will be resolved either. However, if the warranty clause is not clearly proven in the meeting, no amount will be spent from the stabilization fund."),
        ('هەرچەندە لە ١٤/٠٥/٢٠٢٨ کاژێر ١٢:٤٥ «altitude chamber»ـەکە لە ناو «CANopen»ـەکەدا پلەی گەرمیی بە -48°C گەیشت، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «chiller»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «hold label»ـێک لە «dispatch bay»ـەکەدا نەمابوو.',
         'Although on 14/05/2028 at 12:45 the altitude chamber reached -48°C inside the CANopen, its offset drift was still ongoing. After the chiller and the limiter were readjusted, no hold label had remained in the dispatch bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٨/٠٦ کاژێر ٠١:٢٠ «step regulator»ـەکە لە ناو «PMU meter»ـەکەدا «frequency dip»ـەکەی لە ١.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «transformer bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 28/06 at 01:20, if the step regulator\'s frequency dip in the PMU meter was not more than 1.4%, then the technician said "With pleasure" that no load curtailment would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the transformer bay.'),
    ]

    def test_batch309_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch309_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("⟦", out)
            self.assertNotIn("⟧", out)


class TestGeminiBatch310QuotedEnglish(unittest.TestCase):
    """Batch 310: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٥/٢٣ کاژێر ٠٣:٣٠ «egress node»ـەکە لە ناو «ring buffer»ـەکەدا نیشانی نەدا کە «queue latency» لە ١٦٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «retry»ـێک پێویست نییە و لەوێدا «traffic limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٧٨ خولەک «cert renewal»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing key»ـێک لە «KMS»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/05/23 at 03:30, if the egress node inside the ring buffer did not show that the queue latency had not fallen below 162 milliseconds, then the engineer said "With pleasure" that no retry was needed and the traffic limiter would not stop there. Also, if after 178 minutes the cert renewal does not complete successfully, no signing key will be recorded in the KMS.'),
        ('ئەگەر تا ٠٨/٠٦/٢٠٢٨ کاژێر ٠٩:٣٥ «settlement log»ـەکە لە لایەن «external auditor»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە لەوێدا هیچ «credit memo»ـێک دەرناکات و خەم مەخۆ، هیچ «appeal»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «limitation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «liquidity fund»ـەکە خەرج ناکرێت.',
         "If the settlement log is not approved by the external auditor by 08/06/2028 at 09:35, the escrow account will issue no credit memo there, and don't worry—no appeal will be resolved either. However, if the limitation clause is not clearly proven in the meeting, no amount will be spent from the liquidity fund."),
        ('هەرچەندە لە ٢٠/٠٥/٢٠٢٨ کاژێر ١٣:٠٠ «climate chamber»ـەکە لە ناو «BACnet»ـەکەدا پلەی گەرمیی بە -49°C گەیشت، «phase drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «defect tag»ـێک لە «staging bay»ـەکەدا نەمابوو.',
         'Although on 20/05/2028 at 13:00 the climate chamber reached -49°C inside the BACnet, its phase drift was still continuing. After the compressor and the limiter were readjusted, no defect tag remained in the staging bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٤/٠٧ کاژێر ٠١:٣٥ «line regulator»ـەکە لە ناو «IED meter»ـەکەدا «voltage swell»ـەکەی لە ١.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load shifting»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «storage bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «breaker bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 04/07 at 01:35, if the line regulator\'s voltage swell in the IED meter was no more than 1.6%, then the technician said "With pleasure" that no load shifting would be implemented there. If, by the end of the day as well, the storage bank is not recharged, no charge will remain in the breaker bay.'),
    ]

    def test_batch310_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch310_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch311QuotedEnglish(unittest.TestCase):
    """Batch 311: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٥/٢٩ کاژێر ٠٣:٤٥ «relay proxy»ـەکە لە ناو «event buffer»ـەکەدا نیشانی نەدا کە «sync latency» لە ١٦٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «flush»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨٠ خولەک «token check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «auth key»ـێک لە «TPM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/05/29 at 03:45, if the relay proxy inside the event buffer did not show that the sync latency had not fallen below 164 milliseconds, then the engineer said "With pleasure" that no flush was needed and the burst limiter would not stop there. Also, if after 180 minutes the token check does not complete successfully, no auth key will be recorded in the TPM.'),
        ('ئەگەر تا ١٤/٠٦/٢٠٢٨ کاژێر ٠٩:٥٠ «clearing ledger»ـەکە لە لایەن «risk officer»ـەکەوە پەسەند نەکرێت، ئەوا «custody account»ـەکە لەوێدا هیچ «refund memo»ـێک دەرناکات و سەرت مەیەشینە، هیچ «dispute»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «waiver clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «reserve pool»ـەکە خەرج ناکرێت.',
         "If the clearing ledger is not approved by the risk officer by 14/06/2028 at 09:50, the custody account will issue no refund memo there, and don't worry—no dispute will be resolved either. However, if the waiver clause is not clearly proven in the meeting, no amount will be spent from the reserve pool."),
        ('هەرچەندە لە ٢٦/٠٥/٢٠٢٨ کاژێر ١٣:١٥ «vacuum chamber»ـەکە لە ناو «PROFINET»ـەکەدا پلەی گەرمیی بە -50°C گەیشت، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «evaporator»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «inspection bay»ـەکەدا نەمابوو.',
         'Although on 26/05/2028 at 13:15 the vacuum chamber reached -50°C inside the PROFINET, its thermal drift was still continuing. After the evaporator and the limiter were readjusted, no hold tag remained in the inspection bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٠/٠٧ کاژێر ٠١:٥٠ «bus regulator»ـەکە لە ناو «RTU meter»ـەکەدا «harmonic dip»ـەکەی لە ١.٣٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «peak shaving»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «substation bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 10/07 at 01:50, if the bus regulator\'s harmonic dip in the RTU meter was no more than 1.3%, then the technician said "With pleasure" that no peak shaving would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the substation bay.'),
    ]

    def test_batch311_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch311_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch312QuotedEnglish(unittest.TestCase):
    """Batch 312: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٦/٠٤ کاژێر ٠٤:٠٠ «mesh gateway»ـەکە لە ناو «packet queue»ـەکەدا نیشانی نەدا کە «read latency» لە ١٦٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «rollback»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨٢ خولەک «cert check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «session key»ـێک لە «HSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/06/04 at 04:00, if the mesh gateway inside the packet queue did not show that the read latency had not fallen below 166 milliseconds, then the engineer said "With pleasure" that no rollback was needed and the rate limiter would not stop there. Also, if after 182 minutes the cert check does not complete successfully, no session key will be recorded in the HSM.'),
        ('ئەگەر تا ٢٠/٠٦/٢٠٢٨ کاژێر ١٠:٠٥ «escrow ledger»ـەکە لە لایەن «compliance auditor»ـەکەوە پەسەند نەکرێت، ئەوا «trust account»ـەکە لەوێدا هیچ «hold notice»ـێک دەرناکات و خەم مەخۆ، هیچ «claim»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «contingency fund»ـەکە خەرج ناکرێت.',
         "If the escrow ledger is not approved by the compliance auditor by 20/06/2028 at 10:05, the trust account will issue no hold notice there, and don't worry—no claim will be resolved either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be spent from the contingency fund."),
        ('هەرچەندە لە ٠١/٠٦/٢٠٢٨ کاژێر ١٣:٣٠ «cryo chamber»ـەکە لە ناو «DeviceNet»ـەکەدا پلەی گەرمیی بە -51°C گەیشت، «zero drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «condenser»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «reject tag»ـێک لە «receiving bay»ـەکەدا نەمابوو.',
         'Although on 01/06/2028 at 13:30 the cryo chamber reached -51°C inside the DeviceNet, its zero drift was still continuing. After the condenser and the limiter were readjusted, no reject tag remained in the receiving bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٦/٠٧ کاژێر ٠٢:٠٥ «tap regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ١.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load curtailment»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «flywheel bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 16/07 at 02:05, if the tap regulator\'s voltage sag in the PMU meter was no more than 1.7%, then the technician said "With pleasure" that no load curtailment would be implemented there. If, by the end of the day as well, the flywheel bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch312_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch312_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch313QuotedEnglish(unittest.TestCase):
    """Batch 313: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٦/١٠ کاژێر ٠٤:١٥ «edge node»ـەکە لە ناو «frame ring»ـەکەدا نیشانی نەدا کە «tail latency» لە ١٦٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failover»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨٤ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «bearer token»ـێک لە «KMS»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/06/10 at 04:15, if the edge node inside the frame ring did not show that the tail latency had not fallen below 168 milliseconds, then the engineer said "With pleasure" that no failover was needed and the quota limiter would not stop there. Also, if after 184 minutes the key rotation does not complete successfully, no bearer token will be recorded in the KMS.'),
        ('ئەگەر تا ٢٦/٠٦/٢٠٢٨ کاژێر ١٠:٢٠ «settlement log»ـەکە لە لایەن «risk auditor»ـەکەوە پەسەند نەکرێت، ئەوا «clearing account»ـەکە لەوێدا هیچ «freeze notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «objection»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «arbitration clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «liquidity reserve»ـەکە خەرج ناکرێت.',
         "If the settlement log is not approved by the risk auditor by 26/06/2028 at 10:20, the clearing account will issue no freeze notice there, and don't worry—no objection will be resolved either. However, if the arbitration clause is not clearly proven in the meeting, no amount will be spent from the liquidity reserve."),
        ('هەرچەندە لە ٠٧/٠٦/٢٠٢٨ کاژێر ١٣:٤٥ «altitude chamber»ـەکە لە ناو «ControlNet»ـەکەدا پلەی گەرمیی بە -52°C گەیشت، «gain drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «chiller»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «quarantine tag»ـێک لە «shipping bay»ـەکەدا نەمابوو.',
         'Although on 07/06/2028 at 13:45 the altitude chamber reached -52°C inside the ControlNet, its gain drift was still continuing. After the chiller and the limiter were readjusted, no quarantine tag remained in the shipping bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٢/٠٧ کاژێر ٠٢:٢٠ «line regulator»ـەکە لە ناو «SCADA meter»ـەکەدا «phase unbalance»ـەکەی لە ١.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «inverter bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 22/07 at 02:20, if the line regulator\'s phase unbalance in the SCADA meter was no more than 1.8%, then the technician said "With pleasure" that no load shedding would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the inverter bay.'),
    ]

    def test_batch313_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch313_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch314QuotedEnglish(unittest.TestCase):
    """Batch 314: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٦/١٦ کاژێر ٠٤:٣٠ «ingress proxy»ـەکە لە ناو «stream queue»ـەکەدا نیشانی نەدا کە «hop latency» لە ١٧٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «reroute»ـێک پێویست نییە و لەوێدا «throughput limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨٦ خولەک «handshake sync»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «session token»ـێک لە «SGX»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/06/16 at 04:30, if the ingress proxy inside the stream queue did not show that the hop latency had not fallen below 170 milliseconds, then the engineer said "With pleasure" that no reroute was needed and the throughput limiter would not stop there. Also, if after 186 minutes the handshake sync does not complete successfully, no session token will be recorded in the SGX.'),
        ('ئەگەر تا ٠٢/٠٧/٢٠٢٨ کاژێر ١٠:٣٥ «reconciliation log»ـەکە لە لایەن «forensic auditor»ـەکەوە پەسەند نەکرێت، ئەوا «custody vault»ـەکە لەوێدا هیچ «debit order»ـێک دەرناکات و خەم مەخۆ، هیچ «grievance»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «severability clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «indemnity pool»ـەکە خەرج ناکرێت.',
         "If the reconciliation log is not approved by the forensic auditor by 02/07/2028 at 10:35, the custody vault will issue no debit order there, and don't worry—no grievance will be resolved either. However, if the severability clause is not clearly proven in the meeting, no amount will be spent from the indemnity pool."),
        ('هەرچەندە لە ١٣/٠٦/٢٠٢٨ کاژێر ١٤:٠٠ «blast chamber»ـەکە لە ناو «SERCOS»ـەکەدا پلەی گەرمیی بە -53°C گەیشت، «bias drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «heat exchanger»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «release tag»ـێک لە «calibration bay»ـەکەدا نەمابوو.',
         'Although on 13/06/2028 at 14:00 the blast chamber reached -53°C inside the SERCOS, its bias drift was still continuing. After the heat exchanger and the limiter were readjusted, no release tag remained in the calibration bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٨/٠٧ کاژێر ٠٢:٣٥ «phase regulator»ـەکە لە ناو «DNP3 meter»ـەکەدا «harmonic distortion»ـەکەی لە ١.٩٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «demand response»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «inductor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchyard bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 28/07 at 02:35, if the phase regulator\'s harmonic distortion in the DNP3 meter was no more than 1.9%, then the technician said "With pleasure" that no demand response would be implemented there. If, by the end of the day as well, the inductor bank is not recharged, no charge will remain in the switchyard bay.'),
    ]

    def test_batch314_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch314_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch315QuotedEnglish(unittest.TestCase):
    """Batch 315: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٦/٢٢ کاژێر ٠٤:٤٥ «egress gateway»ـەکە لە ناو «message ring»ـەکەدا نیشانی نەدا کە «dispatch latency» لە ١٧٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «backpressure»ـێک پێویست نییە و لەوێدا «concurrency limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٨٨ خولەک «nonce check»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «ephemeral key»ـێک لە «TEE»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/06/22 at 04:45, if the egress gateway inside the message ring did not show that the dispatch latency had not fallen below 172 milliseconds, then the engineer said "With pleasure" that no backpressure was needed and the concurrency limiter would not stop there. Also, if after 188 minutes the nonce check does not complete successfully, no ephemeral key will be recorded in the TEE.'),
        ('ئەگەر تا ٠٨/٠٧/٢٠٢٨ کاژێر ١٠:٥٠ «disbursement ledger»ـەکە لە لایەن «statutory auditor»ـەکەوە پەسەند نەکرێت، ئەوا «fiduciary account»ـەکە لەوێدا هیچ «stop notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «complaint»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «subrogation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «guarantee fund»ـەکە خەرج ناکرێت.',
         "If the disbursement ledger is not approved by the statutory auditor by 08/07/2028 at 10:50, the fiduciary account will issue no stop notice there, and don't worry—no complaint will be resolved either. However, if the subrogation clause is not clearly proven in the meeting, no amount will be spent from the guarantee fund."),
        ('هەرچەندە لە ١٩/٠٦/٢٠٢٨ کاژێر ١٤:١٥ «shock chamber»ـەکە لە ناو «CC-Link»ـەکەدا پلەی گەرمیی بە -54°C گەیشت، «scale drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «radiator»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «lockout tag»ـێک لە «testing bay»ـەکەدا نەمابوو.',
         'Although on 19/06/2028 at 14:15 the shock chamber reached -54°C inside the CC-Link, its scale drift was still continuing. After the radiator and the limiter were readjusted, no lockout tag remained in the testing bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٣/٠٨ کاژێر ٠٢:٥٠ «shunt regulator»ـەکە لە ناو «PQ meter»ـەکەدا «voltage flicker»ـەکەی لە ٢.١٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «reactive support»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «resistor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «busbar bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 03/08 at 02:50, if the shunt regulator\'s voltage flicker in the PQ meter was no more than 2.1%, then the technician said "With pleasure" that no reactive support would be implemented there. If, by the end of the day as well, the resistor bank is not recharged, no charge will remain in the busbar bay.'),
    ]

    def test_batch315_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch315_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch316QuotedEnglish(unittest.TestCase):
    """Batch 316: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٦/٢٨ کاژێر ٠٥:٠٠ «border router»ـەکە لە ناو «socket buffer»ـەکەدا نیشانی نەدا کە «commit latency» لە ١٧٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «fallback»ـێک پێویست نییە و لەوێدا «bandwidth limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٩٠ خولەک «attestation sync»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «master key»ـێک لە «YubiHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/06/28 at 05:00, if the border router inside the socket buffer did not show that the commit latency had not fallen below 174 milliseconds, then the engineer said "With pleasure" that no fallback was needed and the bandwidth limiter would not stop there. Also, if after 190 minutes the attestation sync does not complete successfully, no master key will be recorded in the YubiHSM.'),
        ('ئەگەر تا ١٤/٠٧/٢٠٢٨ کاژێر ١١:٠٥ «treasury ledger»ـەکە لە لایەن «compliance examiner»ـەکەوە پەسەند نەکرێت، ئەوا «nostro account»ـەکە لەوێدا هیچ «lien notice»ـێک دەرناکات و خەم مەخۆ، هیچ «petition»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «novation clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «solvency fund»ـەکە خەرج ناکرێت.',
         "If the treasury ledger is not approved by the compliance examiner by 14/07/2028 at 11:05, the nostro account will issue no lien notice there, and don't worry—no petition will be resolved either. However, if the novation clause is not clearly proven in the meeting, no amount will be spent from the solvency fund."),
        ('هەرچەندە لە ٢٥/٠٦/٢٠٢٨ کاژێر ١٤:٣٠ «salt chamber»ـەکە لە ناو «Interbus»ـەکەدا پلەی گەرمیی بە -55°C گەیشت، «span drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «blower»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «clearance tag»ـێک لە «assembly bay»ـەکەدا نەمابوو.',
         'Although on 25/06/2028 at 14:30 the salt chamber reached -55°C inside the Interbus, its span drift was still continuing. After the blower and the limiter were readjusted, no clearance tag remained in the assembly bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٩/٠٨ کاژێر ٠٣:٠٥ «series regulator»ـەکە لە ناو «AMI meter»ـەکەدا «voltage transient»ـەکەی لە ٢.٢٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «island operation»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «reactor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «relay bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 09/08 at 03:05, if the series regulator\'s voltage transient in the AMI meter was no more than 2.2%, then the technician said "With pleasure" that no island operation would be implemented there. If, by the end of the day as well, the reactor bank is not recharged, no charge will remain in the relay bay.'),
    ]

    def test_batch316_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch316_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch317QuotedEnglish(unittest.TestCase):
    """Batch 317: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٧/٠٤ کاژێر ٠٥:١٥ «core switch»ـەکە لە ناو «ingress queue»ـەکەدا نیشانی نەدا کە «ack latency» لە ١٧٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «throttling»ـێک پێویست نییە و لەوێدا «egress limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٩٢ خولەک «cipher rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «root key»ـێک لە «PKCS11»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/07/04 at 05:15, if the core switch inside the ingress queue did not show that the ack latency had not fallen below 176 milliseconds, then the engineer said "With pleasure" that no throttling was needed and the egress limiter would not stop there. Also, if after 192 minutes the cipher rotation does not complete successfully, no root key will be recorded in the PKCS11.'),
        ('ئەگەر تا ٢٠/٠٧/٢٠٢٨ کاژێر ١١:٢٠ «custody ledger»ـەکە لە لایەن «regulatory auditor»ـەکەوە پەسەند نەکرێت، ئەوا «vostro account»ـەکە لەوێدا هیچ «garnishment notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «protest»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «estoppel clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «redemption fund»ـەکە خەرج ناکرێت.',
         "If the custody ledger is not approved by the regulatory auditor by 20/07/2028 at 11:20, the vostro account will issue no garnishment notice there, and don't worry—no protest will be resolved either. However, if the estoppel clause is not clearly proven in the meeting, no amount will be spent from the redemption fund."),
        ('هەرچەندە لە ٠١/٠٧/٢٠٢٨ کاژێر ١٤:٤٥ «dust chamber»ـەکە لە ناو «Fieldbus»ـەکەدا پلەی گەرمیی بە -56°C گەیشت، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «diffuser»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «condemn tag»ـێک لە «packing bay»ـەکەدا نەمابوو.',
         'Although on 01/07/2028 at 14:45 the dust chamber reached -56°C inside the Fieldbus, its baseline drift was still continuing. After the diffuser and the limiter were readjusted, no condemn tag remained in the packing bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٥/٠٨ کاژێر ٠٣:٢٠ «induction regulator»ـەکە لە ناو «PLC meter»ـەکەدا «voltage notch»ـەکەی لە ٢.٣٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «frequency regulation»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «supercap bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «metering bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 15/08 at 03:20, if the induction regulator\'s voltage notch in the PLC meter was no more than 2.3%, then the technician said "With pleasure" that no frequency regulation would be implemented there. If, by the end of the day as well, the supercap bank is not recharged, no charge will remain in the metering bay.'),
    ]

    def test_batch317_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch317_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch318QuotedEnglish(unittest.TestCase):
    """Batch 318: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٧/١٠ کاژێر ٠٥:٣٠ «spine switch»ـەکە لە ناو «egress buffer»ـەکەدا نیشانی نەدا کە «fetch latency» لە ١٧٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «backoff»ـێک پێویست نییە و لەوێدا «packet limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٩٤ خولەک «seed rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «wrapping key»ـێک لە «CloudHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/07/10 at 05:30, if the spine switch inside the egress buffer did not show that the fetch latency had not fallen below 178 milliseconds, then the engineer said "With pleasure" that no backoff was needed and the packet limiter would not stop there. Also, if after 194 minutes the seed rotation does not complete successfully, no wrapping key will be recorded in the CloudHSM.'),
        ('ئەگەر تا ٢٦/٠٧/٢٠٢٨ کاژێر ١١:٣٥ «collateral ledger»ـەکە لە لایەن «forensic examiner»ـەکەوە پەسەند نەکرێت، ئەوا «margin account»ـەکە لەوێدا هیچ «levy notice»ـێک دەرناکات و خەم مەخۆ، هیچ «rebuttal»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «forfeiture clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «sinking fund»ـەکە خەرج ناکرێت.',
         "If the collateral ledger is not approved by the forensic examiner by 26/07/2028 at 11:35, the margin account will issue no levy notice there, and don't worry—no rebuttal will be resolved either. However, if the forfeiture clause is not clearly proven in the meeting, no amount will be spent from the sinking fund."),
        ('هەرچەندە لە ٠٧/٠٧/٢٠٢٨ کاژێر ١٥:٠٠ «mist chamber»ـەکە لە ناو «LonWorks»ـەکەدا پلەی گەرمیی بە -57°C گەیشت، «linearity drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «damper»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «scrap tag»ـێک لە «sorting bay»ـەکەدا نەمابوو.',
         'Although on 07/07/2028 at 15:00 the mist chamber reached -57°C inside the LonWorks, its linearity drift was still continuing. After the damper and the limiter were readjusted, no scrap tag remained in the sorting bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢١/٠٨ کاژێر ٠٣:٣٥ «boost regulator»ـەکە لە ناو «AVR meter»ـەکەدا «current ripple»ـەکەی لە ٢.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «black start»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «cell bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «cable bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 21/08 at 03:35, if the boost regulator\'s current ripple in the AVR meter was no more than 2.4%, then the technician said "With pleasure" that no black start would be implemented there. If, by the end of the day as well, the cell bank is not recharged, no charge will remain in the cable bay.'),
    ]

    def test_batch318_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch318_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch319QuotedEnglish(unittest.TestCase):
    """Batch 319: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٧/١٦ کاژێر ٠٥:٤٥ «leaf switch»ـەکە لە ناو «replay buffer»ـەکەدا نیشانی نەدا کە «lookup latency» لە ١٨٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «reconnect»ـێک پێویست نییە و لەوێدا «ingress limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٩٦ خولەک «lease renewal»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «derived key»ـێک لە «SoftHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/07/16 at 05:45, if the leaf switch inside the replay buffer did not show that the lookup latency had not fallen below 180 milliseconds, then the engineer said "With pleasure" that no reconnect was needed and the ingress limiter would not stop there. Also, if after 196 minutes the lease renewal does not complete successfully, no derived key will be recorded in the SoftHSM.'),
        ('ئەگەر تا ٠١/٠٨/٢٠٢٨ کاژێر ١١:٥٠ «remittance ledger»ـەکە لە لایەن «internal examiner»ـەکەوە پەسەند نەکرێت، ئەوا «suspense account»ـەکە لەوێدا هیچ «recall notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «counterclaim»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «clawback clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «settlement fund»ـەکە خەرج ناکرێت.',
         "If the remittance ledger is not approved by the internal examiner by 01/08/2028 at 11:50, the suspense account will issue no recall notice there, and don't worry—no counterclaim will be resolved either. However, if the clawback clause is not clearly proven in the meeting, no amount will be spent from the settlement fund."),
        ('هەرچەندە لە ١٣/٠٧/٢٠٢٨ کاژێر ١٥:١٥ «humidity chamber»ـەکە لە ناو «ModbusRTU»ـەکەدا پلەی گەرمیی بە -58°C گەیشت، «slope drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «manifold»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «rework tag»ـێک لە «repair bay»ـەکەدا نەمابوو.',
         'Although on 13/07/2028 at 15:15 the humidity chamber reached -58°C inside the ModbusRTU, its slope drift was still continuing. After the manifold and the limiter were readjusted, no rework tag remained in the repair bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٧/٠٨ کاژێر ٠٣:٥٠ «buck regulator»ـەکە لە ناو «VFD meter»ـەکەدا «inrush surge»ـەکەی لە ٢.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «grid forming»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «filter bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «rectifier bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 27/08 at 03:50, if the buck regulator\'s inrush surge in the VFD meter was no more than 2.5%, then the technician said "With pleasure" that no grid forming would be implemented there. If, by the end of the day as well, the filter bank is not recharged, no charge will remain in the rectifier bay.'),
    ]

    def test_batch319_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch319_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch320QuotedEnglish(unittest.TestCase):
    """Batch 320: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٧/٢٢ کاژێر ٠٦:٠٠ «access router»ـەکە لە ناو «jitter buffer»ـەکەدا نیشانی نەدا کە «write latency» لە ١٨٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «resync»ـێک پێویست نییە و لەوێدا «flow limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ١٩٨ خولەک «session refresh»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «transport key»ـێک لە «KeyVault»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/07/22 at 06:00, if the access router inside the jitter buffer did not show that the write latency had not fallen below 182 milliseconds, then the engineer said "With pleasure" that no resync was needed and the flow limiter would not stop there. Also, if after 198 minutes the session refresh does not complete successfully, no transport key will be recorded in the KeyVault.'),
        ('ئەگەر تا ٠٧/٠٨/٢٠٢٨ کاژێر ١٢:٠٥ «audit ledger»ـەکە لە لایەن «independent auditor»ـەکەوە پەسەند نەکرێت، ئەوا «reserve account»ـەکە لەوێدا هیچ «default notice»ـێک دەرناکات و خەم مەخۆ، هیچ «challenge»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «recourse clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «buffer fund»ـەکە خەرج ناکرێت.',
         "If the audit ledger is not approved by the independent auditor by 07/08/2028 at 12:05, the reserve account will issue no default notice there, and don't worry—no challenge will be resolved either. However, if the recourse clause is not clearly proven in the meeting, no amount will be spent from the buffer fund."),
        ('هەرچەندە لە ١٩/٠٧/٢٠٢٨ کاژێر ١٥:٣٠ «freeze chamber»ـەکە لە ناو «EtherCAT»ـەکەدا پلەی گەرمیی بە -59°C گەیشت، «sensor drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «cryocooler»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «hazard tag»ـێک لە «loading bay»ـەکەدا نەمابوو.',
         'Although on 19/07/2028 at 15:30 the freeze chamber reached -59°C inside the EtherCAT, its sensor drift was still continuing. After the cryocooler and the limiter were readjusted, no hazard tag remained in the loading bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٢/٠٩ کاژێر ٠٤:٠٥ «servo regulator»ـەکە لە ناو «BMS meter»ـەکەدا «voltage spike»ـەکەی لە ٢.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load balancing»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «ultracap bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «converter bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 02/09 at 04:05, if the servo regulator\'s voltage spike in the BMS meter was no more than 2.6%, then the technician said "With pleasure" that no load balancing would be implemented there. If, by the end of the day as well, the ultracap bank is not recharged, no charge will remain in the converter bay.'),
    ]

    def test_batch320_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch320_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch321QuotedEnglish(unittest.TestCase):
    """Batch 321: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٧/٢٨ کاژێر ٠٦:١٥ «transit router»ـەکە لە ناو «dispatch queue»ـەکەدا نیشانی نەدا کە «probe latency» لە ١٨٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «retransmit»ـێک پێویست نییە و لەوێدا «connection limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠٠ خولەک «ticket renewal»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «sealing key»ـێک لە «LunaHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/07/28 at 06:15, if the transit router inside the dispatch queue did not show that the probe latency had not fallen below 184 milliseconds, then the engineer said "With pleasure" that no retransmit was needed and the connection limiter would not stop there. Also, if after 200 minutes the ticket renewal does not complete successfully, no sealing key will be recorded in the LunaHSM.'),
        ('ئەگەر تا ١٣/٠٨/٢٠٢٨ کاژێر ١٢:٢٠ «payout ledger»ـەکە لە لایەن «treasury auditor»ـەکەوە پەسەند نەکرێت، ئەوا «omnibus account»ـەکە لەوێدا هیچ «setoff notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «discrepancy»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «acceleration clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «stabilization fund»ـەکە خەرج ناکرێت.',
         "If the payout ledger is not approved by the treasury auditor by 13/08/2028 at 12:20, the omnibus account will issue no setoff notice there, and don't worry—no discrepancy will be resolved either. However, if the acceleration clause is not clearly proven in the meeting, no amount will be spent from the stabilization fund."),
        ('هەرچەندە لە ٢٥/٠٧/٢٠٢٨ کاژێر ١٥:٤٥ «ozone chamber»ـەکە لە ناو «CANopen»ـەکەدا پلەی گەرمیی بە -60°C گەیشت، «offset drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «impeller»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «fault tag»ـێک لە «service bay»ـەکەدا نەمابوو.',
         'Although on 25/07/2028 at 15:45 the ozone chamber reached -60°C inside the CANopen, its offset drift was still continuing. After the impeller and the limiter were readjusted, no fault tag remained in the service bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٨/٠٩ کاژێر ٠٤:٢٠ «step regulator»ـەکە لە ناو «EMS meter»ـەکەدا «frequency dip»ـەکەی لە ٢.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load transfer»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «backup bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «transformer bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 08/09 at 04:20, if the step regulator\'s frequency dip in the EMS meter was not more than 2.7%, then the technician said "With pleasure" that no load transfer would be implemented there. If, by the end of the day as well, the backup bank is not recharged, no charge will remain in the transformer bay.'),
    ]

    def test_batch321_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch321_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch322QuotedEnglish(unittest.TestCase):
    """Batch 322: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٨/٠٣ کاژێر ٠٦:٣٠ «peering gateway»ـەکە لە ناو «receive ring»ـەکەدا نیشانی نەدا کە «queue latency» لە ١٨٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failback»ـێک پێویست نییە و لەوێدا «session limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠٢ خولەک «cert renewal»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing key»ـێک لە «TrustZone»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/08/03 at 06:30, if the peering gateway inside the receive ring did not show that the queue latency had not fallen below 186 milliseconds, then the engineer said "With pleasure" that no failback was needed and the session limiter would not stop there. Also, if after 202 minutes the cert renewal does not complete successfully, no signing key will be recorded in the TrustZone.'),
        ('ئەگەر تا ١٩/٠٨/٢٠٢٨ کاژێر ١٢:٣٥ «accrual ledger»ـەکە لە لایەن «credit examiner»ـەکەوە پەسەند نەکرێت، ئەوا «sweep account»ـەکە لەوێدا هیچ «demand notice»ـێک دەرناکات و خەم مەخۆ، هیچ «appeal»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «prepayment clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «redress fund»ـەکە خەرج ناکرێت.',
         "If the accrual ledger is not approved by the credit examiner by 19/08/2028 at 12:35, the sweep account will issue no demand notice there, and don't worry—no appeal will be resolved either. However, if the prepayment clause is not clearly proven in the meeting, no amount will be spent from the redress fund."),
        ('هەرچەندە لە ٣١/٠٧/٢٠٢٨ کاژێر ١٦:٠٠ «thermal chamber»ـەکە لە ناو «BACnet»ـەکەدا پلەی گەرمیی بە -61°C گەیشت، «signal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «compressor»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «defect tag»ـێک لە «staging bay»ـەکەدا نەمابوو.',
         'Although on 31/07/2028 at 16:00 the thermal chamber reached -61°C inside the BACnet, its signal drift was still continuing. After the compressor and the limiter were readjusted, no defect tag remained in the staging bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٤/٠٩ کاژێر ٠٤:٣٥ «linear regulator»ـەکە لە ناو «IED meter»ـەکەدا «voltage swell»ـەکەی لە ٢.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «active damping»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «storage bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «breaker bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 14/09 at 04:35, if the linear regulator\'s voltage swell in the IED meter was no more than 2.8%, then the technician said "With pleasure" that no active damping would be implemented there. If, by the end of the day as well, the storage bank is not recharged, no charge will remain in the breaker bay.'),
    ]

    def test_batch322_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch322_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch323QuotedEnglish(unittest.TestCase):
    """Batch 323: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٨/٠٩ کاژێر ٠٦:٤٥ «fabric switch»ـەکە لە ناو «transmit ring»ـەکەدا نیشانی نەدا کە «sync latency» لە ١٨٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «rebalance»ـێک پێویست نییە و لەوێدا «burst limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠٤ خولەک «epoch rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «audit key»ـێک لە «NitroEnclave»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/08/09 at 06:45, if the fabric switch inside the transmit ring did not show that the sync latency had not fallen below 188 milliseconds, then the engineer said "With pleasure" that no rebalance was needed and the burst limiter would not stop there. Also, if after 204 minutes the epoch rotation does not complete successfully, no audit key will be recorded in the NitroEnclave.'),
        ('ئەگەر تا ٢٥/٠٨/٢٠٢٨ کاژێر ١٢:٥٠ «receivable ledger»ـەکە لە لایەن «external examiner»ـەکەوە پەسەند نەکرێت، ئەوا «segregated account»ـەکە لەوێدا هیچ «cure notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «motion»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «exculpatory clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «remediation fund»ـەکە خەرج ناکرێت.',
         "If the receivable ledger is not approved by the external examiner by 25/08/2028 at 12:50, the segregated account will issue no cure notice there, and don't worry—no motion will be resolved either. However, if the exculpatory clause is not clearly proven in the meeting, no amount will be spent from the remediation fund."),
        ('هەرچەندە لە ٠٦/٠٨/٢٠٢٨ کاژێر ١٦:١٥ «vacuum chamber»ـەکە لە ناو «ProfibusDP»ـەکەدا پلەی گەرمیی بە -62°C گەیشت، «clock drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «evaporator»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «inspection tag»ـێک لە «dispatch bay»ـەکەدا نەمابوو.',
         'Although on 06/08/2028 at 16:15 the vacuum chamber reached -62°C inside the ProfibusDP, its clock drift was still continuing. After the evaporator and the limiter were readjusted, no inspection tag remained in the dispatch bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٠/٠٩ کاژێر ٠٤:٥٠ «switching regulator»ـەکە لە ناو «RTU meter»ـەکەدا «current imbalance»ـەکەی لە ٢.٩٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «peak shaving»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «accumulator bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «isolator bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 20/09 at 04:50, if the switching regulator\'s current imbalance in the RTU meter was no more than 2.9%, then the technician said "With pleasure" that no peak shaving would be implemented there. If, by the end of the day as well, the accumulator bank is not recharged, no charge will remain in the isolator bay.'),
    ]

    def test_batch323_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch323_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch324QuotedEnglish(unittest.TestCase):
    """Batch 324: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٨/١٥ کاژێر ٠٧:٠٠ «mesh router»ـەکە لە ناو «packet queue»ـەکەدا نیشانی نەدا کە «read latency» لە ١٩٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «rebind»ـێک پێویست نییە و لەوێدا «request limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠٦ خولەک «token refresh»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «recovery key»ـێک لە «SecureEnclave»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/08/15 at 07:00, if the mesh router inside the packet queue did not show that the read latency had not fallen below 190 milliseconds, then the engineer said "With pleasure" that no rebind was needed and the request limiter would not stop there. Also, if after 206 minutes the token refresh does not complete successfully, no recovery key will be recorded in the SecureEnclave.'),
        ('ئەگەر تا ٣١/٠٨/٢٠٢٨ کاژێر ١٣:٠٥ «payable ledger»ـەکە لە لایەن «claims auditor»ـەکەوە پەسەند نەکرێت، ئەوا «escrow account»ـەکە لەوێدا هیچ «hold notice»ـێک دەرناکات و خەم مەخۆ، هیچ «dispute»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «waiver clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «contingency fund»ـەکە خەرج ناکرێت.',
         "If the payable ledger is not approved by the claims auditor by 31/08/2028 at 13:05, the escrow account will issue no hold notice there, and don't worry—no dispute will be resolved either. However, if the waiver clause is not clearly proven in the meeting, no amount will be spent from the contingency fund."),
        ('هەرچەندە لە ١٢/٠٨/٢٠٢٨ کاژێر ١٦:٣٠ «cryo chamber»ـەکە لە ناو «DeviceNet»ـەکەدا پلەی گەرمیی بە -63°C گەیشت، «zero drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «condenser»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «reject tag»ـێک لە «receiving bay»ـەکەدا نەمابوو.',
         'Although on 12/08/2028 at 16:30 the cryo chamber reached -63°C inside the DeviceNet, its zero drift was still continuing. After the condenser and the limiter were readjusted, no reject tag remained in the receiving bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٦/٠٩ کاژێر ٠٥:٠٥ «tap regulator»ـەکە لە ناو «PMU meter»ـەکەدا «voltage sag»ـەکەی لە ٣.١٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «soft start»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «battery bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «feeder bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 26/09 at 05:05, if the tap regulator\'s voltage sag in the PMU meter was no more than 3.1%, then the technician said "With pleasure" that no soft start would be implemented there. If, by the end of the day as well, the battery bank is not recharged, no charge will remain in the feeder bay.'),
    ]

    def test_batch324_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch324_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch325QuotedEnglish(unittest.TestCase):
    """Batch 325: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٨/٢١ کاژێر ٠٧:١٥ «edge gateway»ـەکە لە ناو «frame buffer»ـەکەدا نیشانی نەدا کە «flush latency» لە ١٩٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «rollback»ـێک پێویست نییە و لەوێدا «quota limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٠٨ خولەک «grant renewal»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «escrow key»ـێک لە «IntelSGX»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/08/21 at 07:15, if the edge gateway inside the frame buffer did not show that the flush latency had not fallen below 192 milliseconds, then the engineer said "With pleasure" that no rollback was needed and the quota limiter would not stop there. Also, if after 208 minutes the grant renewal does not complete successfully, no escrow key will be recorded in the IntelSGX.'),
        ('ئەگەر تا ٠٦/٠٩/٢٠٢٨ کاژێر ١٣:٢٠ «clearing ledger»ـەکە لە لایەن «risk auditor»ـەکەوە پەسەند نەکرێت، ئەوا «custodial account»ـەکە لەوێدا هیچ «breach notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «grievance»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «liquidity fund»ـەکە خەرج ناکرێت.',
         "If the clearing ledger is not approved by the risk auditor by 06/09/2028 at 13:20, the custodial account will issue no breach notice there, and don't worry—no grievance will be resolved either. However, if the indemnity clause is not clearly proven in the meeting, no amount will be spent from the liquidity fund."),
        ('هەرچەندە لە ١٨/٠٨/٢٠٢٨ کاژێر ١٦:٤٥ «altitude chamber»ـەکە لە ناو «ControlNet»ـەکەدا پلەی گەرمیی بە -64°C گەیشت، «gain drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «chiller»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «quarantine tag»ـێک لە «calibration bay»ـەکەدا نەمابوو.',
         'Although on 18/08/2028 at 16:45 the altitude chamber reached -64°C inside the ControlNet, its gain drift was still continuing. After the chiller and the limiter were readjusted, no quarantine tag remained in the calibration bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٢/١٠ کاژێر ٠٥:٢٠ «thyristor regulator»ـەکە لە ناو «SCADA meter»ـەکەدا «harmonic distortion»ـەکەی لە ٣.٢٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «droop control»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «capacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «switchgear bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 02/10 at 05:20, if the thyristor regulator\'s harmonic distortion in the SCADA meter was no more than 3.2%, then the technician said "With pleasure" that no droop control would be implemented there. If, by the end of the day as well, the capacitor bank is not recharged, no charge will remain in the switchgear bay.'),
    ]

    def test_batch325_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch325_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch326QuotedEnglish(unittest.TestCase):
    """Batch 326: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٨/٢٧ کاژێر ٠٧:٣٠ «relay gateway»ـەکە لە ناو «outbound queue»ـەکەدا نیشانی نەدا کە «handshake latency» لە ١٩٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «failover»ـێک پێویست نییە و لەوێدا «thread limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢١٠ خولەک «credential sync»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «session key»ـێک لە «ThalesHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/08/27 at 07:30, if the relay gateway inside the outbound queue did not show that the handshake latency had not fallen below 194 milliseconds, then the engineer said "With pleasure" that no failover was needed and the thread limiter would not stop there. Also, if after 210 minutes the credential sync does not complete successfully, no session key will be recorded in the ThalesHSM.'),
        ('ئەگەر تا ١٢/٠٩/٢٠٢٨ کاژێر ١٣:٣٥ «settlement ledger»ـەکە لە لایەن «tax auditor»ـەکەوە پەسەند نەکرێت، ئەوا «trust account»ـەکە لەوێدا هیچ «freeze notice»ـێک دەرناکات و خەم مەخۆ، هیچ «objection»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «severability clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «compensation fund»ـەکە خەرج ناکرێت.',
         "If the settlement ledger is not approved by the tax auditor by 12/09/2028 at 13:35, the trust account will issue no freeze notice there, and don't worry—no objection will be resolved either. However, if the severability clause is not clearly proven in the meeting, no amount will be spent from the compensation fund."),
        ('هەرچەندە لە ٢٤/٠٨/٢٠٢٨ کاژێر ١٧:٠٠ «blast chamber»ـەکە لە ناو «Profinet»ـەکەدا پلەی گەرمیی بە -65°C گەیشت، «phase drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «actuator»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «caution tag»ـێک لە «shipping bay»ـەکەدا نەمابوو.',
         'Although on 24/08/2028 at 17:00 the blast chamber reached -65°C inside the Profinet, its phase drift was still continuing. After the actuator and the limiter were readjusted, no caution tag remained in the shipping bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٨/١٠ کاژێر ٠٥:٣٥ «resonant regulator»ـەکە لە ناو «kWh meter»ـەکەدا «ground fault»ـەکەی لە ٣.٣٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «load shedding»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «inductor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «inverter bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 08/10 at 05:35, if the resonant regulator\'s ground fault in the kWh meter was no more than 3.3%, then the technician said "With pleasure" that no load shedding would be implemented there. If, by the end of the day as well, the inductor bank is not recharged, no charge will remain in the inverter bay.'),
    ]

    def test_batch326_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch326_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch327QuotedEnglish(unittest.TestCase):
    """Batch 327: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٩/٠٢ کاژێر ٠٧:٤٥ «trunk router»ـەکە لە ناو «priority queue»ـەکەدا نیشانی نەدا کە «polling latency» لە ١٩٦ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «reroute»ـێک پێویست نییە و لەوێدا «rate limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢١٢ خولەک «nonce rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «ephemeral key»ـێک لە «UtimacoHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/09/02 at 07:45, if the trunk router inside the priority queue did not show that the polling latency had not fallen below 196 milliseconds, then the engineer said "With pleasure" that no reroute was needed and the rate limiter would not stop there. Also, if after 212 minutes the nonce rotation does not complete successfully, no ephemeral key will be recorded in the UtimacoHSM.'),
        ('ئەگەر تا ١٨/٠٩/٢٠٢٨ کاژێر ١٣:٥٠ «disbursement ledger»ـەکە لە لایەن «statutory auditor»ـەکەوە پەسەند نەکرێت، ئەوا «fiduciary account»ـەکە لەوێدا هیچ «attachment notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «complaint»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «subordination clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «guaranty fund»ـەکە خەرج ناکرێت.',
         "If the disbursement ledger is not approved by the statutory auditor by 18/09/2028 at 13:50, the fiduciary account will issue no attachment notice there, and don't worry—no complaint will be resolved either. However, if the subordination clause is not clearly proven in the meeting, no amount will be spent from the guaranty fund."),
        ('هەرچەندە لە ٣٠/٠٨/٢٠٢٨ کاژێر ١٧:١٥ «shock chamber»ـەکە لە ناو «ModbusTCP»ـەکەدا پلەی گەرمیی بە -66°C گەیشت، «bias drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «solenoid»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «lockout tag»ـێک لە «testing bay»ـەکەدا نەمابوو.',
         'Although on 30/08/2028 at 17:15 the shock chamber reached -66°C inside the ModbusTCP, its bias drift was still continuing. After the solenoid and the limiter were readjusted, no lockout tag remained in the testing bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ١٤/١٠ کاژێر ٠٥:٥٠ «shunt regulator»ـەکە لە ناو «UPS meter»ـەکەدا «voltage flicker»ـەکەی لە ٣.٤٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «reactive support»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «resistor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «busbar bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 14/10 at 05:50, if the shunt regulator\'s voltage flicker in the UPS meter was no more than 3.4%, then the technician said "With pleasure" that no reactive support would be implemented there. If, by the end of the day as well, the resistor bank is not recharged, no charge will remain in the busbar bay.'),
    ]

    def test_batch327_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch327_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch328QuotedEnglish(unittest.TestCase):
    """Batch 328: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٩/٠٨ کاژێر ٠٨:٠٠ «border router»ـەکە لە ناو «staging buffer»ـەکەدا نیشانی نەدا کە «commit latency» لە ١٩٨ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «requeue»ـێک پێویست نییە و لەوێدا «bandwidth limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢١٤ خولەک «salt rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «master key»ـێک لە «YubiHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/09/08 at 08:00, if the border router inside the staging buffer did not show that the commit latency had not fallen below 198 milliseconds, then the engineer said "With pleasure" that no requeue was needed and the bandwidth limiter would not stop there. Also, if after 214 minutes the salt rotation does not complete successfully, no master key will be recorded in the YubiHSM.'),
        ('ئەگەر تا ٢٤/٠٩/٢٠٢٨ کاژێر ١٤:٠٥ «reconciliation ledger»ـەکە لە لایەن «compliance auditor»ـەکەوە پەسەند نەکرێت، ئەوا «nostro account»ـەکە لەوێدا هیچ «lien notice»ـێک دەرناکات و خەم مەخۆ، هیچ «petition»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «arbitration clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «mitigation fund»ـەکە خەرج ناکرێت.',
         "If the reconciliation ledger is not approved by the compliance auditor by 24/09/2028 at 14:05, the nostro account will issue no lien notice there, and don't worry—no petition will be resolved either. However, if the arbitration clause is not clearly proven in the meeting, no amount will be spent from the mitigation fund."),
        ('هەرچەندە لە ٠٥/٠٩/٢٠٢٨ کاژێر ١٧:٣٠ «frost chamber»ـەکە لە ناو «EtherNetIP»ـەکەدا پلەی گەرمیی بە -67°C گەیشت، «thermal drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «blower»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «warning tag»ـێک لە «assembly bay»ـەکەدا نەمابوو.',
         'Although on 05/09/2028 at 17:30 the frost chamber reached -67°C inside the EtherNetIP, its thermal drift was still continuing. After the blower and the limiter were readjusted, no warning tag remained in the assembly bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٠/١٠ کاژێر ٠٦:٠٥ «series regulator»ـەکە لە ناو «kVAR meter»ـەکەدا «voltage drop»ـەکەی لە ٣.٥٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «var compensation»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «lithium bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «generator bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 20/10 at 06:05, if the series regulator\'s voltage drop in the kVAR meter was no more than 3.5%, then the technician said "With pleasure" that no var compensation would be implemented there. If, by the end of the day as well, the lithium bank is not recharged, no charge will remain in the generator bay.'),
    ]

    def test_batch328_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch328_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch329QuotedEnglish(unittest.TestCase):
    """Batch 329: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٩/١٤ کاژێر ٠٨:١٥ «core switch»ـەکە لە ناو «ingress queue»ـەکەدا نیشانی نەدا کە «decode latency» لە ٢٠٠ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «fallback»ـێک پێویست نییە و لەوێدا «traffic limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢١٦ خولەک «policy refresh»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «attestation key»ـێک لە «VaultHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/09/14 at 08:15, if the core switch inside the ingress queue did not indicate that the decode latency had not fallen below 200 milliseconds, then the engineer said "With pleasure" that no fallback was needed and the traffic limiter there would not stop. Also, if after 216 minutes the policy refresh does not complete successfully, then no attestation key will be recorded in the VaultHSM.'),
        ('ئەگەر تا ٣٠/٠٩/٢٠٢٨ کاژێر ١٤:٢٠ «custody ledger»ـەکە لە لایەن «regulatory examiner»ـەکەوە پەسەند نەکرێت، ئەوا «vostro account»ـەکە لەوێدا هیچ «garnishment notice»ـێک دەرناکات و سەرت مەیەشینە، هیچ «protest»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «netting clause»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «restitution fund»ـەکە خەرج ناکرێت.',
         "If the custody ledger is not approved by the regulatory examiner by 30/09/2028 at 14:20, the vostro account there will issue no garnishment notice and don't worry, no protest will be resolved either. But if the netting clause is not clearly proven at the meeting, then no amount will be spent from the restitution fund."),
        ('هەرچەندە لە ١١/٠٩/٢٠٢٨ کاژێر ١٧:٤٥ «salt chamber»ـەکە لە ناو «FlexRay»ـەکەدا پلەی گەرمیی بە -68°C گەیشت، «span drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «diffuser»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «hold tag»ـێک لە «maintenance bay»ـەکەدا نەمابوو.',
         'Although on 11/09/2028 at 17:45 the salt chamber reached -68°C inside the FlexRay, its span drift was still continuing. After the diffuser and the limiter were readjusted, no hold tag remained in the maintenance bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٢٦/١٠ کاژێر ٠٦:٢٠ «induction regulator»ـەکە لە ناو «AMR meter»ـەکەدا «phase shift»ـەکەی لە ٣.٦٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «island mode»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «flywheel bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «relay bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 26/10 at 06:20, if the induction regulator\'s phase shift in the AMR meter was not more than 3.6%, then the technician said "With pleasure" that no island mode would be implemented there. If by the end of the day as well the flywheel bank is not recharged, then no charge will remain in the relay bay.'),
    ]

    def test_batch329_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch329_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch330QuotedEnglish(unittest.TestCase):
    """Batch 330: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٩/٢٠ کاژێر ٠٨:٣٠ «spine switch»ـەکە لە ناو «egress buffer»ـەکەدا نیشانی نەدا کە «encode latency» لە ٢٠٢ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «reattach»ـێک پێویست نییە و لەوێدا «packet limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢١٨ خولەک «key rotation»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «wrapping key»ـێک لە «CloudHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/09/20 at 08:30, if the spine switch inside the egress buffer did not indicate that the encode latency had not fallen below 202 milliseconds, then the engineer said "With pleasure" that no reattach was needed and the packet limiter there would not stop. Also, if after 218 minutes the key rotation does not complete successfully, then no wrapping key will be recorded in the CloudHSM.'),
        ('ئەگەر تا ٠٦/١٠/٢٠٢٨ کاژێر ١٤:٣٥ «escrow ledger»ـەکە لە لایەن «forensic auditor»ـەکەوە پەسەند نەکرێت، ئەوا «correspondent account»ـەکە لەوێدا هیچ «attachment order»ـێک دەرناکات و خەم مەخۆ، هیچ «objection»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «indemnity cap»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «settlement fund»ـەکە خەرج ناکرێت.',
         "If the escrow ledger is not approved by the forensic auditor by 06/10/2028 at 14:35, the correspondent account there will issue no attachment order and don't worry, no objection will be resolved either. However, if the indemnity cap is not clearly proven at the meeting, then no amount will be spent from the settlement fund."),
        ('هەرچەندە لە ١٧/٠٩/٢٠٢٨ کاژێر ١٨:٠٠ «dust chamber»ـەکە لە ناو «LINbus»ـەکەدا پلەی گەرمیی بە -69°C گەیشت، «baseline drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «heat exchanger»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «service tag»ـێک لە «inspection bay»ـەکەدا نەمابوو.',
         'Although on 17/09/2028 at 18:00 the dust chamber reached -69°C inside the LINbus, its baseline drift was still continuing. After the heat exchanger and the limiter were readjusted, no service tag remained in the inspection bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠١/١١ کاژێر ٠٦:٣٥ «ferroresonant regulator»ـەکە لە ناو «AMI meter»ـەکەدا «current ripple»ـەکەی لە ٣.٧٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «demand response»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «supercapacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «converter bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 01/11 at 06:35, if the ferroresonant regulator\'s current ripple in the AMI meter was not more than 3.7%, then the technician said "With pleasure" that no demand response would be implemented there. If by the end of the day as well the supercapacitor bank is not recharged, then no charge will remain in the converter bay.'),
    ]

    def test_batch330_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch330_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeminiBatch331QuotedEnglish(unittest.TestCase):
    """Batch 331: source-faithful fix, 0 correction false positives."""

    TEXTS = [
        ('لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/٠٩/٢٦ کاژێر ٠٨:٤٥ «leaf switch»ـەکە لە ناو «replay buffer»ـەکەدا نیشانی نەدا کە «render latency» لە ٢٠٤ میلیچرکە کەمتر نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی هیچ «resync»ـێک پێویست نییە و لەوێدا «session limiter»ـەکە ناوەستێت. هەروەها ئەگەر دوای ٢٢٠ خولەک «token refresh»ـەکە بە سەرکەوتوویی تەواو نەبێت، ئەوا هیچ «signing key»ـێک لە «SoftHSM»ـەکەدا تۆمار ناکرێت.',
         'From now on, check that on 2028/09/26 at 08:45, if the leaf switch inside the replay buffer did not show that the render latency had not fallen below 204 milliseconds, then the engineer said "With pleasure" that no resync was needed and the session limiter would not stop there. Also, if after 220 minutes the token refresh does not complete successfully, then no signing key will be recorded in the SoftHSM.'),
        ('ئەگەر تا ١٢/١٠/٢٠٢٨ کاژێر ١٤:٥٠ «general ledger»ـەکە لە لایەن «internal auditor»ـەکەوە پەسەند نەکرێت، ئەوا «client account»ـەکە لەوێدا هیچ «payment order»ـێک دەرناکات و سەرت مەیەشینە، هیچ «dispute»ـێکیش چارەسەر ناکرێت. بەڵام ئەگەر لە کۆبوونەوەکەدا «force majeure»ـەکە بە ڕوونی نەسەلمێنرێت، ئەوا هیچ بڕە پارەیەک لە «reserve fund»ـەکە خەرج ناکرێت.',
         "If the general ledger is not approved by the internal auditor by 12/10/2028 at 14:50, the client account there will not issue any payment order, and don't worry, no dispute will be resolved either. But if the force majeure is not clearly proven in the meeting, no amount will be spent from the reserve fund."),
        ('هەرچەندە لە ٢٣/٠٩/٢٠٢٨ کاژێر ١٨:١٥ «humidity chamber»ـەکە لە ناو «ModbusRTU»ـەکەدا پلەی گەرمیی بە -70°C گەیشت، «zero drift»ـەکەی هێشتا بەردەوام بوو. دوای ئەوەی «condenser»ـەکە و لمیترەکە دووبارە ڕێک خرانەوە، هیچ «calibration tag»ـێک لە «storage bay»ـەکەدا نەمابوو.',
         'Although on 23/09/2028 at 18:15 the humidity chamber reached -70°C inside the ModbusRTU, its zero drift was still continuing. After the condenser and the limiter were readjusted, no calibration tag remained in the storage bay.'),
        ('ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠٧/١١ کاژێر ٠٦:٥٠ «buck-boost regulator»ـەکە لە ناو «VArh meter»ـەکەدا «voltage unbalance»ـەکەی لە ٣.٨٪ زیاتر نەبوو، ئەوا تەکنیکارەکە بە «بە چاوان» گوتی هیچ «grid forming»ـێک لەوێدا جێبەجێ ناکرێت. ئەگەر لە کۆتاییی ڕۆژەکەشدا «ultracapacitor bank»ـەکە بارگاوی نەکرێتەوە، ئەوا هیچ بارگەیەک لە «rectifier bay»ـەکەدا نامێنێتەوە.',
         'In the 2028 season, on 07/11 at 06:50, if the buck-boost regulator\'s voltage unbalance in the VArh meter was not more than 3.8%, then the technician said "With pleasure" that no grid forming would be implemented there. If by the end of the day as well the ultracapacitor bank is not recharged, then no charge will remain in the rectifier bay.'),
    ]

    def test_batch331_full_texts(self):
        for text, expected in self.TEXTS:
            corrected = core.correct_sorani(text)
            self.assertEqual(corrected.text, text, text)
            self.assertFalse(corrected.changed, text)
            self.assertFalse(corrected.meaningful, text)
            self.assertEqual(bot.translate_text(corrected.text, "ckb", "en"), expected, text)

    def test_batch331_embedded_in_long_text(self):
        lead = "ئەمڕۆ دەچمە هەولێر."
        for text, expected in self.TEXTS:
            out = bot.translate_text(lead + " " + text, "ckb", "en")
            self.assertTrue(out.endswith(expected), out)
            self.assertNotIn("Clock", out)
            self.assertNotIn("She said", out)
            self.assertNotIn("milligrams", out)
            self.assertNotIn("millimeters", out)
            self.assertNotIn("o'clock", out)
            self.assertNotIn("\u27e6", out)
            self.assertNotIn("\u27e7", out)


class TestGeneralPipeline20261229(unittest.TestCase):
    """General 3-step pipeline integrated 2026-12-29 (Batch 332 A/B).
    Rules are context-gated and batch-independent; no model needed."""

    def test_preprocess_digits_dates_times_quoted_terms(self):
        text = bot.normalize_quotes(
            "لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/١٠/٠٢ "
            "کاژێر ٠٩:٠٠ «access switch»ـەکە لە ٢٠٦ میلیچرکە "
            "کەمتر نەبووەتەوە.")
        protected, placeholders = bot._pipeline_preprocess(text)
        self.assertIn("206", protected)
        self.assertNotIn("٢٠٦", protected)
        self.assertIn("on 2028/10/02", placeholders.values())
        self.assertIn("at 09:00", placeholders.values())
        self.assertIn("the access switch", placeholders.values())
        self.assertIn("milliseconds", placeholders.values())
        self.assertIn("From now on", placeholders.values())

    def test_postprocess_restores_exact_casing_no_leaks(self):
        _protected, placeholders = bot._pipeline_preprocess(
            bot.normalize_quotes(
                "«CloudKMS»ـەکە و «parse latency»ـەکەی بپشکنە."))
        raw = "Check " + " and ".join(placeholders) + "."
        out, leaks = bot._pipeline_postprocess(
            raw, placeholders, "بپشکنە")
        self.assertEqual(leaks, [])
        self.assertIn("CloudKMS", out)
        self.assertNotIn("KTQ", out)

    def test_produce_issue_only_for_notice(self):
        self.assertEqual(
            bot._general_post_fixes(
                "the account will not produce any default notice", ""),
            "the account will not issue any default notice")
        self.assertEqual(
            bot._general_post_fixes(
                "the factory will produce a report", ""),
            "the factory will produce a report")

    def test_grievance_complaint_resolved_not_treated(self):
        self.assertIn(
            "no grievance will be resolved",
            bot._general_post_fixes(
                "no grievance will be treated", ""))
        self.assertIn(
            "the patient was treated",
            bot._general_post_fixes("the patient was treated", ""))

    def test_legal_matter_resolved_not_treated(self):
        # Batch 333 generalization: appeal and other legal/
        # administrative matters resolve; medical treated stays.
        for noun in ("appeal", "dispute", "claim", "petition",
                     "objection"):
            self.assertIn(
                f"no {noun} will be resolved",
                bot._general_post_fixes(
                    f"no {noun} will be treated", ""))
        self.assertIn(
            "the appeal was resolved",
            bot._general_post_fixes("the appeal was treated", ""))
        for kept in ("no patient will be treated",
                     "the wound was treated",
                     "the water was treated before use"):
            self.assertEqual(
                bot._general_post_fixes(kept, ""), kept)

    def test_legal_clause_clearly_proven_disclosed_kept(self):
        # Batch 333 generalization: negated disclosure of a legal
        # term is proof language; affirmative/non-legal disclosure
        # is legitimate and stays.
        self.assertIn(
            "indemnity clause is not clearly proven",
            bot._general_post_fixes(
                "the indemnity clause is not explicitly disclosed",
                ""))
        self.assertIn(
            "liability is not clearly proven",
            bot._general_post_fixes(
                "the liability is not explicitly disclosed", ""))
        for kept in (
                "the clause was explicitly disclosed in the contract",
                "the company explicitly disclosed the results",
                "her identity was not explicitly disclosed"):
            self.assertEqual(
                bot._general_post_fixes(kept, ""), kept)

    def test_batch333_fixes_embedded_in_long_text(self):
        out = bot._general_post_fixes(
            "If by 24/10/2028 at 15:20 the clearing ledger is not "
            "approved by the statutory examiner, then the escrow "
            "account will not issue any forfeiture notice there "
            "and don't worry, no appeal will be treated. However, "
            "if the indemnity clause is not explicitly disclosed "
            "at the meeting, no amount from the stabilization "
            "fund will be spent. The patient was treated, and the "
            "company explicitly disclosed the results.", "")
        self.assertIn("no appeal will be resolved", out)
        self.assertIn(
            "indemnity clause is not clearly proven", out)
        self.assertIn("The patient was treated", out)
        self.assertIn(
            "company explicitly disclosed the results", out)
        self.assertNotIn("will be treated", out)
        self.assertNotIn("explicitly disclosed at the meeting", out)

    def test_produce_issue_legal_instruments_kept_elsewhere(self):
        # Batch 334 generalization: notice|order|warrant|summons
        # are issued; manufacturing/commerce produce stays.
        for obj in ("any default order", "a court order",
                    "the arrest warrant", "a summons",
                    "any forfeiture notice"):
            self.assertIn(
                f"will not issue {obj}",
                bot._general_post_fixes(
                    f"the account will not produce {obj}", ""))
        self.assertIn(
            "issued a warrant",
            bot._general_post_fixes(
                "the court produced a warrant", ""))
        for kept in ("the factory will produce a report",
                     "the factory will produce orders for customers",
                     "they produce goods for export",
                     "the farm produces wheat"):
            self.assertEqual(
                bot._general_post_fixes(kept, ""), kept)

    def test_challenge_resolved_treated_kept_elsewhere(self):
        # Batch 334 generalization: challenge/lawsuit resolve;
        # medical treated and "treated as" stay.
        for noun in ("challenge", "lawsuit"):
            self.assertIn(
                f"no {noun} will be resolved",
                bot._general_post_fixes(
                    f"no {noun} will be treated", ""))
        for kept in ("no patient will be treated",
                     "the wound was treated",
                     "the water was treated before use",
                     "the appeal was treated as withdrawn",
                     "the court treats the claim as valid"):
            self.assertEqual(
                bot._general_post_fixes(kept, ""), kept)

    def test_batch334_fixes_embedded_in_long_text(self):
        out = bot._general_post_fixes(
            "If by 30/10/2028 at 15:35 the trust ledger is not "
            "approved by the external examiner, then the custodial "
            "account will not produce any default order there and "
            "don't worry, no challenge will be treated. However, "
            "if the waiver clause is not clearly proven at the "
            "meeting, no amount from the liquidity fund will be "
            "spent. The factory will produce orders, and no "
            "patient will be treated there.", "")
        self.assertIn("will not issue any default order", out)
        self.assertIn("no challenge will be resolved", out)
        self.assertIn("waiver clause is not clearly proven", out)
        self.assertIn("factory will produce orders", out)
        self.assertIn("no patient will be treated", out)
        self.assertNotIn("produce any default order", out)
        self.assertNotIn("challenge will be treated", out)

    def test_damages_clearly_proven_disclosed_kept_elsewhere(self):
        self.assertIn(
            "liquidated damages is not clearly proven",
            bot._general_post_fixes(
                "the liquidated damages is not explicitly disclosed",
                ""))
        self.assertEqual(
            bot._general_post_fixes(
                "the company explicitly disclosed the results", ""),
            "the company explicitly disclosed the results")

    def test_no_charge_in_and_other_general_fixes(self):
        out = bot._general_post_fixes(
            "From now on check that by the 2028 season it reached "
            "temperatures of -71°C, no amount of the contingency "
            "fund will be spent and no charge of the distribution "
            "bay is left.", "")
        self.assertTrue(out.startswith("From now on, check"))
        self.assertIn("in the 2028 season", out)
        self.assertIn("a temperature of -71°C", out)
        self.assertIn("amount from the contingency fund", out)
        self.assertIn("no charge in the distribution bay", out)
        out2 = bot._general_post_fixes(
            "From now on, check If in the 2028 season on 13/11 "
            "the phase regulator within the kVA meter its "
            "harmonic current did not exceed 3.9%.", "")
        self.assertIn("check if in the 2028 season, on 13/11", out2)
        self.assertIn("kVA meter, its harmonic current", out2)

    def test_pipeline_sentence_with_fake_engine_long_text(self):
        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                return [
                    "KTQ4X KTQ5X that if KTQ8X KTQ7X KTQ0X did "
                    "not show that KTQ1X was not less than 206 "
                    "KTQ6X, then the engineer said KTQ2X that no "
                    "KTQ3X was needed."
                    if "KTQ8X" in t else t
                    for t in texts]

        real_get_engine = bot.get_engine
        bot.get_engine = lambda: FakeEngine()
        bot._chunk_cache.clear()
        bot._translate_cache.clear()
        try:
            out = bot.translate_text(
                "لەم ساتەوە بپشکنە کە ئەگەر لە ڕێکەوتی ٢٠٢٨/١٠/٠٢ "
                "کاژێر ٠٩:٠٠ «access switch»ـەکە نیشانی نەدا کە "
                "«parse latency» لە ٢٠٦ میلیچرکە کەمتر "
                "نەبووەتەوە، ئەوا ئەندازیارەکە بە «بە چاوان» گوتی "
                "هیچ «rehash»ـێک پێویست نییە.",
                "ckb", "en")
        finally:
            bot.get_engine = real_get_engine
            bot._chunk_cache.clear()
            bot._translate_cache.clear()
        self.assertIn("From now on, check", out)
        self.assertIn("on 2028/10/02 at 09:00", out)
        self.assertIn("the access switch", out)
        self.assertIn("206 milliseconds", out)
        self.assertIn('"With pleasure"', out)
        self.assertNotIn("KTQ", out)
        self.assertNotIn("She said", out)

    def test_verbatim_and_quoted_sorani_keep_existing_path(self):
        self.assertFalse(bot._pipeline_applicable(
            "ئەم لینکە بپشکنە https://example.com لە کاژێر ٠٩:٠٠"))
        self.assertFalse(bot._pipeline_applicable(
            bot.normalize_quotes("گوتی «باشە» لە کاژێر ٠٩:٠٠")))


class TestColloquialNormalizer20261229(unittest.TestCase):
    """Normalizer v1 (engine input only): each rule standalone +
    embedded in long text + negatives. Standard text unchanged."""

    def norm(self, text):
        return bot._normalize_colloquial(text)[0]

    def test_address_and_but_rules(self):
        self.assertEqual(
            self.norm("برادەر دەستخۆش بەس بەخوا گرانە."),
            "هاوڕێ دەستت خۆش بێت بەڵام سوێند بەخوا گرانە.")
        self.assertEqual(
            self.norm("ئەمە بە هەڵە پڕکراوەتەوە بەس گوێی لێنەگرتم."),
            "ئەمە بە هەڵە پڕ کراوەتەوە بەڵام گوێی لە من نەگرت.")
        # Negatives: بەسە / sentence-initial بەس stay "enough";
        # دەستت خۆش بێت is not doubled.
        self.assertEqual(self.norm("بەسە ئیتر، دەنگ مەکەن."),
                         "بەسە ئیتر، دەنگ مەکەن.")
        self.assertEqual(self.norm("بەس، ئیتر ناتوانم."),
                         "بەس، ئیتر ناتوانم.")
        self.assertEqual(self.norm("دەستت خۆش بێت، زۆر بەتامە."),
                         "دەستت خۆش بێت، زۆر بەتامە.")
        # Normalizer v2 standardizes every variant (round 4).
        self.assertEqual(self.norm("دەست خۆش بێت."),
                         "دەستت خۆش بێت.")

    def test_colloquial_verb_and_word_forms(self):
        self.assertEqual(
            self.norm("ئەگەر ئەتوانی وەرە، ئەبێ بچین و ئەکات."),
            "ئەگەر دەتوانیت وەرە، دەبێت بچین و دەکات.")
        self.assertEqual(
            self.norm("مۆبایلەکە ئەکوژێتەوە و شەحن ناگرێ."),
            "مۆبایلەکە دەکوژێتەوە و شەحن ناگرێت.")
        self.assertEqual(
            self.norm("خەمت نەبێ، ڕێک ئەخەم، سەبرت هەبێ."),
            "خەمت نەبێت، ڕێک دەخەم، سەبرت هەبێت.")
        # چارەسەر بێت locks as a unit ("be resolved"); the
        # protect-safe rewrite یەکلایی ببێتەوە is what the
        # lock_idioms=False pass hands to protect_idioms.
        self.assertEqual(
            self.norm("چارەسەر بێت ئەگینا بەفیڕۆ ئەچێت."),
            "KTQ0X ئەگەرنا بەفیڕۆ دەچێت.")
        self.assertEqual(
            bot._normalize_colloquial(
                "چارەسەر بێت ئەگینا بەفیڕۆ ئەچێت.",
                lock_idioms=False)[0],
            "یەکلایی ببێتەوە ئەگەرنا بەفیڕۆ دەچێت.")
        self.assertEqual(self.norm("مۆلیدەکە ئیش ناکات."),
                         "مۆلیدەکە کار ناکات.")

    def test_joined_word_splits_and_script(self):
        self.assertEqual(
            self.norm("نازانم چیبکەم، قسەلەسەر ئەو ئیشە بکەین "
                      "پێش ئەوەی درەنگبێت."),
            "نازانم چی بکەم، قسە لەسەر ئەو کارە بکەین "
            "پێش ئەوەی درەنگ بێت.")
        self.assertEqual(
            self.norm("زۆر سەرقاڵبووم، فریای نانخواردنیش "
                      "نەکەوتووم."),
            "زۆر سەرقاڵ بووم، فریای نان خواردنیش نەکەوتووم.")
        self.assertEqual(self.norm("كوردي ـباشە"), "کوردی باشە")
        # Correct joined/standard words are never split.
        self.assertEqual(self.norm("دەنگەدەنگ مەکەن، نازانم."),
                         "دەنگەدەنگ مەکەن، نازانم.")

    def test_locked_idioms_placeholder_and_restore(self):
        normalized, restorations = bot._normalize_colloquial(
            "بەسە ئیتر مێشکم چوو، پشوو بدەم.")
        self.assertNotIn("مێشکم", normalized)
        self.assertEqual(list(restorations.values()),
                         ["my head is spinning"])
        token = next(iter(restorations))
        self.assertEqual(
            bot._restore_normalizer_idioms(
                f"Enough already, {token}, let me rest.",
                restorations),
            "Enough already, my head is spinning, let me rest.")
        normalized, restorations = bot._normalize_colloquial(
            "ئەبێ بەدەست هەڵیبکەیت.")
        self.assertEqual(normalized, "دەبێت KTQ0X.")
        self.assertEqual(
            bot._restore_normalizer_idioms(
                "You have to KTQ0X.", restorations),
            "You have to turn it on manually.")
        # A dropped/duplicated token never leaks.
        self.assertNotIn("KTQ", bot._restore_normalizer_idioms(
            "You have to KTQ0X KTQ0X.", restorations))
        # General-pipeline KTQ tokens are not this normalizer's
        # to strip: they survive for _pipeline_postprocess.
        self.assertEqual(
            bot._restore_normalizer_idioms(
                "the KTQ3X was needed.", {}),
            "the KTQ3X was needed.")

    def test_standard_text_unchanged_and_long_text(self):
        easy = [
            "بەیانیت باش، ئەمڕۆ چۆنیت؟",
            "کاتژمێر چەند دەگەیتە ماڵەوە؟",
            "ئەم خواردنە زۆر بەتامە، دەستت خۆش بێت.",
            "تکایە دەرگاکە دابخە، هەواکە کەمێک ساردە.",
            "دوێنێ شەو درەنگ خەوتم، بۆیە ئەمڕۆ زۆر ماندووم.",
        ]
        for sentence in easy:
            self.assertEqual(self.norm(sentence), sentence)
        long_text = (
            "دوێنێ برادەرەکەم هات و گوتی ئەم نرخە گرانە بەس "
            "دەستخۆش کە یارمەتیت دام، ئەگەر ئەتوانی سبەی وەرە "
            "با قسەلەسەر ئیشەکە بکەین پێش ئەوەی درەنگبێت، "
            "خەمت نەبێ هەموو شتێک ڕێک ئەخەم.")
        normalized = self.norm(long_text)
        self.assertIn("برادەرەکەم", normalized)  # suffixed: kept
        self.assertIn("گرانە بەڵام دەستت خۆش بێت", normalized)
        self.assertIn("دەتوانیت", normalized)
        self.assertIn("قسە لەسەر کارەکە", normalized)
        self.assertIn("درەنگ بێت", normalized)
        self.assertIn("خەمت نەبێت", normalized)
        self.assertIn("ڕێک دەخەم", normalized)

    def test_meeting_locative_and_corrector_habe(self):
        self.assertEqual(
            self.norm("چونکە لە کۆبوونەوە بووم، وەڵامم نەدایەوە."),
            "چونکە لە کۆبوونەوەدا بووم، وەڵامم نەدایەوە.")
        # Corrector false positive fixed: هەبێ/هەبێت unchanged.
        for sentence in ("تەنها کەمێک سەبرت هەبێ تا بەیانی.",
                         "ڕۆژێکی خۆشت هەبێت.",
                         "ئەگەر ئیرادە هەبێت ڕێگا هەیە."):
            correction = core.correct_sorani(sentence)
            self.assertFalse(correction.changed, sentence)
            self.assertEqual(correction.text, sentence)

    def test_easy_set_corrector_zero_false_positives(self):
        easy = [
            "بەیانیت باش، ئەمڕۆ چۆنیت؟",
            "کاتژمێر چەند دەگەیتە ماڵەوە؟",
            "ببوورە، نەمتوانی وەڵامی تەلەفۆنەکەت بدەمەوە "
            "چونکە لە کۆبوونەوە بووم.",
            "ئەم خواردنە زۆر بەتامە، دەستت خۆش بێت.",
            "سبەی بەیانی دەچم بۆ بازاڕ هەندێک شت بکڕم.",
            "تکایە دەرگاکە دابخە، هەواکە کەمێک ساردە.",
            "ئایا دەتوانیت ئەم فایلەم بۆ بنێریت؟",
            "دوێنێ شەو درەنگ خەوتم، بۆیە ئەمڕۆ زۆر ماندووم.",
            "ئەم کتێبە لە کوێ دەست دەکەوێت؟",
            "سوپاس بۆ یارمەتیت، بەڕاستی زۆر پێویستم پێی بوو.",
        ]
        for sentence in easy:
            self.assertFalse(
                core.correct_sorani(sentence).changed, sentence)

    def test_normalizer_wired_into_batch_chunks(self):
        seen = {}

        class FakeEngine:
            def translate_many(self, texts, src, tgt):
                seen["texts"] = list(texts)
                return ["Friend, thank you, but it is expensive."]

        real_get_engine = bot.get_engine
        bot.get_engine = lambda: FakeEngine()
        bot._chunk_cache.clear()
        try:
            values, complete, _any = bot._batch_translate_chunks(
                ["برادەر دەستخۆش بەس گرانە."], "ckb", "en")
        finally:
            bot.get_engine = real_get_engine
            bot._chunk_cache.clear()
        self.assertTrue(complete)
        self.assertEqual(seen["texts"],
                         ["هاوڕێ دەستت خۆش بێت بەڵام گرانە."])
        self.assertEqual(
            values["برادەر دەستخۆش بەس گرانە."],
            "Friend, thank you, but it is expensive.")


class TestFixRound2_20261229(unittest.TestCase):
    """Fix round 2: pipeline applicability (Latin percent, quoted
    Kurdish definite noun), بڕێک protection, presented->proven,
    fragment-lock units, oath/price/machine/person rules.
    Standalone + long-text embedded + negatives; no model."""

    def norm(self, text, lock=True):
        return bot._normalize_colloquial(text, lock_idioms=lock)[0]

    def test_pipeline_applicable_percent_and_quoted_definite(self):
        text4 = bot.normalize_quotes(
            "ئەگەر لە وەرزی ٢٠٢٨ـدا لە ڕێکەوتی ٠١/١٢ کاژێر "
            "٠٧:٥٠ «line regulator»ـەکە لە ناو «SCADA meter»ـەکەدا "
            "«current ripple»ـەکەی لە 4.3% زیاتر نەبوو.")
        self.assertTrue(bot._pipeline_applicable(text4))
        text3 = bot.normalize_quotes(
            "هەرچەندە لە ١٧/١٠/٢٠٢٨ کاژێر ١٩:١٥ «thermal "
            "chamber»ـەکە گەیشت، سەرت مەیەشینە و «تەکنیکارەکە» "
            "دەبێت ڕێکی بخاتەوە.")
        self.assertTrue(bot._pipeline_applicable(text3))
        # Negatives: quoted utterance / URL keep existing path.
        self.assertFalse(bot._pipeline_applicable(
            bot.normalize_quotes("گوتی «باشە» لە کاژێر ٠٩:٠٠")))
        self.assertFalse(bot._pipeline_applicable(
            bot.normalize_quotes(
                "گوتی «سبەی دێم» لە کاژێر ٠٩:٠٠")))
        self.assertFalse(bot._pipeline_applicable(
            "ئەم لینکە بپشکنە https://example.com لە کاژێر ٠٩:٠٠"))

    def test_preprocess_percent_and_quoted_definite_noun(self):
        protected, placeholders = bot._pipeline_preprocess(
            bot.normalize_quotes(
                "«current ripple»ـەکەی لە 4.3% زیاتر نەبوو و "
                "«تەکنیکارەکە» ڕێکی دەخاتەوە، بەڵام ٤.٢٪ ماوە."))
        self.assertIn("4.3%", placeholders.values())
        self.assertIn("4.2%", placeholders.values())
        self.assertIn("تەکنیکارەکە", protected)
        self.assertNotIn('"تەکنیکارەکە"', protected)
        self.assertIn("its current ripple", placeholders.values())

    def test_corrector_brik_protected(self):
        for sentence in (
                "هیچ بڕێک لە «reserve fund»ـەکە خەرج ناکرێت.",
                "هیچ بڕێک لە پارەکە خەرج ناکرێت.",
                "بڕە پارەکە زۆرە، بڕی پارەکەش دیارە.",
                "ئەم بڕە بەسە و بڕێکی کەم ماوە."):
            correction = core.correct_sorani(sentence)
            self.assertFalse(correction.changed, sentence)
            self.assertEqual(correction.text, sentence)

    def test_presented_shown_stated_clearly_proven(self):
        self.assertIn(
            "arbitration clause is not clearly proven",
            bot._general_post_fixes(
                "the arbitration clause is not explicitly "
                "presented at the meeting", "بە ڕوونی نەسەلمێنرێت"))
        for verb in ("presented", "shown", "stated"):
            self.assertIn(
                "liability is not clearly proven",
                bot._general_post_fixes(
                    f"the liability is not explicitly {verb}", ""))
        # Source proof verb alone also gates it.
        self.assertIn(
            "is not clearly proven",
            bot._general_post_fixes(
                "it is not explicitly presented",
                "بە ڕوونی نەسەلمێنرێت"))
        for kept in (
                "the report was presented at the meeting",
                "the clause was explicitly presented in court",
                "her identity was not explicitly presented"):
            self.assertEqual(
                bot._general_post_fixes(kept, ""), kept)
        # Long-text embedded, negatives survive.
        out = bot._general_post_fixes(
            "However, if the arbitration clause is not "
            "explicitly presented at the meeting, no amount "
            "will be spent. The report was presented at the "
            "meeting, and the patient was treated.",
            "بەڵام ئەگەر «arbitration clause»ـەکە بە ڕوونی "
            "نەسەلمێنرێت، هیچ بڕێک خەرج ناکرێت.")
        self.assertIn("clause is not clearly proven", out)
        self.assertIn("report was presented", out)
        self.assertIn("patient was treated", out)

    def test_fragment_lock_units_normalizer(self):
        # تا بەیانی -> هەتا سبەی (protect-safe), locks as unit.
        self.assertEqual(
            self.norm("تەنها کەمێک سەبرت هەبێ تا بەیانی.",
                      lock=False),
            "تەنها کەمێک سەبرت هەبێت هەتا سبەی.")
        normalized, restorations = bot._normalize_colloquial(
            "تەنها کەمێک سەبرت هەبێ تا بەیانی.")
        self.assertEqual(list(restorations.values()),
                         ["until tomorrow"])
        self.assertEqual(
            bot._restore_normalizer_idioms(
                "just have a little patience "
                + next(iter(restorations)) + ".", restorations),
            "just have a little patience until tomorrow.")
        # چارەسەر بێت -> یەکلایی ببێتەوە, locks "be resolved".
        self.assertEqual(
            self.norm("ئەم کێشەیە زوو چارەسەر بێت.", lock=False),
            "ئەم کێشەیە زوو یەکلایی ببێتەوە.")
        _n, restorations = bot._normalize_colloquial(
            "ئەم کێشەیە زوو چارەسەر بێت.")
        self.assertEqual(list(restorations.values()),
                         ["be resolved"])
        # Negatives: sleep-until-morning, bare solution noun,
        # tomorrow morning stay.
        self.assertIn("تا بەیانی دەخەوم",
                      self.norm("تا بەیانی دەخەوم.", lock=False))
        self.assertEqual(self.norm("چارەسەرەکە ئاسانە.", lock=False),
                         "چارەسەرەکە ئاسانە.")
        self.assertEqual(self.norm("سبەی بەیانی دێم.", lock=False),
                         "سبەی بەیانی دێم.")

    def test_oath_price_person_machine_normalizer(self):
        self.assertEqual(
            self.norm("بەخوا ئەم نرخە گرانە.", lock=False),
            "سوێند بەخوا ئەم نرخە گرانە.")
        self.assertEqual(
            self.norm("وەڵاهی زۆر سەرقاڵبووم.", lock=False),
            "سوێند بەخوا زۆر سەرقاڵ بووم.")
        # خوا بکات (may God) untouched; no double oath.
        self.assertEqual(
            self.norm("خوا بکات زوو بێت.", lock=False),
            "خوا بکات زوو بێت.")
        self.assertEqual(
            self.norm("سوێند بەخوا ڕاستە.", lock=False),
            "سوێند بەخوا ڕاستە.")
        self.assertIn(
            "نرخەکەی دابەزێنە با بیکڕم",
            self.norm("ئەم نرخە گرانە کەمێک دایبەزێنە با بیبەم.",
                      lock=False))
        # No price context: دایبەزێنە/بیبەم keep literal sense.
        self.assertEqual(
            self.norm("ئەوە دایبەزێنە با بیبەم.", lock=False),
            "ئەوە دایبەزێنە با بیبەم.")
        self.assertIn(
            "پێم گوتبوو",
            self.norm("پێم وتبوو کە هەڵەیە.", lock=False))
        self.assertIn(
            "گوێی لە من نەگرت",
            self.norm("بەس گوێی لێنەگرتم و ناردویەتی.",
                      lock=False))
        self.assertIn(
            "خۆکارانە دەست پێ ناکات",
            self.norm("مۆلیدەکە خۆی ئیش ناکات.", lock=False))
        # Non-machine خۆی untouched.
        self.assertEqual(
            self.norm("ئەو خۆی کار ناکات.", lock=False),
            "ئەو خۆی کار ناکات.")
        self.assertIn(
            "سەیر بکە، ئەگەر",
            self.norm("سەیرکە ئەگەر کارەباکە بڕا.", lock=False))

    def test_source_post_fixes_fragments_and_flips(self):
        fix = bot._source_post_fixes
        self.assertEqual(
            fix("Friend thank you but God willing, this is a "
                "very expensive price. Let me put it down a bit.",
                "برادەر دەستخۆش بەس بەخوا ئەم نرخە زۆر گرانە "
                "کەمێک دایبەزێنە با بیبەم."),
            "Friend thank you but I swear to God, this price is "
            "very expensive. Lower it a bit so I'll take it.")
        self.assertEqual(
            fix("Don't worry, I'll take care of everything, "
                "just have a little patience. Tomorrow.",
                "خەمت نەبێ، تەنها کەمێک سەبرت هەبێ تا بەیانی."),
            "Don't worry, I'll take care of everything, just "
            "have a little patience until tomorrow.")
        self.assertEqual(
            fix("May God make this a problem sooner. Solution "
                "otherwise, all our efforts will be in vain.",
                "خوا بکات ئەم کێشەیە زوو چارەسەر بێت ئەگینا "
                "هەموو ماندووبوونەکەمان بەفیڕۆ ئەچێت."),
            "May God make this problem be solved soon; "
            "otherwise, all our efforts will be in vain.")
        self.assertEqual(
            fix("See if the power goes out. The generator It's "
                "not working. It's turn it on manually.",
                "سەیرکە ئەگەر کارەباکە بڕا مۆلیدەکە خۆی ئیش "
                "ناکات ئەبێ بەدەست هەڵیبکەیت."),
            "Look, if the power goes out, the generator "
            "doesn't start automatically; you have to turn it "
            "on manually.")
        self.assertEqual(
            fix("I told him that the form had been filled in "
                "incorrectly, but I did not listen and sent me.",
                "پێم وتبوو کە ئەو فۆڕمە بە هەڵە پڕکراوەتەوە "
                "بەس گوێی لێنەگرتم و ناردویەتی."),
            "I had told him that the form had been filled in "
            "incorrectly, but they didn't listen to me and "
            "sent it.")
        # Negatives: خوا بکات keeps God willing; physical put
        # it down / sent me (ناردم) untouched.
        self.assertEqual(
            fix("God willing, it will be solved soon.",
                "خوا بکات زوو چارەسەر بێت."),
            "God willing, it will be solved soon.")
        self.assertEqual(
            fix("Put it down a bit and he sent me.",
                "ئەوە دایبەزێنە و ناردم."),
            "Put it down a bit and he sent me.")
        # Long-text embedded: only the gated repairs fire.
        out = fix(
            "Yesterday he came and said God willing the price "
            "is fine, but I swear it is not. Just have a little "
            "patience. Tomorrow. The patient was treated.",
            "دوێنێ هات، بەخوا نرخەکە گرانە، سەبرت هەبێ تا "
            "بەیانی، نەخۆشەکە چارەسەر کرا.")
        self.assertIn("said I swear to God the price", out)
        self.assertIn("patience until tomorrow.", out)
        self.assertIn("patient was treated", out)


class TestFixRound2b_20261229(unittest.TestCase):
    """Second-pass repairs from the fix-round-2 model re-run."""

    def test_model_rerun_repairs(self):
        fix = bot._source_post_fixes
        self.assertEqual(
            fix("Friend thank you but I swear it's very "
                "expensive. Let me buy it.",
                "برادەر دەستخۆش بەس بەخوا ئەم نرخە زۆر گرانە "
                "کەمێک دایبەزێنە با بیبەم."),
            "Friend thank you but I swear to God, this price "
            "is very expensive. Lower it a bit so I'll take it.")
        self.assertEqual(
            fix("Look, if the power goes out, the generator it "
                "doesn't start spontaneously. It has to be turn "
                "it on manually.",
                "سەیرکە ئەگەر کارەباکە بڕا مۆلیدەکە خۆی ئیش "
                "ناکات ئەبێ بەدەست هەڵیبکەیت."),
            "Look, if the power goes out, the generator "
            "doesn't start automatically; you have to turn it "
            "on manually.")
        self.assertEqual(
            fix("May this problem be solved soon be resolved "
                "otherwise all our efforts will be wasted.",
                "خوا بکات ئەم کێشەیە زوو چارەسەر بێت ئەگینا "
                "هەموو ماندووبوونەکەمان بەفیڕۆ ئەچێت."),
            "May God make this problem be resolved soon; "
            "otherwise all our efforts will be wasted.")
        self.assertEqual(
            bot._general_post_fixes(
                "the pump has not, been fixed", ""),
            "the pump has not been fixed")
        _n, restorations = bot._normalize_colloquial(
            "کاکە سەرم لێشێواوە نازانم چیبکەم.")
        self.assertIn("I'm confused", restorations.values())


class TestAlthoughNotYet_20261229(unittest.TestCase):
    def test_not_yet_adverb_kept_conjunction_dropped(self):
        self.assertEqual(
            bot._english_grammar(
                "Although it was cold, the pump has not yet "
                "been fixed."),
            "Although it was cold, the pump has not yet "
            "been fixed.")
        self.assertIn(
            "could not succeed, by his deeds",
            bot._english_grammar(
                "though many thought he could not succeed, "
                "yet by his deeds he proved them wrong."))


class TestBatch335StructureFixes20261229(unittest.TestCase):
    """Batch 335: بە چاوان + تەواو دەکات structure, سەرلەنوێ
    ڕێکی بخاتەوە readjust, شەحن/بارگاوی ـەوە recharge."""

    def test_with_pleasure_complete_structure(self):
        fix = bot._general_structure_fixes
        self.assertEqual(
            fix('then the operator says it will complete '
                '"With pleasure" and the rebalance before the '
                'rate limiter stops.',
                'ئۆپەرەتۆرەکە دەڵێت «بە چاوان» و '
                '«rebalance»ـەکە تەواو دەکات'),
            'then the operator says "With pleasure" and will '
            'complete the rebalance before the rate limiter '
            'stops.')
        self.assertEqual(
            fix('she said she would finish "With pleasure" '
                'and the report.',
                'گوتی «بە چاوان» و ڕاپۆرتەکە تەواو دەکات'),
            'she said "With pleasure" and would finish '
            'the report.')
        # Negatives: no بە چاوان utterance, other quoted words.
        for kept, src in [
                ('he says it will complete the form and the '
                 'report.', 'دەڵێت فۆڕمەکە تەواو دەکات'),
                ('he says it will complete "the form" and the '
                 'report.', 'دەڵێت «فۆڕمەکە» تەواو دەکات'),
                ('he says "With pleasure" and will complete '
                 'the rebalance.',
                 'دەڵێت «بە چاوان» و تەواو دەکات')]:
            self.assertEqual(fix(kept, src), kept)

    def test_readjust_not_rearrange(self):
        fix = bot._general_structure_fixes
        src = 'تەکنیکارەکە دەبێت سەرلەنوێ ڕێکی بخاتەوە'
        self.assertEqual(
            fix("so don't worry and the technician must "
                "rearrange before the tag comes out.", src),
            "so don't worry and the technician must "
            "readjust it before the tag comes out.")
        self.assertEqual(
            fix("he must rearrange the pump.", src),
            "he must readjust the pump.")
        self.assertEqual(
            fix("the valve was rearranged yesterday.", src),
            "the valve was readjusted yesterday.")
        # Negatives: furniture/schedule rearrange, no ڕێک
        # خستنەوە in the source.
        for kept, s in [
                ("please rearrange the chairs.",
                 "کورسییەکان ڕێک بخە"),
                ("we must rearrange the meeting.",
                 "دەبێت کۆبوونەوەکە بگۆڕین")]:
            self.assertEqual(fix(kept, s), kept)

    def test_recharged_not_charged(self):
        fix = bot._general_structure_fixes
        self.assertEqual(
            fix("before the battery bank is charged.",
                "پێش ئەوەی «battery bank»ـەکە شەحن بکرێتەوە"),
            "before the battery bank is recharged.")
        self.assertEqual(
            fix("if the lithium bank is not charged by "
                "evening.",
                "ئەگەر «lithium bank»ـەکە بارگاوی نەکرێتەوە"),
            "if the lithium bank is not recharged by "
            "evening.")
        # Negatives: first charge (شەحن کرا, no ـەوە/بارگاوی).
        for kept, s in [
                ("the phone is charged.", "مۆبایلەکە شەحن کرا"),
                ("the battery bank is charged for the first "
                 "time.", "باترییەکە شەحن کرا بۆ یەکەم جار"),
                ("he was charged with theft.",
                 "تۆمەتبار کرا بە دزی")]:
            self.assertEqual(fix(kept, s), kept)

    def test_batch335_fixes_embedded_in_long_text(self):
        out = bot._general_post_fixes(
            'From now on, check that if on 2028/10/20 at 09:45 '
            'the core router does not show that its queue '
            'latency has reached 212 milliseconds, then the '
            'operator says it will complete "With pleasure" '
            'and the rebalance before the rate limiter stops '
            'for 228 minutes. Although the chamber reached a '
            'temperature of -74°C, the pump has not yet been '
            'fixed, so don\'t worry and the technician must '
            'rearrange before the calibration tag comes out. '
            'The operator says it will complete "With '
            'pleasure" and the load shedding before the '
            'battery bank is charged, but no charge remains '
            'in the feeder bay. The patient was treated and '
            'the phone is charged.',
            'ئۆپەرەتۆرەکە دەڵێت «بە چاوان» و '
            '«rebalance»ـەکە تەواو دەکات، تەکنیکارەکە دەبێت '
            'سەرلەنوێ ڕێکی بخاتەوە، «battery bank»ـەکە شەحن '
            'بکرێتەوە')
        self.assertIn('says "With pleasure" and will '
                      'complete the rebalance', out)
        self.assertIn('must readjust it before', out)
        self.assertIn('says "With pleasure" and will '
                      'complete the load shedding before the '
                      'battery bank is recharged', out)
        self.assertIn('no charge remains', out)
        self.assertIn('patient was treated', out)
        # Bank-sentence scoping: the unrelated first charge
        # in the same long text stays "charged".
        self.assertIn('phone is charged', out)


class TestNormalizerV2_20261229(unittest.TestCase):
    """Round 4 hard set 2: joined splits, دەست خۆش variants,
    ئەرێ/بەتەمای, مەوزوع/توخوا, تەپوتۆز, قوفڵ, چاوی منیت,
    بێ شەرم, سلف, ئەپچڕێ/ناهێڵێ, کێشە نییە, غاز, تاریک.
    Standalone + long-text embedded + negatives; no model."""

    def norm(self, text, lock=True):
        return bot._normalize_colloquial(text, lock_idioms=lock)[0]

    def test_joined_splits(self):
        self.assertEqual(
            self.norm("هیچ پەلەمەکە، لەسەرخۆ بیری لێبکەرەوە.",
                      lock=False),
            "پەلە مەکە، لەسەر خۆ بیری لێ بکەرەوە.")
        self.assertEqual(
            self.norm("ئەگەر پارەکەت پێنییە کێشە نییە.",
                      lock=False),
            "ئەگەر پارەکەت پێ نییە کێشە نییە.")
        self.assertEqual(
            self.norm("دڵنیابە کە تەواو بێزاربووم.", lock=False),
            "دڵنیا بە کە تەواو بێزار بووم.")
        self.assertEqual(
            self.norm("ناهێڵێ ئیشەکەم تەواوبکەم.", lock=False),
            "ناهێڵێت کارەکەم تەواو بکەم.")
        self.assertEqual(
            self.norm("هێشتا دیارنیت و زۆر ماندووبووی.",
                      lock=False),
            "هێشتا دیار نیت و زۆر ماندوو بووی.")
        # Negatives: correct joined words never split.
        for kept in ("دەنگەدەنگ مەکەن.", "پەلە مەکە، دڵنیا بە.",
                     "ماندوو بووم و بێزار بووم."):
            self.assertEqual(self.norm(kept, lock=False), kept)

    def test_dast_xosh_variants(self):
        for variant in ("دەستت خۆشبێ", "دەست خۆشبێت",
                        "دەستت خۆش بێ", "دەستخۆشبێت",
                        "دەست خۆش", "دەستخۆش"):
            self.assertEqual(
                self.norm(variant + "، زۆر ماندووبووی.",
                          lock=False),
                "دەستت خۆش بێت، زۆر ماندوو بووی.", variant)
        # Negatives: plural and "your hand is nice" stay.
        self.assertEqual(
            self.norm("دەستەکانت خۆش بێت.", lock=False),
            "دەستەکانت خۆش بێت.")
        self.assertEqual(self.norm("دەستت خۆشە.", lock=False),
                         "دەستت خۆشە.")

    def test_ere_batamay_dark(self):
        normalized, restorations = bot._normalize_colloquial(
            "ئەرێ بەتەمای کەی بێیتەوە؟ وا خەریکە دنیا تاریک "
            "ئەبێت و هێشتا دیارنیت.")
        self.assertNotIn("ئەرێ", normalized)
        self.assertEqual(
            sorted(restorations.values()),
            ["When are you planning to come back",
             "it's getting dark"])
        self.assertIn("دیار نیت", normalized)
        # lock_idioms=False pass: بە نیازیت standard form.
        self.assertEqual(
            self.norm("بەتەمای کەی بێیتەوە؟", lock=False),
            "بە نیازیت کەی بێیتەوە؟")
        # Negatives: ئەرێ خێرە phrase, پیرەمێرد old man kept
        # by the source guard.
        self.assertEqual(self.norm("ئەرێ خێرە وا بێدەنگی؟",
                                   lock=False),
                         "ئەرێ خێرە وا بێدەنگی؟")
        self.assertEqual(
            bot._source_post_fixes(
                "When will you be back, old man?",
                "ئەرێ بەتەمای کەی بێیتەوە؟"),
            "When will you be back?")
        self.assertEqual(
            bot._source_post_fixes(
                "The old man came.", "پیرەمێردەکە هات."),
            "The old man came.")

    def test_mawzu_tuxwa_taputoz(self):
        self.assertEqual(
            self.norm("توخوا ئەو مەوزوعە دابخە.", lock=False),
            "تکایە ئەو بابەتە دابخە.")
        self.assertEqual(
            self.norm("ئەم دوو ڕۆژە هەواکە زۆر تەپوتۆزە.",
                      lock=False),
            "ئەم دوو ڕۆژە هەواکە زۆر پڕە لە تۆز.")
        # Negatives: idiom-row contexts keep مەوزوعە so
        # protect_idioms still matches واز لەم/باسی ئەم rows.
        for kept in ("واز لەم مەوزوعە بهێنە.",
                     "باسی ئەم مەوزوعە بکەین.",
                     "واز لەو مەوزوعە بهێنە."):
            self.assertEqual(self.norm(kept, lock=False), kept)

    def test_qufl_chawi_besharm_silf(self):
        # قوفڵ داوە -> داخراوە protect-safe unit; the source
        # guard restores "locked" in English output.
        normalized, restorations = bot._normalize_colloquial(
            "دڵنیابە کە غازەکەت کوژاندووەتەوە و دەرگاکەت "
            "قوفڵ داوە.")
        self.assertEqual(restorations, {})
        self.assertEqual(
            normalized,
            "دڵنیا بە کە غازەکەت کوژاندووتەوە و دەرگاکەت "
            "داخراوە.")
        self.assertEqual(
            bot._source_post_fixes(
                "make sure your door is closed.",
                "دڵنیابە دەرگاکەت قوفڵ داوە."),
            "make sure your door is locked.")
        self.assertEqual(
            self.norm("دەرگاکە قوفڵ بدە.", lock=False),
            "دەرگاکە بە کلیل دایبخە.")
        _n, restorations = bot._normalize_colloquial(
            "چاوی منیت، هەر شتێکت پێویست بوو بێ شەرم پێم "
            "بڵێ.")
        self.assertEqual(list(restorations.values()),
                         ["You are very dear to me"])
        self.assertIn("بەبێ دوودڵی پێم بڵێ", _n)
        self.assertEqual(
            self.norm("سەیارەکە هەر سلف لێئەدات و هەڵنابێت.",
                      lock=False),
            "سەیارەکە هەر ستارت دەدات بەڵام کار ناکات.")
        # Negatives: shameless person, lock noun stay literal.
        self.assertEqual(
            self.norm("پیاوێکی بێ شەرمە.", lock=False),
            "پیاوێکی بێ شەرمە.")
        self.assertEqual(self.norm("قوفڵەکە توندە.", lock=False),
                         "قوفڵەکە توندە.")

    def test_internet_kesha_harkatek(self):
        self.assertEqual(
            self.norm("ئینتەرنێتەکە هەموو پێنج دەقە جارێک "
                      "ئەپچڕێ و ناهێڵێ ئیشەکەم تەواوبکەم.",
                      lock=False),
            # Round 5: پێنج دەقە = five minutes -> خولەک.
            "ئینتەرنێتەکە هەموو پێنج خولەک جارێک دەپچڕێت و "
            "ناهێڵێت کارەکەم تەواو بکەم.")
        self.assertEqual(
            self.norm("هەرکاتێک دەستت کەوت بۆم بنێرەوە.",
                      lock=False),
            "هەرکاتێک پارەکەت دەست کەوت بۆم بنێرەوە.")
        # کێشە نییە survives in output (source guard).
        self.assertIn(
            "No problem",
            bot._source_post_fixes(
                "If you don't have the money, send it whenever "
                "you get it.",
                "ئەگەر پارەکەت پێنییە کێشە نییە، هەرکاتێک "
                "دەستت کەوت بۆم بنێرەوە."))
        self.assertEqual(
            bot._source_post_fixes(
                "No problem, send it whenever you get it.",
                "کێشە نییە، هەرکاتێک دەستت کەوت بینێرە."),
            "No problem, send it whenever you get it.")
        self.assertIn(
            "it disconnects",
            bot._source_post_fixes(
                "Every five minutes He's not gonna let me "
                "finish my job.",
                "هەموو پێنج دەقە جارێک ئەپچڕێ و ناهێڵێ "
                "ئیشەکەم تەواوبکەم."))

    def test_hard2_long_text_embedded(self):
        long_text = (
            "دوێنێ ئەرێ بەتەمای کەی بێیتەوە؟ توخوا ئەو "
            "مەوزوعە دابخە، دەستت خۆشبێ زۆر ماندووبووی، "
            "هەواکە تەپوتۆزە و ئینتەرنێتەکە ئەپچڕێ، بەڵام "
            "کێشە نییە هەرکاتێک دەستت کەوت بۆم بنێرەوە، "
            "دڵنیابە دەرگاکەت قوفڵ داوە.")
        normalized, restorations = bot._normalize_colloquial(
            long_text)
        self.assertNotIn("ئەرێ", normalized)
        self.assertIn("تکایە ئەو بابەتە دابخە", normalized)
        self.assertIn("دەستت خۆش بێت زۆر ماندوو بووی",
                      normalized)
        self.assertIn("هەواکە پڕە لە تۆز", normalized)
        self.assertIn("ئینتەرنێتەکە دەپچڕێت", normalized)
        self.assertIn("کێشە نییە", normalized)
        self.assertEqual(
            list(restorations.values()),
            ["When are you planning to come back"])
        self.assertIn("دڵنیا بە دەرگاکەت داخراوە", normalized)
        # Corrector zero false positives on hard set 2 inputs.
        for sentence in (
                "کاکە بەخوا تەواو بێزاربووم لەم ئینتەرنێتە "
                "هەموو پێنج دەقە جارێک ئەپچڕێ و ناهێڵێ "
                "ئیشەکەم تەواوبکەم.",
                "دەستت خۆشبێ بەڕاستی زۆر ماندووبووی لەگەڵمان، "
                "خوا پاداشتت بداتەوە.",
                "چاوی منیت، هەر شتێکت پێویست بوو بێ شەرم "
                "پێم بڵێ با بۆت جێبەجێ بکەم."):
            self.assertFalse(
                core.correct_sorani(sentence).changed, sentence)


class TestEnCkbRound4_20261229(unittest.TestCase):
    """en->ckb glossary + post fixes: punctuation, charger,
    swamped/free/traffic/last part/weekend/appreciate/all day,
    get-home person flips. Standalone + embedded + negatives."""

    def test_glossary_preprocess(self):
        pre = bot._en_ckb_preprocess
        self.assertEqual(
            pre("I forgot my charger at the office."),
            "I forgot my battery charger at the office.")
        self.assertEqual(
            pre("Sorry, I've been swamped with work all day."),
            "Sorry, I've been very busy with work all day.")
        self.assertEqual(
            pre("Grab coffee if you're free."),
            "Grab coffee if you have time.")
        self.assertEqual(
            pre("Just stuck in traffic right now."),
            "Just delayed in traffic right now.")
        self.assertEqual(
            pre("I didn't catch the last part."),
            "I didn't catch the final part.")
        self.assertEqual(
            pre("Thanks, I really appreciate your help."),
            "Thanks, I am very grateful for your help.")
        # Negatives: free/freedom/traffic alone untouched.
        for kept in ("The bird is free.", "Freedom matters.",
                     "Traffic is bad today.",
                     "The last train left."):
            self.assertEqual(pre(kept), kept)

    def test_post_punctuation(self):
        post = bot._en_ckb_post_fixes
        self.assertEqual(
            post("دەتوانیت قسە بکەیت؟? باشە،، سوپاس..",
                 "Can you speak? OK, thanks."),
            "دەتوانیت قسە بکەیت؟ باشە، سوپاس.")
        self.assertEqual(post("باشە؟؟", "OK??"), "باشە؟")
        # Ellipsis and decimals survive.
        self.assertEqual(post("چاوەڕێ بکە...", "Wait..."),
                         "چاوەڕێ بکە...")

    def test_post_source_gated(self):
        post = bot._en_ckb_post_fixes
        self.assertEqual(
            post("شاردەرەکەم لە نووسینگادا لەبیرم چوو.",
                 "I forgot my charger at the office."),
            "بارگاویکەرەوەکەم لە نووسینگەکەدا لەبیرم چوو.")
        self.assertEqual(
            post("لەم هەفتەیەدا کەشوهەوا ساردتر دەبێت.",
                 "Colder this weekend."),
            "ئەم کۆتایی هەفتەیە کەشوهەوا ساردتر دەبێت.")
        self.assertEqual(
            post("هەموو ڕۆژێک سەرقاڵ بووم.",
                 "Busy with work all day."),
            "هەموو ڕۆژەکە سەرقاڵ بووم.")
        # Every day keeps ڕۆژێک.
        self.assertEqual(
            post("هەموو ڕۆژێک سەرقاڵم.", "Busy every day."),
            "هەموو ڕۆژێک سەرقاڵم.")
        self.assertEqual(
            post("بەشی ڕابردووم تێ نەگات.",
                 "I didn't catch the last part."),
            "لە بەشی کۆتایی تێنەگەیشتم.")
        self.assertEqual(
            post("کاتێک بە سەلامەتی گەیشتویتەوە ماڵم "
                 "ئاگادار بکە.",
                 "Let me know once you get home safely."),
            "کاتێک بە سەلامەتی گەیشتیتەوە ماڵەوە ئاگادارم "
            "بکەرەوە.")
        self.assertEqual(
            post("پاتریەکەم لە نووسینگەکەدا لەبیرم چوو.",
                 "I forgot my charger at the office."),
            "بارگاویکەرەوەکەم لە نووسینگەکەدا لەبیرم چوو.")
        self.assertEqual(
            post("ئێستا لە هاتووچۆدا دواکەوتووە.",
                 "Just stuck in traffic right now."),
            "ئێستا لە هاتووچۆدا دواکەوتووم.")
        self.assertEqual(
            post("بەشی کۆتاییم تێنەگەیشتم.",
                 "I didn't catch the last part."),
            "لە بەشی کۆتایی تێنەگەیشتم.")
        self.assertEqual(
            bot._source_post_fixes(
                "The air is so heavy these two days.",
                "هەواکە زۆر تەپوتۆزە."),
            "The air is very dusty these two days.")
        # Negatives: no source gate, no rewrite.
        self.assertEqual(
            post("ماڵم گەورەیە.", "My house is big."),
            "ماڵم گەورەیە.")
        self.assertEqual(
            post("لەم هەفتەیەدا دێم.", "I come this week."),
            "لەم هەفتەیەدا دێم.")

    def test_en_ckb_long_text_embedded(self):
        out = bot._en_ckb_post_fixes(
            "ببورە بۆ وەڵامی درەنگ؟? هەموو ڕۆژێک سەرقاڵ "
            "بووم، شاردەرەکەم لە نووسینگادا لەبیر چوو، "
            "لەم هەفتەیەدا ساردتر دەبێت.",
            "Sorry for the late reply, swamped with work "
            "all day, forgot my charger at the office, "
            "colder this weekend.")
        self.assertNotIn("؟?", out)
        self.assertIn("هەموو ڕۆژەکە", out)
        self.assertIn("بارگاویکەرەوەکەم", out)
        self.assertIn("نووسینگەکەدا", out)
        self.assertIn("ئەم کۆتایی هەفتەیە", out)


class TestNormalizerRound5_20261229(unittest.TestCase):
    """Round 5 hard set 3: گەورەمەکە negation, بێتاقەت fed up,
    حەزم لە هیچ نییە, بە کەڵکی...نایەت fit, دە دەقە minutes,
    سەرەگرتن queue, فریا ناکەوین in time, با...ببەین take
    with us, چاوەڕێ negation, خزمەتگوزاری خاوە slow service,
    Had torn fragment. Standalone + embedded + negatives."""

    def norm(self, text, lock=True):
        return bot._normalize_colloquial(text, lock_idioms=lock)

    def test_negation_and_words(self):
        self.assertEqual(
            self.norm("کاکە ئەونە مەسەلەکە گەورەمەکە، شتێکی "
                      "ئاسانە بە دە دەقە حەل ئەبێت.",
                      lock=False)[0],
            "کاکە ئەوەندە بابەتەکە گەورەی مەکە، شتێکی "
            "ئاسانە بە دە خولەک حەل دەبێت.")
        self.assertEqual(
            self.norm("ئەگەر نایەیت با بە تەنیا بڕۆم و "
                      "چاوەڕێنەکەم.", lock=False)[0],
            "ئەگەر نایەیت بە تەنیا دەڕۆم و چاوەڕێ ناکەم.")
        # Negatives: دەقە without a numeral (a text) and a
        # correct گەورەی مەکە stay untouched.
        for kept in ("ئەم دەقە درێژە.",
                     "بابەتەکە گەورەی مەکە.",
                     "با بە تەنیا بڕۆم."):
            self.assertEqual(self.norm(kept, lock=False)[0], kept)

    def test_idiom_locks(self):
        normalized, restorations = self.norm(
            "وەڵاهی ئەمشەو زۆر بێتاقەتم، حەزم لە هیچ شتێک "
            "نییە تەنها ئەمەوێ بخەوم.")
        self.assertEqual(
            sorted(restorations.values()),
            ["I don't feel like anything",
             "I'm really fed up"])
        self.assertIn("دەمەوێت بخەوم", normalized)
        normalized, restorations = self.norm(
            "ئەرێ کاکە ئەم سەرەگرتنە کەی تەواو ئەبێت؟ "
            "هەموو شتێک لە دەست چووە و فریا ناکەوین.")
        self.assertEqual(
            sorted(restorations.values()),
            ["this queue", "we won't make it in time"])
        # Negative: فریای + object is a different construction
        # (didn't get to eat) and must not lock.
        _n, restorations = self.norm(
            "فریای نان خواردن نەکەوتووم.")
        self.assertEqual(restorations, {})

    def test_unit_rewrites(self):
        self.assertEqual(
            self.norm("برادەر ئەم پێڵاوە بە کەڵکی لەپێکردن "
                      "نایەت، هەر لە یەکەم ڕۆژەوە دڕاوە.",
                      lock=False)[0],
            "هاوڕێ ئەم پێڵاوە بۆ لەپێکردن شیاو نییە، هەر "
            "لە یەکەم ڕۆژەوە دڕاوە.")
        self.assertEqual(
            self.norm("وا دیارە بارانێکی بەخوڕ ئەبارێت با "
                      "چەترەکان ببەین.", lock=False)[0],
            "وا دیارە بارانێکی زۆر بەهێز دەبارێت با "
            "چەترەکان لەگەڵ خۆمان ببەین.")
        self.assertEqual(
            self.norm("خواردنەکانی خۆشن بەس "
                      "خزمەتگوزارییەکەیان کەمێک خاوە.",
                      lock=False)[0],
            "خواردنەکانی خۆشن بەڵام خزمەتگوزارییەکەیان "
            "کەمێک هێواشە.")
        self.assertEqual(
            self.norm("خۆزگە پێشتر قسەم لەگەڵ کردبایە.",
                      lock=False)[0],
            "خۆزگە پێشتر قسەم کردبایە.")
        self.assertEqual(
            self.norm("بەخوا لە بیرم چووبوو کلیلەکان بهێنم.",
                      lock=False)[0],
            "سوێند بەخوا لە بیرم چووبوو کلیلەکان لەگەڵ "
            "خۆم بهێنم.")
        # Negatives: destination با...ببەین بۆ, slow person,
        # قسەی لەگەڵ کرد (with object sense) stay.
        for kept in ("با کتێبەکە ببەین بۆ ماڵەوە.",
                     "ئەو کەسە کەمێک خاوە.",
                     "قسەی لەگەڵ هاوڕێکەی کرد."):
            self.assertEqual(self.norm(kept, lock=False)[0], kept)

    def test_had_torn_post_fix(self):
        self.assertEqual(
            bot._general_structure_fixes(
                "Dude, this shoe isn't fit to wear, from "
                "day one. Had torn.",
                "ئەم پێڵاوە لە یەکەم ڕۆژەوە دڕاوە."),
            "Dude, this shoe isn't fit to wear, from "
            "day one. It has been torn.")
        # Negative: no دڕاو in source, real past perfect stays.
        self.assertEqual(
            bot._general_structure_fixes(
                "He had torn the letter.",
                "نامەکەی دڕاندبوو."),
            "He had torn the letter.")

    def test_long_text_embedded(self):
        normalized, restorations = self.norm(
            "کاکە ئەونە مەسەلەکە گەورەمەکە و زۆر بێتاقەتم، "
            "ئەم سەرەگرتنە درێژە و فریا ناکەوین، بارانێکی "
            "بەخوڕ ئەبارێت با چەترەکان ببەین.")
        self.assertIn("بابەتەکە گەورەی مەکە", normalized)
        self.assertIn("چەترەکان لەگەڵ خۆمان ببەین", normalized)
        self.assertEqual(
            sorted(restorations.values()),
            ["I'm really fed up", "this queue",
             "we won't make it in time"])


class TestRound6_20261229(unittest.TestCase):
    """Round 6: فریا corrector FP, hard3 #3 shoe, Batch 339
    (indefinite quoted quotes, spent-from fund, its its),
    hard set 4 (قۆڕ/قست FPs, greet/world, nonsense, afternoon,
    grateful, voice cutting out, installments)."""

    def norm(self, text, lock=True):
        return bot._normalize_colloquial(text, lock_idioms=lock)

    def test_friya_corrector_zero_fp(self):
        for kept in (
                "هەموو شتێک لە دەست چووە و فریا ناکەوین.",
                "فریا دەکەوین.", "فریا کەوتین.",
                "فریا ناکەوم.", "فریای نانخواردن نەکەوتووم.",
                "فریای گەشتەکە کەوتین."):
            corr = core.correct_sorani(kept)
            self.assertEqual(corr.text, kept, kept)
            self.assertFalse(corr.meaningful, kept)

    def test_qorr_qist_corrector_zero_fp(self):
        for kept in ("بەسە ئیتر قسەی قۆڕ مەکە.",
                     "مانگی داهاتوو بە دوو قست بیگەڕێنەرەوە."):
            corr = core.correct_sorani(kept)
            self.assertEqual(corr.text, kept, kept)
            self.assertFalse(corr.meaningful, kept)

    def test_shoe_address_fragment(self):
        src = ("برادەر ئەم پێڵاوە بە کەڵکی لەپێکردن نایەت، "
               "هەر لە یەکەم ڕۆژەوە دڕاوە.")
        self.assertEqual(
            bot._general_structure_fixes(
                "This shoe is not suitable for wear, since "
                "the first day. It has been torn.", src),
            "Friend, this shoe isn't fit to wear; it tore "
            "right on the first day.")
        # Negatives: subject برادەرەکەم, separate torn sentence.
        self.assertEqual(
            bot._general_structure_fixes(
                "My friend came yesterday.",
                "برادەرەکەم دوێنێ هات."),
            "My friend came yesterday.")
        self.assertEqual(
            bot._general_structure_fixes(
                "It was torn. He left.",
                "دڕاوە. ڕۆیشت."),
            "It was torn. He left.")

    def test_batch339_general(self):
        self.assertEqual(
            bot._general_post_fixes(
                'no "garnishment notice" there and no '
                '"rekey" is needed',
                "هیچ «garnishment notice»ـیەک و هیچ "
                "«rekey»ـیەک"),
            "no garnishment notice there and no rekey "
            "is needed")
        # Indefinite ـیەک locks as a plain noun placeholder.
        protected, placeholders = bot._pipeline_preprocess(
            "هیچ «rekey»ـیەک پێویست نییە")
        self.assertEqual(list(placeholders.values()), ["rekey"])
        self.assertNotIn("rekey", protected)
        # Definite/utterance quotes stay.
        self.assertEqual(
            bot._general_post_fixes(
                'said "With pleasure" that the "limiter" '
                "would not stop",
                "گوتی «بە چاوان» کە «limiter»ـەکە ناوەستێت"),
            'said "With pleasure" that the "limiter" '
            "would not stop")
        self.assertEqual(
            bot._general_post_fixes(
                "no amount of money will be spent on the "
                "insurance fund",
                "هیچ بڕە پارەیەک لە «insurance fund»ـەکەوە "
                "خەرج ناکرێت"),
            "no amount from the insurance fund will be "
            "spent")
        # Spending on a project (no fund/خەرج) stays.
        self.assertEqual(
            bot._general_post_fixes(
                "money will be spent on the project",
                "پارە لە پڕۆژەکەدا سەرف دەکرێت"),
            "money will be spent on the project")
        self.assertEqual(
            bot._general_post_fixes(
                "its its gain drift still continued",
                "«its gain drift»ـەکەی هێشتا بەردەوام بوو"),
            "its gain drift still continued")

    def test_hard4_normalizer(self):
        normalized, restorations = self.norm(
            "بۆچی هێندە لووتبەرزی ئەکەیت و سەلامیش "
            "ناکەیت؟ کاکە دنیا هیچ ناهێنێت بەخوا.")
        self.assertIn("سڵاویشم لێ ناکەیت", normalized)
        self.assertIn("هاوڕێ", normalized)
        self.assertEqual(list(restorations.values()),
                         ["the world is worth nothing"])
        normalized, restorations = self.norm(
            "سەبر بگرە هێشتا زووە، وەڵاممان ئەدەنەوە.")
        self.assertIn("وەڵاممان دەدەنەوە", normalized)
        self.assertEqual(list(restorations.values()),
                         ["be patient"])
        normalized, restorations = self.norm(
            "قسەی قۆڕ مەکە، دەست هەڵگرە لەم کارە "
            "بێمانایە.")
        self.assertIn("واز لەم کارە بێمانا بهێنە", normalized)
        self.assertEqual(list(restorations.values()),
                         ["stop talking nonsense"])
        self.assertEqual(
            self.norm("ئەگەر حەزئەکەیت با عەسر بچینە "
                      "سەیرانێکی خێرا.", lock=False)[0],
            "ئەگەر حەز دەکەیت با دوای نیوەڕۆ بچین بۆ "
            "سەیرانێکی خێرا.")
        self.assertEqual(
            self.norm("تۆ نەبایت ئەم ئیشە هەرگیز "
                      "تەواونەدەبوو، زۆر مەمنونتم.",
                      lock=False)[0],
            "ئەگەر تۆ نەبوویتایە ئەم کارە هەرگیز تەواو "
            "نەدەبوو، زۆر سوپاسگوزارم.")
        self.assertEqual(
            self.norm("خۆت ماندوومەکە، دڵی "
                      "ساردبووەتەوە.", lock=False)[0],
            "خۆت ماندوو مەکە، دڵی سارد بووەتەوە.")
        normalized, restorations = self.norm(
            "دەنگت ئەپچڕێ، شەبەکەی باش بێت.")
        self.assertIn("هێڵەکەی باش بێت", normalized)
        self.assertEqual(list(restorations.values()),
                         ["your voice keeps cutting out"])
        self.assertEqual(
            self.norm("بە دوو قست بیگەڕێنەرەوە.",
                      lock=False)[0],
            "بە دوو قیست بیگەڕێنەرەوە.")
        # Negatives: سەلام safety, real mud قوڕ, قسە words.
        for kept in ("سەلامەتی گرنگە.",
                     "قوڕەکە لە زەویەکەدایە.",
                     "قسەکەت ڕاستە."):
            self.assertEqual(self.norm(kept, lock=False)[0],
                             kept)

    def test_hard4_post_and_embedded(self):
        self.assertEqual(
            bot._source_post_fixes(
                "Why are you so arrogant and not safe? "
                "The world cannot swear by anything.",
                "سەلامیش ناکەیت؟ کاکە دنیا هیچ ناهێنێت "
                "بەخوا."),
            "Why are you so arrogant and don't even "
            "greet me? Friend, I swear to God, the world "
            "is worth nothing.")
        self.assertEqual(
            bot._source_post_fixes(
                "Your voice is loud and I don't know what "
                "you're talking about, it's a good night.",
                "دەنگت ئەپچڕێ و هیچ تێناگەم چی ئەڵێیت، "
                "شەبەکەی باش بێت."),
            "Your voice keeps cutting out and I can't "
            "understand what you're saying, the signal "
            "is good.")
        self.assertEqual(
            bot._source_post_fixes(
                "pay it back in two words next month",
                "مانگی داهاتوو بە دوو قست بیگەڕێنەرەوە"),
            "pay it back in two installments next month")
        # Final-rerun residuals + normalized-quote source.
        self.assertEqual(
            bot._general_post_fixes(
                'no "rekey" is needed',
                'هیچ "rekey"ـیەک پێویست نییە'),
            "no rekey is needed")
        self.assertEqual(
            bot._source_post_fixes(
                "Be patient is still too early, if we "
                "answer tonight.",
                "سەبر بگرە هێشتا زووە، وەڵاممان ئەدەنەوە "
                "ئەمشەو."),
            "Be patient, it's still too early, if they "
            "answer us tonight.")
        self.assertEqual(
            bot._source_post_fixes(
                "If you go there. Like before he talks, "
                "don't bother, he's cold.",
                "ئەگەر بۆی ئەچیت وەک جاران بێتە قسە، "
                "خۆت ماندوومەکە، دڵی ساردبووەتەوە."),
            "If you think he will talk like before, "
            "don't tire yourself; his heart has gone cold.")
        self.assertEqual(
            bot._source_post_fixes(
                "pay it back in two boxes",
                "بە دوو قست بیگەڕێنەرەوە"),
            "pay it back in two installments")
        # Negative: real two words / good night stay.
        self.assertEqual(
            bot._source_post_fixes(
                "say it in two words, good night",
                "بە دوو قسە بیڵێ، شەوباش"),
            "say it in two words, good night")
        # Long-text embedded corrector + normalizer.
        corr = core.correct_sorani(
            "قسەی قۆڕ مەکە و فریا ناکەوین، بە دوو قست "
            "بیگەڕێنەرەوە.")
        self.assertFalse(corr.meaningful)
        normalized, restorations = self.norm(
            "سەبر بگرە و دەنگت ئەپچڕێ، دنیا هیچ "
            "ناهێنێت.")
        self.assertEqual(
            sorted(restorations.values()),
            ["be patient", "the world is worth nothing",
             "your voice keeps cutting out"])


class TestRound7_20261229(unittest.TestCase):
    """Round 7: hard4 review (بۆی ئەچیت think, weather
    present perfect, سەیران outing, یان نا, greet me,
    slipped out, imperative pay back), Batch 340 protest,
    hard set 5 idioms + corrector FPs."""

    def norm(self, text, lock=True):
        return bot._normalize_colloquial(text, lock_idioms=lock)

    def test_corrector_zero_fp(self):
        for kept in ("ئەم پڕۆژەیە سەرەگرێ.",
                     "تا لە کاتی خۆیدا بگەمە لات.",
                     "کەمێک بۆم بووەستە."):
            corr = core.correct_sorani(kept)
            self.assertEqual(corr.text, kept, kept)
            self.assertFalse(corr.meaningful, kept)

    def test_boy_achit_think(self):
        self.assertIn("پێت وایە کە وەک جاران",
                      self.norm("ئەگەر بۆی ئەچیت وەک جاران "
                                "بێتە قسە.", lock=False)[0])
        self.assertIn("پێم وایە",
                      self.norm("بۆی دەچم سبەی بێت.",
                                lock=False)[0])
        # Negatives: imperative go to him, بۆ destination.
        self.assertEqual(self.norm("بۆی بچۆ بۆ ماڵەکەی.",
                                   lock=False)[0],
                         "بۆی بچۆ بۆ ماڵەکەی.")
        self.assertEqual(
            bot._source_post_fixes(
                "If you think so. Like before he talks, "
                "don't bother, he's cold.",
                "ئەگەر بۆی ئەچیت وەک جاران بێتە قسە، "
                "خۆت ماندوومەکە، دڵی ساردبووەتەوە."),
            "If you think he will talk like before, "
            "don't tire yourself; his heart has gone cold.")

    def test_weather_present_perfect_seiran(self):
        normalized, restorations = self.norm(
            "کەشوهەواکە وا خۆش بووەتەوە، با عەسر بچینە "
            "سەیرانێکی خێرا.")
        self.assertIn("ئێستا خۆش بووە", normalized)
        self.assertEqual(list(restorations.values()),
                         ["a quick outing"])
        self.assertEqual(
            bot._source_post_fixes(
                "The weather was nice, let's go on a "
                "quick trip.",
                "کەشوهەواکە وا خۆش بووەتەوە، با بچینە "
                "سەیرانێکی خێرا."),
            "The weather has turned nice, let's go on a "
            "quick outing.")
        # Negatives: plain past, real tour.
        self.assertEqual(
            bot._source_post_fixes(
                "The weather was nice yesterday.",
                "کەشوهەواکە دوێنێ خۆش بوو."),
            "The weather was nice yesterday.")
        self.assertEqual(self.norm("گەشتێکی خێرا دەکەین.",
                                   lock=False)[0],
                         "گەشتێکی خێرا دەکەین.")

    def test_yan_na_greet_slipped_payback(self):
        self.assertEqual(
            bot._source_post_fixes(
                "let's see if they answer us tonight.",
                "با بزانین ئەمشەو وەڵاممان ئەدەنەوە یان نا."),
            "let's see if they answer us tonight or not.")
        self.assertIn("سڵاویشم لێ ناکەیت",
                      self.norm("بۆچی سەلامیش ناکەیت؟",
                                lock=False)[0])
        self.assertEqual(
            bot._source_post_fixes(
                "Why are you so arrogant and do not "
                "greet me?",
                "بۆچی لووتبەرزی ئەکەیت و سەلامیش ناکەیت؟"),
            "Why are you so arrogant and don't even "
            "greet me?")
        # Negative: greet him stays.
        self.assertEqual(self.norm("سەلامی لێ ناکەیت.",
                                   lock=False)[0],
                         "سەلامی لێ ناکەیت.")
        normalized, restorations = self.norm(
            "بەس ئەو قسەیە لە دەمم دەرچوو.")
        self.assertEqual(list(restorations.values()),
                         ["it just slipped out"])
        self.assertEqual(
            bot._source_post_fixes(
                "but it came out of my mouth.",
                "بەس ئەو قسەیە لە دەمم دەرچوو."),
            "but it just slipped out.")
        self.assertEqual(
            bot._source_post_fixes(
                "next month you'll have to pay it back "
                "in two installments.",
                "مانگی داهاتوو بە دوو قست بیگەڕێنەرەوە."),
            "next month pay it back in two installments.")
        # Negative: real obligation keeps you'll have to.
        self.assertEqual(
            bot._source_post_fixes(
                "you'll have to pay it back.",
                "دەبێت بیگەڕێنەرەوە."),
            "you'll have to pay it back.")

    def test_batch340_protest(self):
        self.assertEqual(
            bot._general_post_fixes(
                "no protest will be treated",
                "هیچ «protest»ـێکیش چارەسەر ناکرێت"),
            "no protest will be resolved")
        self.assertEqual(
            bot._general_post_fixes(
                "no patient will be treated",
                "نەخۆشەکە چارەسەر ناکرێت"),
            "no patient will be treated")

    def test_hard5(self):
        normalized, restorations = self.norm(
            "دڵم ئەکەوێتە سەر دووسەد کاتێک بە سەیارەکە "
            "ئەوەندە خێرا ئاژۆیت، کەمێک هێواشبە.")
        self.assertEqual(list(restorations.values()),
                         ["my heart races"])
        self.assertIn("لێدەخوڕیت", normalized)
        self.assertIn("سەرکەوتوو دەبێت",
                      self.norm("ئەم پڕۆژەیە سەرەگرێ؟",
                                lock=False)[0])
        self.assertIn("چاوەڕێیان دەکەم",
                      self.norm("چاوم لەسەر ڕێیە.",
                                lock=False)[0])
        self.assertIn("هیچ هەواڵێک نییە",
                      self.norm("هیچ خەبەرێک نییە.",
                                lock=False)[0])
        self.assertEqual(
            bot._source_post_fixes(
                "Forgive us these foolish things.",
                "کاکە وازیلێبهێنە، ئەو قسانە بەتاڵن و "
                "تەنها بۆ ئەوەیە توڕەمان بکەن."),
            "Drop it, those words are meaningless and "
            "are only meant to make us angry.")
        self.assertEqual(
            bot._source_post_fixes(
                "Why do you do it every time? Fuss and "
                "you're messing it up.",
                "بۆچی هەموو جارێک ئەیکەیت بە هەرا و "
                "مەسەلەکە لە خۆت تێکئەدەیت؟"),
            "Why do you make a fuss every time and "
            "mess it up for yourself?")
        self.assertEqual(
            bot._source_post_fixes(
                "Wait a minute, I'm going to get off "
                "my camera now.",
                "کەمێک بۆم بووەستە ئێستا لە قادرمەکان "
                "دێمەخوارەوە، یەک دەقە زیاتر ناخایەنێت."),
            "Wait for me a bit, I'm coming down the "
            "stairs now; it won't take more than a "
            "minute.")
        # Long-text embedded corrector zero FP.
        corr = core.correct_sorani(
            "ئەم پڕۆژەیە سەرەگرێ، کەمێک بۆم بووەستە تا "
            "بگەمە لات.")
        self.assertFalse(corr.meaningful)

    def test_batch341_arbitration(self):
        self.assertEqual(
            bot._general_post_fixes(
                "no arbitration will be treated",
                "هیچ «arbitration»ـێکیش چارەسەر ناکرێت"),
            "no arbitration will be resolved")
        self.assertEqual(
            bot._general_post_fixes(
                "the wound will be treated", "برینەکە چارەسەر دەکرێت"),
            "the wound will be treated")

    def test_hard6(self):
        normalized, restorations = self.norm(
            "کاکە خۆت مەدزەرەوە و ڕاستەوخۆ پێم بڵێ، بۆچی "
            "هەموو جارێک قسەکە ئەپێچیتەوە؟")
        self.assertEqual(
            list(restorations.values()),
            ["don't dodge the question",
             "you beat around the bush"])
        self.assertIn("توڕە بوو", self.norm(
            "لە خۆوە تۆڕەبوو و دەستیکرد بە هاوارهاوار.",
            lock=False)[0])
        self.assertIn("گوێت لە من گرتبا", self.norm(
            "ئەگەر کاتی خۆی گوێت لێگرتبام.", lock=False)[0])
        self.assertIn("ئەو کاتە", self.norm(
            "ئەگەر کاتی خۆی گوێت لێگرتبام.", lock=False)[0])
        self.assertIn("چاوپێکەوتنەکەی", self.norm(
            "مەوعیدەکەی سبەینێ لەبیرمەکە.", lock=False)[0])
        self.assertIn("خەمت نەبێت", self.norm(
            "بێخەم بە خۆم چاوێکی پێدا ئەخشێنمەوە.",
            lock=False)[0])
        normalized, restorations = self.norm(
            "ناکرێت بە دەستبەتاڵی بچین بۆ ماڵیان.")
        self.assertEqual(list(restorations.values()),
                         ["empty-handed"])
        self.assertEqual(
            bot._source_post_fixes(
                "Friend, my friend, if you had listened to me",
                "برادەر ئەگەر گوێت لێگرتبام"),
            "Friend, if you had listened to me")
        self.assertEqual(
            bot._source_post_fixes(
                "Please do not forget the interview tomorrow, "
                "if we follow our pattern.",
                "مەوعیدەکەی سبەینێ لەبیرمەکە، ئەگەر "
                "دوابکەوین نۆرەمان ئەفەوتێت."),
            "Please do not forget the appointment tomorrow, "
            "if we're late, we'll miss our turn.")
        # Corrector zero FP: گەرمایە is correct, never گەرمیە.
        corr = core.correct_sorani(
            "بەخوا چیتر بەرگەی ئەم گەرمایە ناگرم، دوو ڕۆژە "
            "سپلیتەکە تێکچووە.")
        self.assertFalse(corr.meaningful)
        self.assertIn("گەرمایە", corr.text)

    def test_hard6_review_fixes(self):
        self.assertEqual(
            bot._source_post_fixes(
                "Dude, don't dodge the question and tell me "
                "straight, why every time you beat around "
                "the bush?",
                "کاکە خۆت مەدزەرەوە، بۆچی هەموو جارێک قسەکە "
                "ئەپێچیتەوە؟"),
            "Dude, don't dodge the question and tell me "
            "straight, why do you beat around the bush "
            "every time?")
        self.assertIn("بەبێ هۆکار", self.norm(
            "لە خۆوە تۆڕەبوو.", lock=False)[0])
        self.assertEqual(
            bot._source_post_fixes(
                "My dear Don't give up, there's only a few "
                "steps to reach your goal and your efforts "
                "will be productive.",
                "قوربانت بم کۆڵ مەدە، تەنها هەنگاوێکی کەم "
                "ماوە و ماندووبوونەکەت بەرهەمی هەبێت."),
            "My dear, don't give up, there's only a small "
            "step left to reach your goal and your efforts "
            "will pay off.")
        self.assertEqual(
            bot._source_post_fixes(
                "I swear I can't take this heat anymore, "
                "it's been two days. The AC is broken and "
                "nobody comes to fix it.",
                "دوو ڕۆژە سپلیتەکە تێکچووە و کەس نایەت "
                "چاکیبکاتەوە."),
            "I swear I can't take this heat anymore, the AC "
            "has been broken for two days and nobody is "
            "coming to fix it.")

    def test_batch343_litigation_hard7(self):
        self.assertEqual(
            bot._general_post_fixes(
                "no litigation will be treated",
                "هیچ «litigation»ـێکیش چارەسەر ناکرێت"),
            "no litigation will be resolved")
        normalized, restorations = self.norm(
            "کاکە دەست هەڵگرە لەم توڕەیییە، بە هەڵچوون هیچ "
            "کێشەیەک حەل نابێت و تەنها خۆت ئەخۆیتەوە.")
        self.assertEqual(
            list(restorations.values()),
            ["let go of this anger",
             "you're only hurting yourself"])
        corr = core.correct_sorani(
            "کاکە دەست هەڵگرە لەم توڕەیییە، بە هەڵچوون هیچ "
            "کێشەیەک حەل نابێت. سەیرکە ئەگەر لەسەر ئەم حاڵە "
            "بەردەوام بیت باش نابێت.")
        self.assertFalse(corr.meaningful)
        self.assertEqual(
            bot._source_post_fixes(
                "Friend, the guy's friend is very is a "
                "spendthrift, although he earns before the "
                "end of the month.",
                "برادەر ئەو پیاوە زۆر دەستبڵاوە، پێش سەری "
                "مانگ هەمووی سەرف ئەکات."),
            "Friend, that man is a real spendthrift; he "
            "spends everything he earns before the end of "
            "the month.")

    def test_batch344_settlement_charge(self):
        self.assertEqual(
            bot._general_post_fixes(
                "no settlement will be treated",
                "هیچ «settlement»ـێک چارەسەر ناکرێت"),
            "no settlement will be resolved")
        out, leaks = bot._pipeline_postprocess(
            "If the bank is not reloaded, no loads of the "
            "switchyard bay remain.", {},
            "ئەگەر بانکەکە بارگاوی نەکرێتەوە، هیچ "
            "بارگاوییەک نامێنێتەوە")
        self.assertIn("recharged", out)
        self.assertIn("no charge in the switchyard bay", out)
        self.assertEqual(leaks, [])

    def test_batch345_variants_en_ckb2(self):
        self.assertTrue(bot._pipeline_applicable(
            "ئەگەر لە ڕێکەوتی ٢٠٢٨/١٢/١٩ کاژێر ١٢:١٥ "
            "«core gateway»ـەکە نیشانی نەدا، ئەندازیارەکە "
            "گوتی «بە خۆشحاڵییەوە» هیچ «reindex»ـێک "
            "پێویست نەبووە."))
        self.assertEqual(
            bot._general_post_fixes(
                "does not display any discovery order",
                "هیچ «discovery order»ـێک دەرناکات"),
            "does not issue any discovery order")
        self.assertEqual(
            bot._en_ckb_post_fixes(
                "تکایە چاودێری بکە کڵاوەکەم لە کاتی بردنی "
                "قەڵایەکی ئاودا.",
                "Please keep an eye on my bag while I go "
                "grab a bottle of water."),
            "تکایە چاودێری جانتاکەم بکە کاتێک دەچم "
            "بوتڵێک ئاو دەهێنم.")
        self.assertEqual(
            bot._source_post_fixes(
                "there were no warning tag in the "
                "inspection bay.",
                "هیچ «warning tag»ـێک لە «inspection bay»"
                "ـەکەدا نەمابوو."),
            "there was no warning tag left in the "
            "inspection bay.")

    def test_batch346_en_ckb2_fixes(self):
        self.assertEqual(
            bot._general_post_fixes(
                "no rebuttal will be treated",
                "هیچ «rebuttal»ـێکیش چارەسەر ناکرێت"),
            "no rebuttal will be resolved")
        self.assertEqual(
            bot._en_ckb_post_fixes(
                "من کەمێک دواکەوتووم، بۆیە با کۆبوونەوەکە "
                "بە نیو کاتژمێر دواخەین.",
                "I'm running a bit behind schedule, so "
                "let's push the meeting back by half an hour."),
            "من کەمێک دواکەوتووم، بۆیە با کۆبوونەوەکە "
            "نیو کاتژمێر دوابخەین.")
        self.assertEqual(
            bot._en_ckb_post_fixes(
                "دەمویست پەیوەندیت پێ بکەم کاتێک پەیامەکەت "
                "هاتە سەر شاشەم.",
                "I was about to call you when your message "
                "popped up on my screen."),
            "خەریک بوو پەیوەندیت پێوە بکەم کاتێک "
            "پەیامەکەت هاتە سەر شاشەم.")
        self.assertEqual(
            bot._en_ckb_preprocess(
                "Don't hesitate to reach out if the app "
                "keeps crashing."),
            "Don't hesitate to contact me if the app "
            "keeps closing unexpectedly.")

    def test_hard8_locks(self):
        normalized, restorations = self.norm(
            "کاکە هێندە دەستدەست مەکە، وەڵا ڕووم نایەت "
            "داوای یارمەتی لێبکەم.")
        self.assertEqual(
            list(restorations.values()),
            ["don't procrastinate", "I'm too embarrassed"])
        self.assertEqual(
            bot._source_post_fixes(
                "If the bank is not detected by the end of "
                "the day, no charge is left.",
                "ئەگەر بانکەکە «recharge» نەکرێتەوە"),
            "If the bank is not recharged by the end of "
            "the day, no charge is left.")

    def test_batch347_article_hard8(self):
        self.assertEqual(
            bot._source_post_fixes(
                "After pinch valve and the limiter were "
                "readjusted, there was no tag.",
                "دوای ئەوەی «pinch valve» و «limiter»ـەکە "
                "دووبارە ڕێکخرانەوە"),
            "After the pinch valve and the limiter were "
            "readjusted, there was no tag.")
        normalized, restorations = self.norm(
            "بێمنەت بە و چاکەی خۆت بکە.")
        self.assertEqual(
            list(restorations.values()),
            ["do good without expecting thanks"])

    def test_easy2_fixes(self):
        self.assertEqual(
            bot._source_post_fixes(
                "Where is the nearest bus station here?",
                "نزیکترین وێستگەی پاس لەم شوێنە کوێیە؟"),
            "Where is the nearest bus stop here?")
        self.assertEqual(
            bot._source_post_fixes(
                "I forgot I'll ask your address.",
                "لەبیرم چوو ناونیشانی شوێنەکەت لێ بپرسم."),
            "I forgot to ask you for the address of the place.")

    def test_easy2_weather(self):
        self.assertEqual(
            bot._source_post_fixes(
                "Today the weather is very warm and sunny.",
                "ئەمڕۆ کەشوهەوا زۆر خۆشە و خۆرەتاوە."),
            "Today the weather is very nice and sunny.")

    def test_batch350_yeklayi(self):
        self.assertEqual(
            bot._source_post_fixes(
                "no appeal will be standardized. No amount "
                "from the restitution fund will be charged.",
                "هیچ «appeal»ـێک یەکلایی ناکرێتەوە، هیچ "
                "بڕێک لە «restitution fund»ـەکە خەرج ناکرێت."),
            "no appeal will be resolved. No amount "
            "from the restitution fund will be spent.")

    def test_hard9_locks(self):
        normalized, restorations = self.norm(
            "تەواو تاقەتم نەماوە، چاوم لە تۆیە.")
        self.assertEqual(
            list(restorations.values()),
            ["I'm completely fed up", "I'm counting on you"])
        self.assertFalse(core.correct_sorani(
            "ئەو بڕیارە هیچ لە بەرژەوەندیی تۆدا نییە.").changed)

    def test_hard9_idiom_meanings(self):
        normalized, restorations = self.norm(
            "هەرچی بە دەمتدا دێت مەیڵێ، لە دەستم دەرچوو.")
        self.assertEqual(
            list(restorations.values()),
            ["it was out of my hands",
             "don't say whatever comes to mind"])

    def test_batch352_tense(self):
        self.assertEqual(
            bot._source_post_fixes(
                "the core switch has not shown that the "
                "serialization latency is not less than 246 "
                "milliseconds, then the engineer said "
                '"With pleasure" that no reindex is needed '
                "and the egress limiter will not stop there. "
                "After the solenoid valve and the limiter "
                "were reconfigured, no tag remained.",
                "نیشانی نەدابێت کە «serialization latency»ـەکە "
                "کەمتر نییە، دووبارە ڕێکخرانەوە"),
            "the core switch did not show that the "
            "serialization latency was not less than 246 "
            "milliseconds, then the engineer said "
            '"With pleasure" that no reindex was needed '
            "and the egress limiter would not stop there. "
            "After the solenoid valve and the limiter "
            "were readjusted, no tag remained.")

    def test_batch353_en3(self):
        self.assertEqual(
            bot._source_post_fixes(
                'the engineer said that "With pleasure" '
                "does not require rebuild and the quota "
                "limiter would not stop there.",
                "ئەندازیارەکە وتی «بە خۆشحاڵییەوە» کە "
                "پێویست بە «rebuild» نییە"),
            'the engineer said "With pleasure" that no '
            "rebuild was needed and the quota limiter "
            "would not stop there.")
        self.assertIn(
            "تەرکیز بکەم",
            bot._en_ckb_post_fixes(
                "هەوڵدەدەم سەرنجڕاکێشم.",
                "I'm trying to concentrate."))

    def test_en3_fixes(self):
        self.assertTrue(bot._pipeline_applicable(
            "ئەگەر لە ڕێکەوتی ٢٠٢٩/٠٢/١١ کاژێر ١٤:٣٠ "
            "«perimeter router»ـەکە نیشانی نەدا، "
            "ئەندازیارەکە بە «بەجوان» گوتی هیچ "
            "«reassociate»ـێک پێویست نییە."))
        self.assertEqual(
            bot._en_ckb_post_fixes(
                "ئایا بتوانیت ڕێنماییم بکەیت بۆ دانانی "
                "ئەم راوترە؟",
                "Could you walk me through how to set up "
                "this router?"),
            "ئایا دەتوانیت ڕێنماییم بکەیت چۆن ئەم "
            "ڕاوتەرە ڕێک بخەم؟")

    def test_hard10_locks(self):
        normalized, restorations = self.norm(
            "خوێنم ئەکوڵێ، مێشکم جام بووە.")
        self.assertEqual(
            list(restorations.values()),
            ["my blood boils", "my mind has gone blank"])
        self.assertFalse(core.correct_sorani(
            "پێویست بە «reassociate»ـکردن نییە.").changed)

    def test_hard10_price(self):
        self.assertIn(
            "we'll buy it somewhere else",
            bot._source_post_fixes(
                "Don't be ashamed and tell him frankly that "
                "the price is too high if he doesn't want "
                "to buy it elsewhere.",
                "شەرم مەکە و بە ڕاشکاوی پێی بڵێ کە ئەم "
                "نرخە زۆرە، ئەگەر ڕازی نەبوو لە شوێنێکی "
                "تر ئەیکڕین."))

    def test_batch356_nawesta(self):
        self.assertIn(
            "would not stop there",
            bot._source_post_fixes(
                "the queue-depth limiter was located there.",
                "«queue-depth limiter»ـەکە لەوێ ناوەستا."))

    def test_easy3_dentist(self):
        self.assertIn(
            "go to the dentist",
            bot._source_post_fixes(
                "Tomorrow morning I have to go to him. "
                "Dentist.",
                "سبەی بەیانی پێویستە بچم بۆ لای پزیشکی ددان."))

    def test_easy3_write_down(self):
        self.assertIn(
            "write down your phone number for me",
            bot._source_post_fixes(
                "Can you write me your phone number?",
                "دەتوانیت ژمارەی تەلەفۆنەکەت بۆم بنووسیت؟"))

    def test_batch358_tatweel_ek(self):
        self.assertFalse(core.correct_sorani(
            "هیچ «signing key»ـەک لە ناو «SafeNetHSM»ـەکەدا "
            "تۆمار ناکرێت.").changed)

    def test_hard11_fixes(self):
        self.assertIn(
            "forget so quickly",
            bot._source_post_fixes(
                "I didn't expect you to remember so soon, "
                "we agreed on everything last night.",
                "چاوەڕێم نەئەکرد ئەوەندە زوو لە بیرت "
                "بچێتەوە"))

    def test_hard11b_fixes(self):
        self.assertIn(
            "I've got your back",
            bot._source_post_fixes(
                "Don't worry, I'll be right behind you.",
                "بێخەم بە خۆم لە پشتتم"))

    def test_batch360_fixes(self):
        out = bot._general_post_fixes(
            "will not produce any attachment-levy order, "
            "no stay-motion will be treated.",
            "دەرناکات")
        self.assertIn("issue any attachment-levy order", out)
        self.assertIn("stay-motion will be resolved", out)

    def test_batch361_tinaparand(self):
        self.assertIn(
            "did not exceed 7.0%",
            bot._source_post_fixes(
                "If on 06/05 at 14:20 the shunt-tap "
                "regulator is not implemented in the "
                "three-phase-vector meter, its "
                "negative-sequence index in 7.0% in the "
                "2029 season, the technician said.",
                "تێنەپەڕاند"))

    def test_en_ckb_set4_fixes(self):
        self.assertIn(
            "خەوی لێکەوت",
            bot._en_ckb_post_fixes(
                "منداڵەکە لە خەو کەوت.",
                "The baby just fell asleep."))

    def test_en_ckb_set4b(self):
        self.assertIn(
            "دەنگەدەنگەکە",
            bot._en_ckb_post_fixes(
                "ئەتوانیت دەنگ کەم بکەیتەوە؟",
                "Could you keep the noise down?"))

    def test_batch363_temp(self):
        self.assertIn(
            "reached a temperature of -102°C",
            bot._source_post_fixes(
                "reached temperatures as low as -102 °C",
                "پلەی گەرمیی بە -١٠٢ پلەی سەدی گەیشت"))

    def test_hard12_fixes(self):
        self.assertIn(
            "broken bread",
            bot._source_post_fixes(
                "ate bread and salt",
                "نان و نمەکمان بەیەکەوە خواردووە"))

    def test_hard12b_fixes(self):
        self.assertIn(
            "will be postponed",
            bot._source_post_fixes(
                "this trip is postponed",
                "دڵم خەبەری داوە کە ئەم سەفەرە دوا ئەخرێت"))

    def test_batch366_fixes(self):
        self.assertIn(
            "don't worry",
            bot._source_post_fixes(
                "and does not cause confusion, no "
                "clarification-motion can be resolved.",
                "سەرت مەهێشێنە"))

    def test_easy4_fixes(self):
        self.assertIn(
            "replied late to your message",
            bot._source_post_fixes(
                "I'm sorry I'm late to answer your letter.",
                "ببوورە کە درەنگ وەڵامی نامەکەتم دایەوە."))

    def test_easy4b_fixes(self):
        self.assertIn(
            "Good evening",
            bot._source_post_fixes(
                "Good night, did you finish?",
                "شەو باش، ئایا تەواو کرد؟"))

    def test_hard13_fixes(self):
        self.assertFalse(core.correct_sorani(
            "قسەکەی لە دڵما ماوەتەوە").changed)
        self.assertIn(
            "play dumb",
            bot._source_post_fixes(
                "Please don't be foolish.",
                "توخوا خۆت گێل مەکە"))

    def test_hard13b_fixes(self):
        self.assertIn(
            "deeply regret",
            bot._source_post_fixes(
                "x", "سبەینێ پەنجەی پەشیمانی ئەگەزین"))

    def test_batch372_fixes(self):
        self.assertIn(
            "will be spent",
            bot._source_post_fixes(
                "no amount of the indemnity-backstop fund "
                "will be charged.", "x"))

    def test_en_ckb_set5_fixes(self):
        self.assertIn(
            "بەڕێ کەوتبوو",
            bot._en_ckb_post_fixes(
                "x", "the last train had already pulled out"))

    def test_en_ckb_set5b_fixes(self):
        self.assertIn(
            "ئاگات لە جانتاکانم",
            bot._en_ckb_post_fixes(
                "x", "keeping an eye on my luggage"))

    def test_easy5_fixes(self):
        self.assertIn(
            "nearest pharmacy",
            bot._source_post_fixes(
                "x", "نزیکترین دەرمانخانە لە کوێیە؟"))

    def test_easy5b_fixes(self):
        self.assertIn(
            "I have a headache",
            bot._source_post_fixes(
                "because I'm getting a headache.",
                "چونکە سەرم دێشێت"))

    def test_batch379_fixes(self):
        self.assertIn(
            "will not issue",
            bot._source_post_fixes(
                "does not express any attachment-turnover "
                "order", "x"))

    def test_hard14_fixes(self):
        self.assertIn(
            "not less than",
            bot._source_post_fixes(
                "latency is less than 300",
                "کەمتر نییە"))

    def test_hard14b_fixes(self):
        self.assertIn(
            "full of obstacles",
            bot._source_post_fixes("x", "ڕێگاکەمان پڕ کۆسپبێت"))

    def test_batch381_fixes(self):
        self.assertIn(
            "was needed",
            bot._source_post_fixes(
                'has stated that "With pleasure" does not '
                'require any rebalance-sector-mesh and',
                "x"))

    def test_batch382_fixes(self):
        self.assertIn(
            "don't worry",
            bot._source_post_fixes(
                "and you will not be affected",
                "سەرت لێ مەشێوێنە"))

    def test_en_ckb_set6_fixes(self):
        self.assertIn(
            "هەڵبوەشێنینەوە",
            bot._en_ckb_post_fixes(
                "x", "call off the picnic"))

    def test_batch383_fixes(self):
        self.assertIn(
            "no charge left in",
            bot._source_post_fixes(
                "there will be no charge in the bay left",
                "x"))

    def test_easy6_fixes(self):
        self.assertIn(
            "delicious",
            bot._source_post_fixes(
                "x", "خواردنەکانی زۆر بەتامە"))

    def test_easy6_until(self):
        self.assertTrue(
            bot._source_post_fixes(
                "What time is the library open?",
                "تا چ کاتژمێرێک").startswith("Until"))

    def test_hard15_fixes(self):
        self.assertIn(
            "nip it in the bud",
            bot._source_post_fixes(
                "x", "بەری پێنەگرین"))

    def test_batch390_fixes(self):
        self.assertIn(
            "clause is not clearly proven",
            bot._source_post_fixes(
                "if the amount of the x-y is not "
                "clearly disclosed", "بڕگەی"))

    def test_en_ckb_set7_fixes(self):
        self.assertIn(
            "بارگاویکەرەوەکەت",
            bot._en_ckb_post_fixes(
                "x", "borrow your charger"))

    def test_hard16_corrector_no_false_positive(self):
        # بنێیتە/بنێنە are correct subjunctive forms; the
        # corrector flipped them to بنێتە/بێننە (hard set 16).
        for word in ("بنێیتە", "بنێنە"):
            self.assertEqual(core.correct_sorani(word).text, word)
        text = ("توخوا واز لەم سەرەڕۆییە بهێنە، پێش ئەوەی پێ "
                "بنێیتە ناو گێژاوێکەوە کە بە ئاسانی لێی "
                "دەرنەچیت.")
        self.assertEqual(core.correct_sorani(text).text, text)

    def test_hard16_idiom_locks(self):
        cases = [
            ("بە سەرپێیی کارەکە مەکە", "carelessly"),
            ("لەم گوێیەوە ئەچێت و لەو گوێیەوە دەرئەچێت",
             "goes in one ear and out the other"),
            ("سەر و بنی لێدەرناکەیت",
             "you can't make head or tail of it"),
            ("سەر و بنی لێدەرناکەم",
             "I can't make head or tail of it"),
            ("نەوەک تێبکەویت", "or else"),
            ("خۆی لێ گێلئەکات", "he plays dumb"),
            ("خۆیان لێ گێلئەکەن", "they play dumb"),
            ("هیچیان بەسەر هیچەوە نەما",
             "nothing came of any of it"),
            ("ڕووی نایەت", "he doesn't have the nerve"),
            ("ناچێتە سەر ئەسڵی مەسەلەکە",
             "won't get to the point"),
            ("بەقوربان واز بهێنە", "please"),
            ("بە قسەی خۆش هەڵمەخەڵەتێ",
             "don't be fooled by sweet talk"),
            ("مرۆڤ لە کاتی تەنگانەدا تاقیئەکرێتەوە",
             "people are tested in hard times"),
        ]
        for text, english in cases:
            normalized, restorations = bot._normalize_colloquial(text)
            self.assertIn(english, restorations.values(), text)


    def test_easy7_corrector_no_false_positive(self):
        for word in ("بکڕە", "بکڕن", "دووکانە", "دووکانەکە"):
            self.assertEqual(core.correct_sorani(word).text, word)
        text = ("تکایە پێش ئەوەی بێیتە ماڵەوە دوو نان و "
                "کیلۆیەک تەماتە بکڕە.")
        self.assertEqual(core.correct_sorani(text).text, text)

    def test_easy7_fixes(self):
        cases = [
            ("Please buy a pound of tomatoes before you go "
             "home.", "کیلۆیەک تەماتە بکڕە بێیتە ماڵەوە",
             "a kilo of tomatoes"),
            ("Please buy a pound of tomatoes before you go "
             "home.", "کیلۆیەک تەماتە بکڕە بێیتە ماڵەوە",
             "come home"),
            ("the air was really nice", "هەواکە زۆر فێنک بوو",
             "very cool"),
            ("He left my car keys on the table.",
             "کلیلەکانی ئۆتۆمبێلەکەم جێ هێشتبوو",
             "I had left my"),
            ("The new store on the street pastry and plenty "
             "of coffee. Tasty it sells.",
             "دووکانە نوێیەکە شیرینی و قاوەی زۆر بەتام "
             "دەفرۆشێت", "sells very delicious pastries"),
            ("My friend next month transmits for a bigger "
             "house.", "هاوڕێکەم مانگی داهاتوو دەگوازێتەوە "
             "بۆ خانوویەکی گەورەتر", "is moving to"),
            ("bring some salt and black beer to the zero",
             "خوێ و بیبەری ڕەشم بۆ بهێنیت بۆ سەر سفرەکە",
             "black pepper to the table"),
            ("On weekends, I go to the cinema to see a new "
             "movie.", "لە کۆتاییی هەفتەدا دەچین بۆ "
             "سەیرکردنی فیلمێکی نوێ", "This weekend, we are"),
        ]
        for out, source, expected in cases:
            self.assertIn(
                expected, bot._source_post_fixes(out, source),
                (out, source))

    def test_hard16_unit_rewrites(self):
        cases = [
            ("پینە و پەڕۆی پێناکرێت", "چاک ناکرێتەوە"),
            ("واز لەم سەرەڕۆییە بهێنە", "دەست لەم سەرەڕۆییە هەڵبگرە"),
            ("لەم گوێیەوە ئەچێت و لەو گوێیەوە دەرئەچێت",
             "لە یەک گوێیەوە دەچێتە ژوورەوە"),
        ]
        for text, expected in cases:
            normalized, _ = bot._normalize_colloquial(
                text, lock_idioms=False)
            self.assertIn(expected, normalized, text)

    def test_hard16_seam_repairs(self):
        self.assertIn(
            "stop this recklessness",
            bot._source_post_fixes(
                "x", "واز لەم سەرەڕۆییە بهێنە ناو گێژاوێکەوە"))
        self.assertIn(
            "doesn't have the nerve",
            bot._source_post_fixes(
                "This guy won't tell you the truth",
                "ڕووی نایەت"))
        self.assertEqual(
            bot._english_grammar(
                "Do you expect to to pay, so just he left"),
            "Do you expect to pay, so he just left")

    def test_hard16_resumptive_pronoun(self):
        self.assertIn(
            "a job you can't make head or tail of,",
            bot._source_post_fixes(
                "don't get involved in a job you can't "
                "make head or tail of it, or else",
                "سەر و بنی لێدەرناکەیت"))

    def test_batch396_corrector_no_false_positive(self):
        # زیان (loss) flipped to ژیان (life), شەراکەتە (the
        # partnership) to شارەکەتە (your city), قوڵ to قۆڵ
        # (arm). Correct words stay; the deep typo قوڵ is
        # corrected to قووڵ, never to the arm word.
        for word in ("زیان", "شەراکەتە", "شەراکەت", "قووڵ",
                     "قۆڵ", "ژیان", "شارەکەتە", "دێر"):
            self.assertEqual(core.correct_sorani(word).text,
                             word, word)
        self.assertEqual(core.correct_sorani("قوڵ").text,
                         "قووڵ")
        text = ("بەبێ بیرکردنەوەیەکی قووڵ هیچ بڕیارێک لەسەر "
                "ئەو شەراکەتە نەدەیت، چونکە دابەشکردنی "
                "قازانج و زیان هەموو شتێک دەگۆڕێت.")
        self.assertEqual(core.correct_sorani(text).text, text)
        typo = ("بەبێ بیرکردنەوەیەکی قوڵ هیچ بڕیارێک لەسەر "
                "ئەو شەراکەتە نەدەیت.")
        self.assertIn("قووڵ", core.correct_sorani(typo).text)
        self.assertNotIn("قۆڵ", core.correct_sorani(typo).text)

    def test_batch396_corrector_typos(self):
        cases = [
            ("ئەلێن سوبەی وەرەوە", "ئەڵێن سبەی وەرەوە"),
            ("وەلا کاکە", "وەڵا کاکە"),
            ("مامەلەیان لەگەل دوکانەکەیان",
             "مامەڵەیان لەگەڵ دووکانەکەیان"),
            ("حەقی خۆیەتی توڕەبێت", "حەقی خۆیەتی تووڕە بێت"),
            ("لە ناوەراستی دەنگیکی هەردوکیان بگۆردرێن",
             "لە ناوەڕاستی دەنگێکی هەردووکیان بگۆڕدرێن"),
            ("بەرنامەی ئەمرۆم", "بەرنامەی ئەمڕۆم"),
            ("هەمومان دانیشتبوین", "هەموومان دانیشتبووین"),
            ("ئەزمونەم ئەگۆرێت کاغەزیک",
             "ئەزموونەم ئەگۆڕێت کاغەزێک"),
            ("شتەکانت ئامادەئەبێت", "شتەکانت ئامادە ئەبێت"),
            ("پێویستئەکات پەکتئەخات",
             "پێویست ئەکات پەکت ئەخات"),
            ("هەڵئەکات تێکئەدات واژۆمەکە",
             "هەڵ ئەکات تێک ئەدات واژۆ مەکە"),
        ]
        for given, expected in cases:
            self.assertEqual(core.correct_sorani(given).text,
                             expected, given)
        # Embedded in long text the same fixes land and no
        # correct word around them is touched.
        long_text = ("هەر جارێک ئەچمە دوکانەکەیان ئەلێن "
                     "سوبەی وەرەوە شتەکانت ئامادەئەبێت، "
                     "بەلام هیچیان بەدەستەوە نییە و خەڵکیش "
                     "حەقی خۆیەتی توڕەبێت.")
        fixed = core.correct_sorani(long_text).text
        for expected in ("دووکانەکەیان", "ئەڵێن سبەی",
                         "ئامادە ئەبێت", "بەڵام",
                         "هیچیان بەدەستەوە نییە", "تووڕە بێت"):
            self.assertIn(expected, fixed)

    def test_batch396_override_never_swallows(self):
        # Root fix 1: a sentence lock must never replace a
        # paragraph or a long multi-clause sentence.
        source = ("توخوا برادەر پەلە مەکە و هیچ بڕیارێک "
                  "لەسەر ئەو شەراکەتە نەدەیت. من پێشتر ئەم "
                  "ئەزموونەم هەبووە. بەقوربان بە چاوی "
                  "بەستراوەوە هیچ کاغەزێک واژۆ مەکە و "
                  "پێشتر دێڕ بە دێڕ هەموو مەرجەکان لەگەڵ "
                  "پارێزەرێکدا بخوێنەرەوە، نەوەک دوایی "
                  "پەشیمان بیتەوە و هیچ چارەیەکی نەمێنێت و "
                  "دەستت لەبن هەمبانەکە بە بەتاڵی دەربچێت.")
        out = ("Please, friend, don't rush. I have been "
               "through this before. Please do not sign any "
               "papers blindfolded and read all the terms "
               "with an attorney first, or else then regret "
               "and there is no remedy left and you come "
               "away empty-handed.")
        result = bot._source_post_fixes(out, source)
        self.assertIn("don't rush", result)
        self.assertIn("been through this", result)
        self.assertIn("line by line with a lawyer", result)
        self.assertIn("empty-handed", result)
        self.assertGreaterEqual(result.count("."), 3)
        # The short hard-set sentence lock still fires.
        short = bot._source_post_fixes(
            "x", "بەقوربان بە چاوی بەستراوەوە هیچ "
                 "کاغەزێک واژۆ مەکە، پێشتر دێڕ بە دێڕ "
                 "بیخوێنەرەوە نەوەک دوایی پەشیمان بیتەوە")
        self.assertIn("don't sign any paper blindly", short)
        # en->ckb guard: same integrity rule.
        en_source = ("Please help me carry these groceries "
                     "up the stairs. Then we will cook "
                     "dinner together and talk about the "
                     "trip we planned for next month with "
                     "the whole family.")
        en_out = ("تکایە یارمەتیم بدە. پاشان پێکەوە نان "
                  "دەخۆین و باسی گەشتەکە دەکەین.")
        en_result = bot._en_ckb_post_fixes(
            en_out, "give me a hand carrying " + en_source)
        self.assertIn("باسی گەشتەکە", en_result)

    def test_batch396_normalizer_locks(self):
        cases = [
            ("دەستدەستی کردنەکەیان بێزارم دەکات",
             "their stalling"),
            ("هیچیان بەدەستەوە نییە",
             "they have nothing ready"),
            ("هیچم بەدەستەوە نییە", "I have nothing ready"),
            ("گەمە بە کاتی خەڵکەوە مەکە",
             "play games with people's time"),
            ("لە ڕێگای دووردا پەکت دەخات",
             "will leave you stranded"),
            ("پەکم دەخات", "will leave me stranded"),
            ("بەیەکەوە بچین بۆ سەیران", "go on a picnic"),
            ("دەرفەتمان نەبووە کۆببینەوە", "get together"),
            ("هەندێکیان دڵیان توند بوو", "they were upset"),
            ("دڵم توند بوو", "I was upset"),
            ("پارە و حسابوکتاب دۆستایەتی تێک دەدات",
             "money and settling accounts"),
            ("هیچ چارەیەکی نەمێنێت",
             "there is no remedy left"),
            ("دەستت لەبن هەمبانەکە بە بەتاڵی دەربچێت",
             "you come away empty-handed"),
            ("دەستم لەبن هەمبانەکە بە بەتاڵی دەربچێت",
             "I come away empty-handed"),
        ]
        for text, english in cases:
            _normalized, restorations = \
                bot._normalize_colloquial(text)
            self.assertIn(english, restorations.values(),
                          text)
        # Negatives: technical پیشەسازی (industry) and a TV
        # بەرنامە keep their senses without car/plans frames.
        normalized, _ = bot._normalize_colloquial(
            "پیشەسازی کوردستان گەشە دەکات",
            lock_idioms=False)
        self.assertIn("پیشەسازی", normalized)
        normalized, _ = bot._normalize_colloquial(
            "بەرنامەی تەلەفزیۆنەکە دەست پێ دەکات",
            lock_idioms=False)
        self.assertIn("بەرنامەی تەلەفزیۆنەکە", normalized)
        # Car frame: پیشەسازی becomes the repair shop and
        # بەرنامەی ئەمڕۆم تێکچوو becomes ruined plans.
        normalized, _ = bot._normalize_colloquial(
            "سەیارەکەم تێکچوو، دەبێت لە پیشەسازی چاوەڕێ "
            "بکەم، هەموو بەرنامەی ئەمڕۆم تێکچوو",
            lock_idioms=False)
        self.assertIn("دووکانی چاککردنەوەی سەیارەکە",
                      normalized)
        self.assertIn("پلانەکانی ئەمڕۆم", normalized)

    def test_batch396_post_fixes_text1_text2(self):
        cases = [
            ("I swear to God I was so bored with the delay "
             "and their stalling",
             "وەڵا کاکە ئەونە بە دواکەوتن و دەستدەستی "
             "کردنەکەیان بێزار بووم",
             "Honestly, brother, I'm so tired of their "
             "delays and their stalling"),
            ("they say, \"Come back tomorrow and get your "
             "stuff ready\". I am going back They're saying "
             "the same thing again yesterday",
             "دەڵێن سبەی وەرەوە شتەکانت ئامادە دەبێت، "
             "بەڵام کە دەچمەوە دیسان هەمان قسەی دوێنێ "
             "دووبارە دەکەنەوە",
             "your things will be ready"),
            ("And men are right to be angry with themselves",
             "بەخوا خەڵکیش حەقی خۆیەتی تووڕە بێت",
             "people have every right to be angry"),
            ("it is not possible to mourn in other people's "
             "time",
             "ناکرێت بەو شێوەیە گەمە بە کاتی خەڵکەوە "
             "بکرێت",
             "play games with people's time"),
            ("let them be honest from the beginning and "
             "tell us the time",
             "با لە سەرەتاوە ڕاستگۆ بن و کاتێکی "
             "دیاریکراومان پێ بڵێن",
             "give us a clear deadline"),
            ("suddenly the power went out",
             "لە مەکینەکەوە هات و لەناکاو هێزی نەما، "
             "سەیارەکەم وەستا",
             "it suddenly lost power"),
            ("When she came to check on him, she told me "
             "the problem was filter and it's in the pump, "
             "and you need to move both of them",
             "کە هات و پشکنینی بۆکرد، پێیوتم کێشەکە لە "
             "فلتەر و پەمپەکەدایە و پێویست دەکات "
             "هەردووکیان بگۆڕدرێن",
             "both of them need to be replaced"),
            ("otherwise it's going to blow out a long way",
             "ئەگەرنا لە ڕێگای دووردا پەکت دەخات",
             "leave you stranded on a long drive"),
            ("just like all of today's programs failed",
             "ڕێک هەموو بەرنامەی ئەمڕۆم تێکچوو",
             "all my plans for today are completely "
             "ruined"),
        ]
        for out, source, expected in cases:
            self.assertIn(
                expected, bot._source_post_fixes(out, source),
                (out, source))
        # Negative: a real power cut at home (no machine)
        # keeps "the power went out".
        self.assertEqual(
            bot._source_post_fixes(
                "the power went out at home",
                "لە ماڵەوە کارەبا بڕا"),
            "the power went out at home")

    def test_batch396_post_fixes_text3_text4(self):
        cases = [
            ("talking about going to the mountains together "
             "this weekend, because we haven't had a chance "
             "to meet",
             "باسمان دەکرد بچین بۆ سەیران بۆ ناوچە "
             "شاخاوییەکان، دەرفەتمان نەبووە کۆببینەوە",
             "chance to get together"),
            ("it turned out that day. Friday strong winds "
             "blow and there is a high chance of rain",
             "دەرکەوت ڕۆژی هەینی بایەکی بەهێز هەڵ دەکات "
             "و ئەگەری بارانبارینیش زۆرە",
             "strong winds would blow on Friday"),
            ("it turned out that day. Friday it blows "
             "strong winds and is prone to rain",
             "دەرکەوت ڕۆژی هەینی بایەکی بەهێز هەڵ دەکات",
             "high chance of rain"),
            ("so that the weather would be cooler and "
             "warmer",
             "تا کەشەکە خۆشتر و گەرمتر بێت",
             "nicer and warmer"),
            ("At first some of them were stubborn",
             "سەرەتا هەندێکیان دڵیان توند بوو",
             "were upset"),
            ("we will have more time to prepare and buy",
             "بەو شێوەیە کاتمان زیاتر دەبێت بۆ ئامادەکاری "
             "و شتومەک کڕین",
             "buy supplies"),
            ("without deep thought you haven't made a "
             "decision on that",
             "بەبێ بیرکردنەوەی قووڵ هیچ بڕیارێک لەسەر "
             "ئەو شەراکەتە نەدەیت",
             "decision about that partnership without "
             "thinking deeply"),
            ("dividing profit and life",
             "دابەشکردنی قازانج و زیان",
             "profit and loss"),
            ("read all the terms with an attorney first, "
             "or else then regret",
             "دێڕ بە دێڕ هەموو مەرجەکان لەگەڵ "
             "پارێزەرێکدا بخوێنەرەوە، نەوەک دوایی "
             "پەشیمان بیتەوە",
             "line by line with a lawyer first"),
        ]
        for out, source, expected in cases:
            self.assertIn(
                expected, bot._source_post_fixes(out, source),
                (out, source))

    def test_batch396b_nawek_negation_scope(self):
        # Gemini Batch 396 text 4: نەوەک + a chain of
        # clauses joined by و is a warning (otherwise),
        # not "so you don't" (which only negates regret).
        chain_source = (
            "بەقوربان بە چاوی بەستراوەوە هیچ کاغەزێک واژۆ "
            "مەکە و پێشتر دێر بە دێر هەموو مەرجەکان لەگەڵ "
            "پارێزەرێکدا بخوێنەرەوە، نەوەک دوایی "
            "پەشیمانبیتەوە و هیچ چارەیەکی نەمێنێت و دەستت "
            "لەبن هەمبانەکە بە بەتاڵی دەربچێت.")
        chain_out = (
            "Please, don't sign any paper blindly and read "
            "all the terms line by line with a lawyer "
            "first, so you don't regret it later and there "
            "is no remedy left and you come away "
            "empty-handed.")
        result = bot._source_post_fixes(chain_out,
                                        chain_source)
        self.assertIn(
            "blindly—read all the terms line by line with "
            "a lawyer first, otherwise you'll regret it "
            "later, be left with no way out, and come away "
            "empty-handed.", result)
        self.assertNotIn("so you don't regret", result)
        # Same chain from the raw "or else then regret"
        # engine form, embedded in long text: earlier
        # sentences survive untouched.
        long_source = (
            "توخوا برادەر پەلە مەکە و هیچ بڕیارێک لەسەر "
            "ئەو شەراکەتە نەدەیت. من پێشتر ئەم ئەزموونەم "
            "تاقی کردۆتەوە. " + chain_source)
        long_out = (
            "Please, friend, don't rush. I have been "
            "through this experience myself before. "
            "Please, don't sign any paper blindly and read "
            "all the terms line by line with a lawyer "
            "first, or else then regret and there is no "
            "remedy left and you come away empty-handed.")
        long_result = bot._source_post_fixes(long_out,
                                             long_source)
        self.assertIn("don't rush", long_result)
        self.assertIn("otherwise you'll regret it later, "
                      "be left with no way out, and come "
                      "away empty-handed.", long_result)
        self.assertGreaterEqual(long_result.count("."), 3)
        # Engine already saying otherwise but dropping
        # دوایی still gets "later" back.
        dropped = bot._source_post_fixes(
            "otherwise you'll regret it and there is no "
            "remedy left and you come away empty-handed.",
            chain_source)
        self.assertIn("otherwise you'll regret it later, "
                      "be left with no way out", dropped)
        # Two-clause chain also reads otherwise.
        two = bot._source_post_fixes(
            "don't sign, or else then regret and there is "
            "no remedy left",
            "واژۆ مەکە، نەوەک دوایی پەشیمان بیتەوە و هیچ "
            "چارەیەکی نەمێنێت.")
        self.assertIn("otherwise you'll regret it later, "
                      "be left with no way out", two)
        # Negative: a single verb after نەوەک keeps
        # "so you don't".
        single = bot._source_post_fixes(
            "read it line by line, or else you will "
            "regret it later",
            "دێڕ بە دێڕ بیخوێنەرەوە، نەوەک دوایی پەشیمان "
            "بیتەوە.")
        self.assertIn("so you don't regret it later",
                      single)
        self.assertNotIn("otherwise", single)
        # Negative: و joining nouns is not a clause chain.
        nouns = bot._source_post_fixes(
            "or else you will regret the profit and loss",
            "نەوەک دوایی پەشیمان بیتەوە لە قازانج و زیان.")
        self.assertIn("so you don't regret", nouns)
        self.assertNotIn("otherwise", nouns)
        # هەموو شتێک دەگۆڕێت = everything changes; the
        # dummy-it form with an object stays.
        self.assertIn(
            "everything changes.",
            bot._source_post_fixes(
                "but when it comes to dividing profit and "
                "loss, it changes everything.",
                "بەڵام کە دەکەوێتە سەر دابەشکردنی قازانج "
                "و زیان، هەموو شتێک دەگۆڕێت."))
        self.assertEqual(
            bot._source_post_fixes(
                "it changes everything for him.",
                "ئەوە هەموو شتێک بۆ ئەو دەگۆڕێت."),
            "it changes everything for him.")
