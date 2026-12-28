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
        self.assertEqual(out.split("\n"),
                         [f"T{len(line)}" for line in lines])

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
