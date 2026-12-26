#!/usr/bin/env python3
"""Quality benchmark / regression tests (cycle 4, 2026-12-26).

Run before every GitHub push; if even one test fails, do not push:
    .venv/bin/python -m unittest discover -s tests -v
    .venv/bin/python -m unittest test_bot -v
(pytest also works if installed: python -m pytest tests/ test_bot.py)

Part A: >=100 correct Sorani sentences. The "did you mean" corrector
must make ZERO changes to every one of them (zero false positives).
Part B: 50 hard sentences (English idioms, Arabic political, colloquial
Sorani, Kurdish proverbs, Hawrami, Kurmanji). The 10 that were honest
xfails in cycle 1/4 were fixed in cycle B (idiom pre/post-processing)
and their markers removed; any future known failure must be marked
@unittest.expectedFailure with the reason -- never fake-passed.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kurdish_core as core  # noqa: E402

CORRECT_SENTENCES = [
    "سڵاو، چۆنیت؟", "باشم، سوپاس", "ناوم گیڤارەیە", "ئەم کتێبە چۆنە؟",
    "پێم بڵێ", "بەردەکە گەورەیە", "نەکڕی ئەوە", "پێم خۆشە",
    "ئەمڕۆ دەچمە هەولێر", "سبەی دەگەڕێمەوە", "دوێنێ باران باری",
    "هەوا ئەمڕۆ خۆشە", "کەشوهەوا ئەمڕۆ چۆنە؟", "بەیانی زوو هەڵدەستم",
    "ئێوارە دەچین بۆ بازاڕ", "شەو باش بخەوە", "دایکم لە ماڵەوەیە",
    "باوکم کار دەکات", "براکەم قوتابییە", "خوشکەکەم مامۆستایە",
    "منداڵەکە یاری دەکات", "هاوڕێکەم لە سلێمانییە", "ئێمە لە کوردستان دەژین",
    "تۆ لە کوێیت؟", "ئەو لە کوێیە؟", "ئێوە چۆنن؟", "ئەوان هاتن",
    "من کوردیم خۆشدەوێت", "خۆشم دەوێیت", "بیرت دەکەم", "زۆر سوپاس",
    "تکایە یارمەتیم بدە", "ببورە، درەنگ کەوتم", "بەخێربێیت بۆ ماڵەکەمان",
    "خواحافیز، سبەی دەتبینم", "جەژنت پیرۆز بێت", "ساڵی نوێت پیرۆز",
    "کتێبەکەم لە ماڵەکەمە", "مۆبایلەکەم لە جانتاکەمە", "کلیلەکە لەسەر مێزەکەیە",
    "دەرگاکە داخراوە", "پەنجەرەکە کراوەیە", "ژوورەکە گەورەیە",
    "ماڵەکەمان نزیکە لە بازاڕ", "شارەکە گەورەیە", "گوندەکە بچووکە",
    "ڕێگاکە درێژە", "پردەکە لەسەر ڕووبارەکەیە", "چیا بەرزە",
    "دەریا گەورەیە", "دارەکە سەوزە", "گوڵەکە جوانە", "خۆر گەرمە",
    "مانگ لە ئاسمانە", "ئەستێرەکان دەدرەوشێنەوە", "بەفر سپییە",
    "باران دەبارێت", "با توندە", "ئاگر گەرمە", "ئاو ساردە",
    "چا دەخۆمەوە", "قاوە دەخۆیتەوە؟", "نان دەخۆین", "برنج و گۆشت دەخۆم",
    "سێوەکە سوورە", "ترێ شیرینە", "هەنار ترشە", "شیر سپییە",
    "پەنیر و نان دەخۆم", "برسیمە، نانم دەوێت", "تینوومە، ئاوم دەوێت",
    "ماندووم، دەخەوم", "دڵخۆشم ئەمڕۆ", "دڵتەنگم کەمێک", "نەخۆشم، دەچم بۆ نەخۆشخانە",
    "سەرم دێشێت", "دەستم دێشێت", "چاوم سوورە", "دڵم خۆشە",
    "قوتابخانە نزیکە", "زانکۆ لە شارەکەیە", "مامۆستا وانە دەڵێتەوە",
    "قوتابییەکان دەخوێنن", "کتێب دەخوێنمەوە", "نامە دەنووسم",
    "پرسیارەکە قورسە", "وەڵامەکە ئاسانە", "وشەکە نوێیە", "ڕستەکە دروستە",
    "حکومەتی هەرێمی کوردستان پلانێکی نوێی ڕاگەیاند",
    "پەرلەمان یاسایەکی نوێی دەرکرد", "هەڵبژاردن لە مانگی داهاتوودایە",
    "ئاسایش لە شارەکەدا باشە", "پێشمەرگە وڵات دەپارێزێت",
    "نرخەکە چەندە؟", "ئەمە گرانە", "ئەوە هەرزانە", "داشکان هەیە؟",
    "پارەم نییە", "کارەکەم باشە", "کارەکەت چۆنە؟", "تەندروستیت چۆنە؟",
    "لە ڕێگادام", "قەیناکە، کێشە نییە", "چاوەڕێ بکە کەمێک",
    "وەرە ئێرە", "بچۆ ئەوێ", "دانیشە تکایە", "هەستە، دەڕۆین",
    "ئاگادار بە", "خەم مەخۆ", "هەموو شتێک باشە", "هیچ کێشەیەک نییە",
    "زۆربەی خەڵک باشن", "هەندێک کەس هاتوون", "کەسێک لە دەرگاکەیە",
    "ئەمڕۆ هەینییە", "سبەی شەممەیە", "هەفتەی داهاتوو دەچم",
    "مانگی ڕابردوو هاتم", "ساڵی داهاتوو دەگەڕێمەوە",
    "بەرد لە جێی خۆی سەنگینە", "دەستت خۆش بێت", "چاوت ڕوون بێت",
    "ماڵت ئاوا بێت", "گیانت ساغ بێت", "تەمەنت درێژ بێت",
    "ئەوە چیە؟", "ئەمە چییە؟", "کێ هات؟", "کەی دەچیت؟",
    "بۆچی درەنگ کەوتیت؟", "چۆن دەزانیت؟", "چەند ساڵیت؟",
    "لەگەڵم وەرە", "لەگەڵت دەچم", "بۆت دەهێنم", "پێت دەڵێم",
    "لێت تێدەگەم", "بۆمان بنێرە", "پێمان بڵێ",
]


class TestProtectedSentences(unittest.TestCase):
    """Part A: correct Sorani must pass through with zero changes."""

    def test_at_least_100_sentences(self):
        self.assertGreaterEqual(len(CORRECT_SENTENCES), 100)

    def test_zero_false_positives(self):
        changed = []
        for sentence in CORRECT_SENTENCES:
            result = core.correct_sorani(sentence)
            if result.text != sentence or result.meaningful:
                changed.append((sentence, result.text))
        self.assertEqual(changed, [],
                         f"{len(changed)} correct sentences were altered")

    def test_user_examples(self):
        for word in ("پێم", "نەکڕی", "بەرد"):
            result = core.correct_sorani(word)
            self.assertEqual(result.text, word)
            self.assertFalse(result.meaningful)

    def test_whitelist_never_in_misspellings(self):
        overlap = [w for w in core.PROTECTED_WORDS
                   if w in core.MISSPELLINGS]
        self.assertEqual(overlap, [])

    def test_no_misspelling_key_is_a_valid_word(self):
        bad = [(k, v) for k, v in core.MISSPELLINGS.items()
               if k in core.SORANI_WORDS or k in core.PROTECTED_WORDS]
        self.assertEqual(bad, [])

    def test_true_typos_still_corrected(self):
        for wrong, right in (("دەمەیت", "دەمەوێت"), ("کیردوا", "کردووە"),
                             ("سلەو جۆنی", "سڵاو چۆنیت")):
            result = core.correct_sorani(wrong)
            self.assertEqual(result.text, right)
            self.assertTrue(result.meaningful)


# Part B: (text, src, tgt, expected_exact_or_None, must_contain_or_None)
HARD_PASSING = [
    ("hello, how are you today?", "en", "ckb", "سڵاو، ئەمڕۆ چۆنیت؟", None),
    ("thank you very much", "en", "ckb", "زۆر سوپاس", None),
    ("good morning", "en", "ckb", None, "بەیانی"),
    ("i love you", "en", "ckb", "خۆشم دەوێیت", None),
    ("where is the hospital", "en", "ckb", "نەخۆشخانەکە لە کوێیە؟", None),
    ("where is the market", "en", "ckb", None, "بازاڕ"),
    ("how much is this", "en", "ckb", None, "چەندە"),
    ("i need a taxi", "en", "ckb", None, "تەکسی"),
    ("i would like to book a room", "en", "ckb", None, "ژوور"),
    ("my name is givara", "en", "ckb", None, "ناوم"),
    ("شكرا جزيلا", "ar", "ckb", "زۆر سوپاس", None),
    ("صباح الخير", "ar", "ckb", None, "بەیانی"),
    ("أين المستشفى", "ar", "ckb", None, "نەخۆشخانە"),
    ("زۆر سوپاس", "ckb", "en", "Thank you very much", None),
    ("بەیانیت باش", "ckb", "en", "Good morning", None),
    ("خۆشم دەوێیت", "ckb", "ar", "أحبك", None),
    ("نەخۆشخانەکە لە کوێیە؟", "ckb", "en", "Where is the hospital", None),
    ("دەستت خۆش بێت", "ckb", "en", "Well done", None),
    ("دەمەوێت ژوورێک بگرم", "ckb", "en", None, "room"),
    ("پێویستم بە تەکسییەکە", "ckb", "en", None, "taxi"),
    # Colloquial / dialect Sorani
    ("قەیناکە", "ckb", "en", "It is okay", None),
    ("لە ڕێگادام", "ckb", "en", "I am on my way", None),
    ("تو چ دکەی؟", "ckb", "en", "What are you doing", None),
    ("ئەڤرۆ", "ckb", "en", "Today", None),
    ("سپێدە باش", "ckb", "en", "Good morning", None),
    ("شەڤ باش", "ckb", "en", "Good night", None),
    ("داشکان هەیە؟", "ckb", "en", None, "discount"),
    ("چا دەخۆیتەوە", "ckb", "en", None, "tea"),
    ("وەرە ڤێرێ", "ckb", "en", "Come here", None),
    # Hawrami bridge
    ("سڵام", "gor", "ckb", "سڵاو", None),
    ("سڵام", "gor", "en", "Hello", None),
    ("سپاس", "gor", "ckb", "سوپاس", None),
    ("وەشەنی؟", "gor", "ckb", "چۆنیت؟", None),
    ("وەشەنی؟", "gor", "en", "How are you", None),
    ("خاسەنا", "gor", "en", "I am fine", None),
    ("دەستت وەش بۆ", "gor", "ckb", "دەستت خۆش بێت", None),
    ("سەباحەت وەش", "gor", "en", "Good morning", None),
    # Kurmanji core words
    ("silav", "ku", "ckb", "سڵاو", None),
    ("spas", "ku", "ckb", "سوپاس", None),
    ("şevbaş", "ku", "ckb", None, "شەو"),
]


class TestHardSentences(unittest.TestCase):
    """Part B: hard sentences the current pipeline must handle."""

    def test_hard_passing(self):
        for text, src, tgt, exact, contains in HARD_PASSING:
            with self.subTest(text=text, src=src, tgt=tgt):
                got = core.phrase_translate(text, src, tgt)
                self.assertIsNotNone(got, f"no phrase hit for {text!r}")
                if exact is not None:
                    self.assertEqual(got, exact)
                if contains is not None:
                    self.assertIn(contains, got)

    def test_hard_count(self):
        # 40 passing + 10 former xfails below = 50 hard sentences.
        self.assertEqual(len(HARD_PASSING), 40)

    # --- Former xfails, fixed in cycle B (idiom pre/post-processing) ---
    def test_idiom_spill_the_beans(self):
        # Idiom pre-processing: must not be word-for-word.
        got = core.phrase_translate("spill the beans", "en", "ckb")
        self.assertIsNotNone(got)
        self.assertIn("نهێنی", got)

    def test_idiom_bite_the_bullet(self):
        got = core.phrase_translate("bite the bullet", "en", "ckb")
        self.assertIsNotNone(got)
        self.assertNotIn("گوللە", got)

    def test_idiom_break_the_ice(self):
        got = core.phrase_translate("break the ice", "en", "ckb")
        self.assertIsNotNone(got)

    def test_proverb_stone_in_its_place(self):
        # «بەرد لە جێی خۆی سەنگینە» must keep its proverb meaning.
        got = core.phrase_translate("بەرد لە جێی خۆی سەنگینە", "ckb", "en")
        self.assertIsNotNone(got)
        self.assertIn("place", got.lower())

    def test_proverb_hand_washes_hand(self):
        got = core.phrase_translate("دەست دەست دەشوات", "ckb", "en")
        self.assertIsNotNone(got)

    def test_arabic_political_ceasefire(self):
        got = core.phrase_translate(
            "الحكومة أعلنت وقف إطلاق النار", "ar", "ckb")
        self.assertIsNotNone(got)
        self.assertIn("ئاگربەست", got)

    def test_arabic_political_breakthrough(self):
        # انفراجة = breakthrough/opening, never هەڵوەشاندنەوە.
        got = core.phrase_translate("انفراجة سياسية", "ar", "ckb")
        self.assertIsNotNone(got)
        self.assertNotIn("هەڵوەشاندنەوە", got)

    def test_kurmanji_sentence(self):
        got = core.phrase_translate("Silav, tu çawa yî?", "ku", "ckb")
        self.assertIsNotNone(got)
        self.assertIn("چۆنیت", got)

    def test_kurmanji_i_am_fine(self):
        got = core.phrase_translate("Ez baş im, spas", "ku", "ckb")
        self.assertIsNotNone(got)
        self.assertIn("باشم", got)

    def test_combined_colloquial_sentence(self):
        # Combined clauses: every clause known -> clause translation.
        got = core.phrase_translate("قەیناکە، لە ڕێگادام", "ckb", "en")
        self.assertIsNotNone(got)


class TestIdiomPipeline(unittest.TestCase):
    """Cycle B: longest-match placeholders + polisher."""

    def test_protect_restore_embedded(self):
        protected, placeholders = core.protect_idioms(
            "Please spill the beans and bite the bullet", "en", "ckb")
        self.assertNotIn("beans", protected)
        self.assertNotIn("bullet", protected)
        self.assertEqual(len(placeholders), 2)
        restored = core.restore_idioms(protected, placeholders)
        self.assertIn("نهێنی", restored)
        self.assertNotIn("گوللە", restored)
        self.assertNotIn("⟦", restored)

    def test_longest_match_wins(self):
        # وقف إطلاق النار must win over إطلاق النار inside it: one hit.
        protected, placeholders = core.protect_idioms(
            "الحكومة أعلنت وقف إطلاق النار اليوم", "ar", "ckb")
        self.assertEqual(len(placeholders), 1)
        self.assertEqual(list(placeholders.values()),
                         ["حکومەت ئاگربەستی ڕاگەیاند"])

    def test_no_match_inside_longer_word(self):
        protected, placeholders = core.protect_idioms(
            "spill the beansoup", "en", "ckb")
        self.assertEqual(placeholders, {})
        self.assertEqual(protected, "spill the beansoup")

    def test_restore_tolerates_model_spacing(self):
        _, placeholders = core.protect_idioms(
            "spill the beans", "en", "ckb")
        restored = core.restore_idioms("⟦ kt0 ⟧", placeholders)
        self.assertIn("نهێنی", restored)

    def test_polisher_duplicates_and_residue(self):
        self.assertEqual(
            core.post_edit_sorani("بەربەست و بەربەست"),
            "بەربەست")
        self.assertEqual(
            core.post_edit_sorani("مرحبا في اليوم"),
            "سڵاو لە ئەمڕۆ")
        self.assertEqual(
            core.post_edit_sorani("انفراجة"),
            "شکانی بنبەست")
        self.assertEqual(
            core.post_edit_sorani("سڵاو،چۆنیت؟؟"),
            "سڵاو، چۆنیت؟")

    def test_polisher_keeps_valid_repeats(self):
        for text in ("زۆر زۆر باشە", "دەست دەست دەشوات",
                     "بەرد لە جێی خۆی سەنگینە"):
            self.assertEqual(core.post_edit_sorani(text), text)

    def test_clause_translation_needs_every_clause(self):
        self.assertIsNone(core.phrase_translate(
            "قەیناکە، ڕستەیەکی نەناسراوی درێژ لێرە", "ckb", "en"))


class TestCycleCBridge(unittest.TestCase):
    """Cycle C 2026-12-26: Hawrami/Kurmanji bridge audit."""

    def test_animal_nouns_never_corrected(self):
        # هەور/سەگێک/مەڕێک/باڵندەیەک were fuzzy-"corrected" into
        # هەر/سەرێک/ماڵێک/باڵندەکە before cycle C.
        for word in ("هەور", "سەگێک", "مەڕێک", "باڵندەیەک",
                     "پشیلەیەک", "ئەسپێک", "بزنێک"):
            result = core.correct_sorani(word)
            self.assertEqual(result.text, word)
            self.assertFalse(result.meaningful)

    def test_gorani_sorani_side_unchanged_by_correction(self):
        for _gor, ckb, _en in core.GORANI_ROWS:
            self.assertEqual(core.correct_sorani(ckb).text, ckb)

    def test_kurmanji_detection(self):
        for text in ("Navê min Givara ye", "Rojbaş", "Şevbaş",
                     "Ez baş im", "Silav, tu çawa yî?"):
            self.assertEqual(core.detect_language(text), "ku", text)
        # Vietnamese tone marks still detect as Vietnamese.
        self.assertEqual(
            core.detect_language("Xin chào, cảm ơn bạn"), "vi")

    def test_kurmanji_bridge_rows(self):
        cases = {"silav": "سڵاو", "spas": "سوپاس", "belê": "بەڵێ",
                 "şevbaş": "شەوت شاد", "bi xêr hatî": "بەخێربێیت",
                 "xatirê te": "خواحافیز"}
        for ku, ckb in cases.items():
            self.assertEqual(core.phrase_translate(ku, "ku", "ckb"), ckb)

    def test_hawrami_pattern_rows(self):
        self.assertEqual(
            core.phrase_translate("ئیسە هەوا سەردەن", "gor", "ckb"),
            "ئێستا هەوا ساردە")
        self.assertEqual(
            core.phrase_translate("سبەی وەروە وارۆ", "gor", "ckb"),
            "سبەی بەفر دەبارێت")


class TestCycleAZeroFalsePositives(unittest.TestCase):
    """Cycle A 2026-12-26 02:43: everyday correct sentences that were
    fuzzy-"corrected" into other words (کوڕەکە->گوڵەکە etc.)."""

    SENTENCES = [
        "قوتابییەکان وانەکەیان خوێند", "باوکم لە کار گەڕایەوە",
        "لە بازاڕ میوەم کڕی", "هەوا ساردە، جلێکی گەرم بپۆشە",
        "گۆشتەکە برژاوە", "دەرمانەکەم خوارد", "شۆفێرەکە هێواش ڕۆیشت",
        "نامەوێت درەنگ بکەوم", "نازانم بۆچی نەهات",
        "هەرچەندە قورسە بەردەوام دەبم", "کوڕەکە زیرەکە",
        "کچەکە جوانە", "پیاوەکە فەرمانبەرە", "پشیلەکە دەخەوێت",
        "ژنەکان هاتن", "وانەکەمان قورسە", "کوڕەکان یاری دەکەن",
    ]

    def test_sentences_unchanged(self):
        for sentence in self.SENTENCES:
            with self.subTest(sentence=sentence):
                result = core.correct_sorani(sentence)
                self.assertEqual(result.text, sentence)
                self.assertFalse(result.meaningful)

    def test_verb_and_noun_forms_unchanged(self):
        for word in ("گەڕایتەوە", "گەڕانەوە", "نەڕۆیشت", "خواردووە",
                     "بیستووە", "بکەوێت", "هەڵدەستێت", "دەنووسێت",
                     "دەفرۆشێت", "دەهێنێت", "دەکەوێت", "دەشێت",
                     "گەمژەیە", "نارنجییە", "وانەکان", "میوەکان"):
            with self.subTest(word=word):
                result = core.correct_sorani(word)
                self.assertEqual(result.text, word)
                self.assertFalse(result.meaningful)

    def test_true_typos_still_corrected(self):
        self.assertEqual(core.correct_sorani("سلەو جۆنی").text,
                         "سڵاو چۆنیت")
        self.assertTrue(core.correct_sorani("سلەو جۆنی").meaningful)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class TestCycleBIdiomAudit(unittest.TestCase):
    """Cycle B 2026-12-26 03:43: inflections, Arabic proclitics,
    placeholder collisions, polisher false positives."""

    def test_inflected_english_idioms(self):
        for text, needle in (
                ("He spilled the beans yesterday", "ئاشکرا کرد"),
                ("They broke the ice", "شکێنرا"),
                ("It cost me an arm and a leg", "زۆر گران بوو"),
                ("She got cold feet", "پاشگەز بووەوە")):
            protected, placeholders = core.protect_idioms(text, "en", "ckb")
            self.assertEqual(len(placeholders), 1, text)
            self.assertIn(needle, list(placeholders.values())[0])

    def test_arabic_proclitic_keeps_longest_match(self):
        # ووقف إطلاق النار must be ئاگربەست, never تەقەکردن (inner match).
        protected, placeholders = core.protect_idioms(
            "ووقف إطلاق النار غدا", "ar", "ckb")
        self.assertEqual(list(placeholders.values()), ["و ئاگربەست"])
        _, placeholders = core.protect_idioms(
            "للأمم المتحدة دور", "ar", "ckb")
        self.assertEqual(list(placeholders.values()),
                         ["بۆ نەتەوە یەکگرتووەکان"])
        _, placeholders = core.protect_idioms(
            "بمجلس الأمن اليوم", "ar", "ckb")
        self.assertEqual(list(placeholders.values()),
                         ["بە ئەنجومەنی ئاسایش"])

    def test_arabic_diacritics_and_hamza_variants(self):
        for text in ("وقفُ إطلاقِ النارِ", "وقف اطلاق النار"):
            _, placeholders = core.protect_idioms(text, "ar", "ckb")
            self.assertEqual(list(placeholders.values()), ["ئاگربەست"],
                             text)

    def test_user_typed_placeholder_not_collided(self):
        protected, placeholders = core.protect_idioms(
            "⟦KT0⟧ spill the beans", "en", "ckb")
        self.assertEqual(list(placeholders), ["⟦KT1⟧"])
        restored = core.restore_idioms(protected, placeholders)
        self.assertTrue(restored.startswith("⟦KT0⟧ "))
        self.assertIn("نهێنی", restored)

    def test_polisher_keeps_valid_sorani(self):
        for text in ("سڵاو، ئەمە چۆنە؟", "سلام هات بۆ ماڵەکەمان",
                     "ئەمە کانە", "سوپاس بۆ تۆم هەیە"):
            self.assertEqual(core.post_edit_sorani(text), text)
        self.assertEqual(core.post_edit_sorani("سڵاو چۆنە؟"),
                         "سڵاو چۆنیت؟")
        self.assertEqual(core.post_edit_sorani("سلام، چۆنیت؟"),
                         "سڵاو، چۆنیت؟")
        self.assertEqual(core.post_edit_sorani("سوپاس بۆ تۆ"),
                         "سوپاست دەکەم")


class CycleC20261226HawramiKurmanji(unittest.TestCase):
    """04:43 batch: Hawrami never 'corrected', Badini/Kurmanji bridge."""

    def test_known_hawrami_not_corrected(self):
        for text in ("سڵام", "سپاس", "ئیسە وەروە وارۆ",
                     "وەشم گەرەکەنی", "شەوەت وەشە بۆ", "فرە سپاس"):
            corr = core.correct_sorani(text)
            self.assertEqual(corr.text, text, text)
            self.assertFalse(corr.meaningful, text)
            self.assertEqual(core.detect_language(text), "gor", text)

    def test_hawrami_new_combo_detected_sorani_kept(self):
        self.assertEqual(core.detect_language("ئارۆ وەروە وارۆ"), "gor")
        self.assertEqual(core.detect_language("هەوا وەشا"), "gor")
        # Sorani lookalikes stay Sorani.
        self.assertEqual(core.detect_language("دەستت خۆش بێت"), "ckb")
        self.assertEqual(core.detect_language("یانەی هەولێر بردییەوە"),
                         "ckb")
        self.assertEqual(core.detect_language("زۆر سپاس دەکەم"), "ckb")

    def test_badini_arabic_script_bridge(self):
        cases = {"سڵاڤ": "سڵاو", "چەوانی؟": "چۆنیت؟",
                 "ئەز باشم": "باشم", "بخێرهاتی": "بەخێربێیت",
                 "گەلەک سوپاس": "زۆر سوپاس",
                 "ناڤێ من گیڤارەیە": "ناوم گیڤارەیە",
                 "ناڤێ من ئەحمەدە": "ناوم ئەحمەدە"}
        for text, expected in cases.items():
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(core.phrase_translate(text, "ku", "ckb"),
                             expected, text)

    def test_kurmanji_latin_bridge(self):
        cases = {"Çawa yî?": "چۆنیت؟", "Tu çi dikî?": "چی دەکەیت؟",
                 "Ez te hez dikim": "خۆشم دەوێیت",
                 "Spas dikim": "سوپاس دەکەم",
                 "Îro hewa xweş e": "ئەمڕۆ هەوا خۆشە",
                 "Dê": "دایک", "Birayê min": "براکەم",
                 "Xwişka min": "خوشکەکەم"}
        for text, expected in cases.items():
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(core.phrase_translate(text, "ku", "ckb"),
                             expected, text)
        self.assertEqual(
            core.phrase_translate("Navê min Givara ye", "ku", "ckb"),
            "ناوم Givaraە")
