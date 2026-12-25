#!/usr/bin/env python3
"""Shared Kurdish (Sorani) language core for the Givara translator.

Used by bot.py (Telegram) and reusable by a website: no Telegram, network
or model dependencies, pure standard library.

Provides:
  LANGUAGES            40 languages: code -> (Sorani name, English name,
                       NLLB-200 code, Google code)
  detect_language()    script + lexicon heuristic language detection
  correct_sorani()     "did you mean" spelling correction for Sorani input
  phrase_translate()   common-expression dictionary (en/ar/fa/tr <-> ckb)
                       that overrides the translation model
  post_edit_sorani()   naturalness fixes for Sorani model output
"""

import collections
import re

# ---------------------------------------------------------------------------
# Languages: code -> (Sorani name, English name, NLLB-200 code, Google code)
# ---------------------------------------------------------------------------
LANGUAGES = {
    "ckb": ("کوردی سۆرانی", "Kurdish (Sorani)", "ckb_Arab", "ckb"),
    # Gorani/Hawrami: no NLLB/web code; phrase dictionary only (see
    # GORANI_ROWS). None codes must never reach an engine.
    "gor": ("کوردی گۆرانی (هەورامی)", "Kurdish (Gorani/Hawrami)", None, None),
    "en": ("ئینگلیزی", "English", "eng_Latn", "en"),
    "ar": ("عەرەبی", "Arabic", "arb_Arab", "ar"),
    "fa": ("فارسی", "Persian", "pes_Arab", "fa"),
    "tr": ("تورکی", "Turkish", "tur_Latn", "tr"),
    "ku": ("کوردی کرمانجی", "Kurdish (Kurmanji)", "kmr_Latn", "ku"),
    "ur": ("ئوردوو", "Urdu", "urd_Arab", "ur"),
    "ps": ("پەشتوو", "Pashto", "pbt_Arab", "ps"),
    "az": ("ئازەربایجانی", "Azerbaijani", "azj_Latn", "az"),
    "ru": ("ڕووسی", "Russian", "rus_Cyrl", "ru"),
    "de": ("ئەڵمانی", "German", "deu_Latn", "de"),
    "fr": ("فەڕەنسی", "French", "fra_Latn", "fr"),
    "es": ("ئیسپانی", "Spanish", "spa_Latn", "es"),
    "it": ("ئیتاڵی", "Italian", "ita_Latn", "it"),
    "pt": ("پورتوگالی", "Portuguese", "por_Latn", "pt"),
    "nl": ("هۆڵەندی", "Dutch", "nld_Latn", "nl"),
    "sv": ("سویدی", "Swedish", "swe_Latn", "sv"),
    "da": ("دانیمارکی", "Danish", "dan_Latn", "da"),
    "no": ("نەرویجی", "Norwegian", "nob_Latn", "no"),
    "fi": ("فینلاندی", "Finnish", "fin_Latn", "fi"),
    "pl": ("پۆڵەندی", "Polish", "pol_Latn", "pl"),
    "uk": ("ئۆکرانی", "Ukrainian", "ukr_Cyrl", "uk"),
    "cs": ("چێکی", "Czech", "ces_Latn", "cs"),
    "el": ("یۆنانی", "Greek", "ell_Grek", "el"),
    "he": ("عیبری", "Hebrew", "heb_Hebr", "iw"),
    "hi": ("هیندی", "Hindi", "hin_Deva", "hi"),
    "bn": ("بەنگالی", "Bengali", "ben_Beng", "bn"),
    "ta": ("تامیل", "Tamil", "tam_Taml", "ta"),
    "te": ("تێلوگوو", "Telugu", "tel_Telu", "te"),
    "zh": ("چینی", "Chinese", "zho_Hans", "zh-CN"),
    "ja": ("ژاپۆنی", "Japanese", "jpn_Jpan", "ja"),
    "ko": ("کۆری", "Korean", "kor_Hang", "ko"),
    "id": ("ئیندۆنیزی", "Indonesian", "ind_Latn", "id"),
    "ms": ("مالیزی", "Malay", "zsm_Latn", "ms"),
    "th": ("تایلەندی", "Thai", "tha_Thai", "th"),
    "vi": ("ڤێتنامی", "Vietnamese", "vie_Latn", "vi"),
    "tl": ("تاگالۆگ", "Tagalog", "tgl_Latn", "tl"),
    "sw": ("سواحیلی", "Swahili", "swh_Latn", "sw"),
    "am": ("ئەمهەری", "Amharic", "amh_Ethi", "am"),
    "hy": ("ئەرمەنی", "Armenian", "hye_Armn", "hy"),
}
assert len(LANGUAGES) == 41  # 40 model languages + Gorani (phrase-only)

# ---------------------------------------------------------------------------
# Sorani character normalisation
# ---------------------------------------------------------------------------
# Arabic-keyboard spellings mapped to the Sorani letters. Pure normalisation
# of this kind is NOT shown to the user as a "did you mean" correction.
_CHAR_NORM = {
    "ي": "ی", "ى": "ی", "ك": "ک", "ة": "ە", "ؤ": "ۆ", "آ": "ئا",
    "أ": "ئە", "إ": "ئی", "ۀ": "ە", "‌": "", "ـ": "",
}
# Diacritics (harakat) are dropped.
_DIACRITICS = re.compile(r"[ً-ٰٟ]")


def normalize_sorani_chars(text):
    """Map Arabic-keyboard letters to Sorani letters, drop diacritics."""
    text = _DIACRITICS.sub("", text)
    return "".join(_CHAR_NORM.get(ch, ch) for ch in text)


# ---------------------------------------------------------------------------
# Sorani spelling correction ("did you mean")
# ---------------------------------------------------------------------------
# Letter pairs people commonly confuse when typing Sorani on Arabic /
# Persian keyboards. Substituting one for the other is cheap in the
# edit-distance below.
_CONFUSIONS = [
    ("ە", "ه"), ("ڕ", "ر"), ("ڵ", "ل"), ("ێ", "ی"), ("ێ", "ي"),
    ("ۆ", "و"), ("ڤ", "ف"), ("چ", "ج"), ("پ", "ب"), ("گ", "ک"),
    ("گ", "ك"), ("ژ", "ز"), ("ڕ", "ڵ"), ("ئ", "ا"), ("ە", "ا"),
    ("ی", "ێ"), ("و", "ۆ"), ("س", "ص"), ("ت", "ط"), ("ز", "ذ"),
    ("ح", "ه"), ("ع", "ئ"), ("ق", "غ"), ("خ", "غ"),
]
_CONFUSION_PAIRS = {frozenset(p) for p in _CONFUSIONS}
_VOWELS = set("ەێۆوای")

# Explicit common misspellings -> correct form. Checked before edit
# distance, so irregular cases (جۆنی -> چۆنیت) always win.
MISSPELLINGS = {
    "سلەو": "سڵاو", "سلاو": "سڵاو", "سەلاو": "سڵاو", "سلاوو": "سڵاو",
    "سڵاوو": "سڵاو", "سەڵاو": "سڵاو", "جۆنی": "چۆنیت", "جۆنئ": "چۆنیت", "جۆنیت": "چۆنیت",
    "چۆنی": "چۆنیت", "چۆنئ": "چۆنیت", "چۆنیتە": "چۆنیت",
    "چونی": "چۆنیت", "چونیت": "چۆنیت", "چۆنيت": "چۆنیت",
    "باشی": "باشی", "باشي": "باشی",
    "زور": "زۆر", "زۆرر": "زۆر", "خوش": "خۆش", "خۆشە": "خۆشە",
    "ئەمرو": "ئەمڕۆ", "ئەمرۆ": "ئەمڕۆ", "ئەمڕو": "ئەمڕۆ",
    "مال": "ماڵ", "مالەکە": "ماڵەکە", "مالم": "ماڵم",
    "بچوک": "بچووک", "گەورە": "گەورە", "هەولير": "هەولێر",
    "هەولێرر": "هەولێر", "سليمانی": "سلێمانی", "سلێماني": "سلێمانی",
    "کەرکوک": "کەرکووک", "دهوک": "دهۆک", "بو": "بۆ", "بازار": "بازاڕ",
    "چيە": "چییە", "چیە": "چییە", "کویە": "کوێیە", "کوێيە": "کوێیە",
    "لەکوێیە": "لە کوێیە", "لەکوێ": "لە کوێ", "بۆکوێ": "بۆ کوێ",
    "يارمەتي": "یارمەتی", "یارمەتي": "یارمەتی", "تکایه": "تکایە",
    "تکایەە": "تکایە", "سوپاسس": "سوپاس", "ماموستا": "مامۆستا", "قوتابخانه": "قوتابخانە",
    "نەخوشخانە": "نەخۆشخانە", "نەخۆشخانه": "نەخۆشخانە",
    "هاورێ": "هاوڕێ", "هاورێکەم": "هاوڕێکەم", "هاوري": "هاوڕێ",
    "خوشەویست": "خۆشەویست", "خوشەویستم": "خۆشەویستم",
    "دەمەويت": "دەمەوێت", "ناتوانم": "ناتوانم",
    "ڕۆژباش": "ڕۆژباش", "روژباش": "ڕۆژباش", "شەوباش": "شەوباش",
    "شەوباشش": "شەوباش", "بەيانی": "بەیانی", "بەیاني": "بەیانی",
    "ئێوارەە": "ئێوارە", "ئیوارە": "ئێوارە", "بەخێربێیت": "بەخێربێیت",
    "خواتلەگەڵ": "خوات لەگەڵ",
    "خواحافيز": "خواحافیز", "خواحافیز": "خواحافیز",
    "پيرۆزە": "پیرۆزە", "پیرۆزەە": "پیرۆزە", "جەژن": "جەژن",
    "کوردستان": "کوردستان", "كوردستان": "کوردستان",
    "هەرێم": "هەرێم", "حکومەت": "حکومەت", "حكومەت": "حکومەت",
    "ئاوو": "ئاو", "نانن": "نان", "چاي": "چا", "قاوەە": "قاوە",
    "برسيەم": "برسیمە", "برسیەم": "برسیمە", "تينوومە": "تینوومە",
    "ماندووم": "ماندووم", "دڵخوشم": "دڵخۆشم", "دلخۆشم": "دڵخۆشم",
    "تێناگەم": "تێناگەم", "تیناگەم": "تێناگەم", "نازانم": "نازانم",
    "دەزانم": "دەزانم", "کەي": "کەی", "چەندەە": "چەندە",
    "نرخەکەي": "نرخەکەی", "پارەم": "پارەم", "نييە": "نییە",
    "نیە": "نییە", "هەيە": "هەیە", "دەبێت": "دەبێت",
    "ئەگەرر": "ئەگەر", "بەڵامم": "بەڵام", "يان": "یان",
    "ئێستاا": "ئێستا", "ئيستا": "ئێستا", "سبەي": "سبەی",
    "دوێنێێ": "دوێنێ", "دوينێ": "دوێنێ", "هەفتەە": "هەفتە",
    "مانگگ": "مانگ", "ساڵڵ": "ساڵ", "ڕۆژژ": "ڕۆژ",
    "شەوو": "شەو", "کاتژمێرر": "کاتژمێر", "کاتژمير": "کاتژمێر",
    "ناووم": "ناوم", "ناوتت": "ناوت", "تەمەننت": "تەمەنت",
    "خەڵکي": "خەڵکی", "خەڵکیی": "خەڵکی", "وڵاتت": "وڵات",
    "شارر": "شار", "گوندد": "گوند", "خێزانن": "خێزان",
    "دايک": "دایک", "باوکک": "باوک", "براا": "برا", "خوشکک": "خوشک",
    "منداڵڵ": "منداڵ", "پياو": "پیاو", "ژنن": "ژن",
    "ئاشتي": "ئاشتی", "ئازادي": "ئازادی", "زمانن": "زمان",
    "کتێبب": "کتێب", "مۆبايل": "مۆبایل", "ئۆتۆمبێلل": "ئۆتۆمبێل",
    "دەرگاکەە": "دەرگاکە", "چەپپ": "چەپ", "ڕاستت": "ڕاست",
    "نزيکە": "نزیکە", "دوورەە": "دوورە", "گەرمم": "گەرم",
    "ساردد": "سارد", "جوانن": "جوان", "نايابە": "نایابە",
    "باشش": "باش", "خراپپ": "خراپ", "هێواشش": "هێواش",
    "خێراا": "خێرا", "ئاسانن": "ئاسان", "قورسس": "قورس",
    "گرانن": "گران", "هەرزانن": "هەرزان", "نوێێ": "نوێ",
    "کۆنن": "کۆن", "تازەە": "تازە",
    # Gemini Pro review (2026-12-25)
    "روژ": "ڕۆژ", "بەرێز": "بەڕێز", "كورد": "کورد", "راستی": "ڕاستی",
    "دوارۆژ": "دواڕۆژ", "دڵخوش": "دڵخۆش", "یەكەم": "یەکەم", "قسه": "قسە",
    "ببورە": "ببوورە",
    # Expanded misspellings 2026-12-25
    'سليمانى': 'سلێمانی',
    'دهوك': 'دهۆک',
    'كەركوك': 'کەرکووک',
    'رێگا': 'ڕێگا',
    'رۆژ': 'ڕۆژ',
    'رووناكى': 'ڕووناکی',
    'رەش': 'ڕەش',
    'ريز': 'ڕیز',
    'راوێژ': 'ڕاوێژ',
    'ليرە': 'لێرە',
    'باشى': 'باشی',
    'تكايە': 'تکایە',
    'خۆشەويستى': 'خۆشەویستی',
    'سبەينێ': 'سبەینێ',
    'خواردنن': 'خواردن',
    'خوێندكار': 'خوێندکار',
    'كتيب': 'کتێب',
    'دەفتەرر': 'دەفتەر',
    'پينووس': 'پێنووس',
    'كومپيوتەر': 'کۆمپیوتەر',
    'ئينتەرنێت': 'ئینتەرنێت',
    'تەلەفون': 'تەلەفۆن',
    'مالەوە': 'ماڵەوە',
    'مندال': 'منداڵ',
    'هەلەبجە': 'هەڵەبجە',
    'گەرميان': 'گەرمیان',
    'ڕانيە': 'ڕانیە',
    'چەمچەمال': 'چەمچەماڵ',
    'كۆيە': 'کۆیە',
    'شەقلاوە': 'شەقڵاوە',
    'سوران': 'سۆران',
    'زاخو': 'زاخۆ',
    'ئاكرێ': 'ئاکرێ',
    'خانەقين': 'خانەقین',
    'پيشمەرگە': 'پێشمەرگە',
    'كوردى': 'کوردی',
    'سۆرانى': 'سۆرانی',
    'هەورامى': 'هەورامی',
    'ئازادى': 'ئازادی',
    'يەكسانی': 'یەکسانی',
    'ديموكراسى': 'دیموکراسی',
    'هەلبژاردن': 'هەڵبژاردن',
    'وەزير': 'وەزیر',
    'سەرۆك': 'سەرۆک',
    'بەرپرسس': 'بەرپرس',
    'هاولاتى': 'هاووڵاتی',
    'خەڵك': 'خەڵک',
    'بەيانى': 'بەیانی',
    'ئيوارە': 'ئێوارە',
    'چۆنى': 'چۆنیت',
    'باشيت': 'باشیت',
    'كەمێك': 'کەمێک',
    'هيشتا': 'هێشتا',
    'ئيتر': 'ئیتر',
    'لەگەل': 'لەگەڵ',
    'بۆچى': 'بۆچی',
    'چونكە': 'چونکە',
    'بەلى': 'بەڵێ',
    'نەخير': 'نەخێر',
    'دەمەوێتت': 'دەمەوێت',
    'ناتوانمم': 'ناتوانم',
    'يارمەتى': 'یارمەتی',
    'ببوررە': 'ببوورە',
    'دەستخوش': 'دەستخۆش',
    'نەوروز': 'نەورۆز',
    'ئاگرر': 'ئاگر',
    'شيرينى': 'شیرینی',
    'برنجج': 'برنج',
    'گوشت': 'گۆشت',
    'مريشك': 'مریشک',
    'هێلكە': 'هێلکە',
    'پەنير': 'پەنیر',
    'ماستت': 'ماست',
    'سەوزەە': 'سەوزە',
    'ميوە': 'میوە',
    # Batch 2026-12-25 #2 corrections
    'فروکەخانە': 'فڕۆکەخانە',
    'هۆتیل': 'هۆتێل',
    'بانکک': 'بانک',
    'حەجز': 'حجز',
    'بلیط': 'بلیت',
    'پاسپورت': 'پاسپۆرت',
    'سەفەر': 'گەشت',
    'دولار': 'دۆلار',
    'قەرزز': 'قەرز',
    'وەسل': 'وەسڵ',
    'نەقد': 'نەقدی',
    'تەلەفونەکەم': 'تەلەفۆنەکەم',
    'ئینتەرنیت': 'ئینتەرنێت',
    'وینە': 'وێنە',
    'دەنگگ': 'دەنگ',
    'شەحەن': 'شەحن',
    'دلخۆش': 'دڵخۆش',
    'دلتەنگ': 'دڵتەنگ',
    'تورە': 'تووڕە',
    'دەترسمم': 'دەترسم',
    'شەررم': 'شەرم',
    'سەرسامم': 'سەرسام',
    'نیگەرانن': 'نیگەران',
    'هیوامم': 'هیوام',
    'هەینی': 'هەینییە',
    'کاتژمێررر': 'کاتژمێر',
    'سور': 'سوور',
    'شینن': 'شین',
    'سەوزز': 'سەوز',
    'زەردە': 'زەرد',
    'سپیی': 'سپی',
    'پەمەی': 'پەمەیی',
    'قاوەی': 'قاوەیی',
    'سەرر': 'سەر',
    'دەستت': 'دەست',
    'چاوو': 'چاو',
    'گوی': 'گوێ',
    'لوت': 'لووت',
    'دەمم': 'دەم',
    'دل': 'دڵ',
    'شاخەکانن': 'شاخەکان',
    'روبار': 'ڕووبار',
    'دارەکانن': 'دارەکان',
    'خور': 'خۆر',
    'ئاسمانن': 'ئاسمان',
    'گول': 'گوڵ',
    'تۆپی پی': 'تۆپی پێ',
    'یاریەکە': 'یارییەکە',
    'وەرزشش': 'وەرزش',
    'مەلەکە': 'مەلە',
    'گۆل': 'گۆڵ',
    'یاریزانن': 'یاریزان',
    'کۆمپیوتەرر': 'کۆمپیوتەر',
    'ئیمەیل': 'ئیمەیڵ',
    'ماڵپەر': 'ماڵپەڕ',
}
# Identity entries above are documentation/no-ops; drop them so that
# "changed" detection stays honest.
MISSPELLINGS = {k: v for k, v in MISSPELLINGS.items() if k != v}

# --- Sorani wordlist -------------------------------------------------------
# Base vocabulary; suffixed forms are generated below so that correctly
# spelled inflected words are never "corrected" into something else.
_BASE_WORDS = """
سڵاو چۆنیت باشم باشیت باشە باش سوپاس سوپاست تکایە ببورە بەخێربێیت بەخێربێن
خواحافیز خوات لەگەڵ ڕۆژباش شەوباش بەیانی ئێوارە پیرۆزە پیرۆز جەژن جەژنت
ساڵی نوێت ڕۆژی لەدایکبوون لەدایکبوونت خۆشم دەوێیت بیرت دەکەم ناوت چییە
ناوم لە کوێیت کوێیە کوێ خەڵکی تەمەنت چەندە کاتژمێر ئەمە نرخەکەی نرخ
تێناگەم تێدەگەم دەتوانیت یارمەتیم بدەیت یارمەتی پێویستم دەستشۆر نەخۆشخانە
برسیمە تینوومە ماندووم دڵخۆشم دڵتەنگم خەمبارم ئەمڕۆ سبەی دوێنێ ئێستا
دواتر لەوانەیە دڵنیاییەوە چاوەڕێ وەرە ئێرە بچۆ ئەوێ دانیشە هەستە بڕۆین
ئاگادار خەم مەخۆ کێشە نییە زۆر نایابە نایاب جوانە جوان نازانم دەزانم
خۆشحاڵم ناسینت خۆت خوا بتپارێزێت نۆشی گیانت چاکبوونەوە چاکبوونەوەت
هیوای نەخۆشم نەخۆش پۆلیس بانگ فریاگوزاری بوەستە دەرگاکە دەرگا بکەرەوە
دابخە چەپ ڕاست نزیکە نزیک دوورە دوور گەورە بچووک گەرم سارد ئاو خواردن
چا قاوە نان ماڵ قوتابخانە بازاڕ شار گوند هاوڕێ خێزان دایک باوک برا
خوشک منداڵ پیاو ژن خۆشەویستی ئاشتی ئازادی کوردستان کوردی ئینگلیزی زمان
کتێب مۆبایل تەلەفۆن ئۆتۆمبێل پارە کات ڕۆژ شەو هەفتە مانگ ساڵ یەک دوو
سێ چوار پێنج شەش حەوت هەشت نۆ دە من تۆ ئەو ئێمە ئێوە ئەوان ئەم ئەوە
ئەمانە ئەوانە و لە بۆ کە بە دە نە نا بەڵێ هەیە دەبێت دەکرێت بوو دەبێ
ئەگەر بەڵام یان هەروەها لەگەڵ لەسەر لەناو بەرەو پێش دوای پێشەوە ژێر
سەرەوە نێوان دەربارەی بەبێ وەک هەتا تاکو کاتێک چونکە بۆیە ئینجا هێشتا
هەمیشە هەرگیز هەندێک هەموو هەر هیچ کەس شت شوێن کەی چۆن چی کێ کام
چەند بۆچی کامەیان هەواڵ حکومت حکومەت هەرێمی هەرێم سەرۆک وەزیر پەرلەمان
هەڵبژاردن یاسا دادگا ئاسایش هێزەکانی پێشمەرگە شەهید بریندار کوژرا مرد
هێرش بۆمب تەقینەوە ئاگر باران بەفر هەوا گەرما سەرما با خۆر مانگ ئەستێرە
زەوی ئاسمان دەریا ڕووبار چیا دار گوڵ باخچە ڕێگا پرد گەڕەک کۆڵان بینا
ژوور چێشتخانە حەمام خەوتن نوستن خواردنەوە کار فەرمانبەر مامۆستا قوتابی
خوێندکار پزیشک دکتۆر نەخۆش دەرمان چارەسەر تەندروستی لەش سەر دەست پێ
چاو گوێ دەم لووت دڵ گەدە پشت مل شان قۆڵ پەنجە قژ ڕوو دەموچاو جل
کراس پانتۆڵ پێڵاو کڵاو جانتا کلیل دەرگا پەنجەرە مێز کورسی جێگا ڕووناکی
تاریکی دەنگ گۆرانی موزیک فیلم وێنە هونەر شیعر چیرۆک ڕۆمان مێژوو جوگرافیا
زانست بیرکاری فیزیا کیمیا زیندەزانی وەرزش تۆپی تۆپ یاری یاریگا سەرکەوتن
دۆڕان خەڵات پاڵەوان گەشت سەفەر فرۆکە فرۆکەخانە پاس شەمەندەفەر بەلەم
هۆتێل میوانخانە چێشتخانە دوکان فرۆشگا کڕین فرۆشتن نرخ هەرزان گران ئاسان
قورس خێرا هێواش نوێ کۆن تازە پاک پیس بەرز نزم درێژ کورت قەڵەو لاواز
بەهێز لاواز زیرەک گەمژە دڵخۆش دڵتەنگ تووڕە ترساو ئازا ترسنۆک ڕاستگۆ
درۆزن میهرەبان توند نەرم ڕەق سووک قورس پڕ بەتاڵ کراوە داخراو دەستپێک
کۆتایی ناوەڕاست لایەن دەوروبەر ناوەوە دەرەوە سەرەوە خوارەوە ڕۆژهەڵات
ڕۆژئاوا باکوور باشوور وڵات دەوڵەت پایتەخت سنوور ئاڵا نەتەوە گەل کۆمەڵگا
کەلتوور ئایین مزگەوت کڵێسا نوێژ ڕۆژوو حەج زەکات قورئان ئینجیل پێغەمبەر
خودا فریشتە بەهەشت دۆزەخ ڕۆح گیان ژیان مردن لەدایکبوون هاوسەرگیری
تەڵاق منداڵبوون پیر گەنج منداڵی هەرزەکار قوتابخانە زانکۆ پەیمانگا بڕوانامە
تاقیکردنەوە وانە کتێبخانە دەفتەر قەڵەم کاغەز نامە ئیمەیڵ ئینتەرنێت کۆمپیوتەر
تەلەفزیۆن ڕادیۆ ڕۆژنامە گۆڤار هەواڵەکان کەناڵ بەرنامە پەخش ڕاستەوخۆ
وەرگێڕان وەرگێڕ زمانەکان فەرهەنگ وشە ڕستە پیت دەنگبێژ قسە گفتوگۆ پرسیار
وەڵام ڕوونکردنەوە نموونە هەڵە ڕاست دروست خراپ باشتر باشترین خراپتر
خراپترین گەورەتر گەورەترین بچووکتر بچووکترین زیاتر زۆرتر کەمتر کەم
هەندێ هەمووی نیوە چارەک بەش تەواو نیوەتەواو سەرەتایی کۆتاییی
هەولێر سلێمانی کەرکووک دهۆک هەڵەبجە ڕانیە سۆران زاخۆ ئاکرێ چەمچەماڵ
کۆیە شەقڵاوە ئامێدی بەغدا بەسرە موسڵ تاران ئەنقەرە ئیستانبوڵ لەندەن
پاریس بەرلین ڕۆما مەدرید نیویۆرک واشنتۆن دوبەی قاهیرە بەیروت دیمەشق
عێراق ئێران تورکیا سوریا ئەمریکا بەریتانیا فەڕەنسا ئەڵمانیا ئیتاڵیا
ئیسپانیا ڕووسیا چین ژاپۆن کۆریا هیندستان پاکستان ئەفغانستان میسر لوبنان
ئوردن سعودیە قەتەر کوەیت ئیمارات عەرەبی فارسی تورکی ئینگلیزی فەڕەنسی
ئەڵمانی ڕووسی چینی ژاپۆنی هیندی ئوردوویی کرمانجی سۆرانی هەورامی زازاکی
دەچم دەچیت دەچێت دەچین دەچن چووم چوویت چوو چووین چوون دێم دێیت دێت
دێین دێن هاتم هاتیت هات هاتین هاتن دەکەم دەکەیت دەکات دەکەین دەکەن
کردم کردت کردی کردمان کردتان کردیان دەڵێم دەڵێیت دەڵێت دەڵێین دەڵێن
گوتم گوتت گوتی دەبینم دەبینیت دەبینێت بینیم بینیت بینی دەزانیت دەزانێت
زانیم زانیت زانی دەتوانم دەتوانیت دەتوانێت توانیم ناتوانیت ناتوانێت
دەمەوێت دەتەوێت دەیەوێت دەمانەوێت دەتانەوێت دەیانەوێت دەخۆم دەخۆیت
دەخوات خواردم خواردت خواردی دەخۆمەوە دەڕۆم دەڕۆیت دەڕوات ڕۆیشتم
دەگەڕێمەوە دەگەڕێیتەوە گەڕامەوە دەکڕم دەکڕیت دەکڕێت کڕیم دەفرۆشم
دەفرۆشیت فرۆشتم دەخوێنم دەخوێنیت دەخوێنێت خوێندم دەنووسم دەنووسیت
نووسیم دەبیستم دەبیستیت بیستم قسە دەکەین دەخەوم دەخەویت خەوتم هەڵدەستم
هەڵدەستیت دانیشتم وەستام ڕاوەستام دەژیم دەژیت ژیام دەمرم دەمرێت مرد
لەدایک بووم گەورە بووم کار دەکەم یاری دەکەم سەیر دەکەم گوێ دەگرم
چاوەڕێ دەکەم بیر دەکەمەوە لەبیرم چوو بیرمە دڵنیام گومان دەکەم هیوادارم
دەترسم ترسام خۆشمدەوێت خۆشتدەوێت ڕقم لێیەتی حەز دەکەم حەزم لێیە
پێویستم پێویستە دەبێ دەشێ نابێ ناکرێ دەکرێ بووە دەبێتەوە دەکاتەوە
دەکەمەوە دەچمەوە دێمەوە دەهێنم دەهێنیت هێنام دەبەم دەبەیت بردم دەدەم
دەدەیت دام دەگرم دەگریت گرتم دەکەوم دەکەویت کەوتم دەشکێنم شکاند دەبڕم
بڕیم دەسووتێنم سووتاند دەکوژم کوشتم دەدزم دزیم دەشۆم شۆردم دەپۆشم
پۆشیم دەکەمە بەر دەڕوانم ڕوانیم دەگەم گەیشتم دەگەیت دەگات ناگەم
باشبووم باشبوویت خراپبووم ماندووبووم برسیبووم تینووبووم دڵخۆشبووم
هەم هەیت هەیە هەین هەن نیم نیت نییە نین بم بیت بێت بین بن بووم
بوویت بوو بووین بوون دەبم دەبیت دەبێت دەبین دەبن نابم نابیت نابێت
وەرە بچۆ دانیشە هەستە بوەستە بڕۆ بگەڕێوە بکە مەکە بڵێ مەڵێ بخۆ بێنە بێنن بهێنە بهێنن بینە ببینە
مەخۆ بخۆرەوە بنووسە بخوێنە ببینە ببیستە بدە وەرگرە بگرە بەردە بکەرەوە
دابخە هەڵبگرە دابنێ بێنە ببە بنێرە بهێنە یارمەتیم بدە تکایە ببورە
بەڵێ نا نەخێر بەڵکو تەنها تەنیا هەروەها هەروەک ئاوا ئاوەها چۆنێتی
ئەمڕۆکە سبەینێ دوێنێشەو ئەمشەو بەیانیان ئێواران نیوەڕۆ نیوەشەو
بەرەبەیان ئێوارێ سبەینێیەکە هەفتەی داهاتوو مانگی داهاتوو ساڵی داهاتوو
هەفتەی ڕابردوو دوو ڕۆژ پێش ئێستا لەمەودوا لەمەوپێش هەتا ئێستا لەوە
دوای ئەوە پێش ئەوە لەو کاتەدا ئێستاکە هەر ئێستا دوای کەمێک کەمێک
زۆربەی کەمێکی هەندێکی هیچی هەمووی گشتی تایبەت گشتییەکان
سێو پرتەقاڵ مۆز ترێ هەنار قۆخ هەڵووژە شووتی کاڵەک خەیار تەماتە
پیاز سیر پەتاتە گێزەر کەلەرم بیبەر باینجان کولەکە لوبیا نۆک نیسک
برنج گەنم جۆ گەنمەشامی هەنگوین شیر پەنیر کەرە هێلکە گۆشت مریشک ماسی
بەرخ گا مانگا ئەسپ کەر سەگ پشیلە باڵندە مەل کۆتر هەڵۆ شێر پلنگ گورگ
ڕێوی کەروێشک مشک مار دووپشک جاڵجاڵۆکە مێش هەنگ پەپوولە
سوور شین سەوز زەرد سپی ڕەش قاوەیی پەمەیی مۆر نارنجی خۆڵەمێشی
"""

_NOUNS = """
ماڵ شار گوند وڵات زمان کتێب دەفتەر قەڵەم جانتا کلیل دەرگا پەنجەرە ژوور
مێز کورسی جێگا ئۆتۆمبێل مۆبایل کۆمپیوتەر تەلەفزیۆن کاتژمێر پارە نرخ
دوکان بازاڕ قوتابخانە نەخۆشخانە مزگەوت کڵێسا هۆتێل چێشتخانە فرۆکەخانە
ڕێگا پرد گەڕەک کۆڵان بینا باخچە دار گوڵ چیا ڕووبار دەریا ئاسمان زەوی
خۆر مانگ ئەستێرە هەوا باران بەفر ئاگر ئاو نان چا قاوە شیر پەنیر هێلکە
گۆشت مریشک ماسی سێو ترێ هەنار خەیار تەماتە پیاز پەتاتە برنج هەنگوین
دایک باوک برا خوشک منداڵ هاوڕێ مامۆستا قوتابی پزیشک فەرمانبەر سەرۆک
وەزیر هاوسەر خێزان گەل نەتەوە دەوڵەت حکومەت پەرلەمان دادگا یاسا ئاسایش
هەواڵ چیرۆک شیعر گۆرانی فیلم وێنە نامە وشە ڕستە پرسیار وەڵام کێشە
چارەسەر یارمەتی کار گەشت سەفەر یاری وەرزش هونەر زانست مێژوو کەلتوور
ئایین ژیان مردن خۆشەویستی ئاشتی ئازادی تەندروستی دەرمان لەش سەر دەست
چاو دڵ ڕوو قژ جل کراس پانتۆڵ پێڵاو کڵاو ناو تەمەن ڕۆژ شەو هەفتە
مانگ ساڵ کات شوێن شت کەس دەنگ ڕووناکی تاریکی سنوور ئاڵا پایتەخت
دەستشۆر حەمام چێشتخانە ژووری نوستن هۆڵ بالکۆن سەربان حەوشە
"""


def _build_wordlist():
    words = set(_BASE_WORDS.split())
    # Nouns with definite / possessive / plural suffixes, so correctly
    # spelled inflected forms are recognised and left alone.
    suffixes = ["", "ەکە", "ەکەم", "ەکەت", "ەکەی", "ەکان", "ەکانم",
                "م", "ت", "ی", "مان", "تان", "یان", "ێک", "ێکم", "ێکت",
                "ە", "ان", "ەکەمان", "ەکەتان", "ەکەیان", "ەکانمان"]
    for noun in set(_NOUNS.split()):
        for suf in suffixes:
            words.add(noun + suf)
        for suf in ["ێک", "ێکی", "ێکە", "ێکم"]:
            words.add(noun + suf)
        if noun[-1] in "اەۆێی":
            for suf in ["کە", "کەم", "کەت", "کەی", "کان", "یە", "یەک",
                        "یەکم", "یەکت", "یەکەی", "یەکان", "ی"]:
                words.add(noun + suf)
    # Common adjectives / nouns with copula endings (باشم، ماندووم، نەخۆشم…)
    for stem in "باش خراپ ماندوو برسی تینوو دڵخۆش دڵتەنگ نەخۆش ئامادە دڵنیا خۆشحاڵ تووڕە ترساو گەورە بچووک جوان زیرەک بەهێز لاواز".split():
        for end in ["م", "یت", "ە", "ین", "ن", "بووم", "بوویت", "بوو",
                    "یە", "ی", "یەتی"]:
            words.add(stem + end)
    words |= set(MISSPELLINGS.values())
    # Copula/directional final ە on any known form (هەولێرە، دەچمە،
    # ماڵەکەمە) is a real inflection, never a misspelling.
    words |= {w + "ە" for w in list(words) if not w.endswith("ە")}
    return words


SORANI_WORDS = _build_wordlist()
# Index by (length, first letter) for fast candidate lookup.
_BY_LENGTH = collections.defaultdict(list)
for _w in SORANI_WORDS:
    _BY_LENGTH[(len(_w), _w[0])].append(_w)
_CONFUSION_PARTNERS = collections.defaultdict(set)
for _a, _b in _CONFUSIONS:
    _CONFUSION_PARTNERS[_a].add(_b)
    _CONFUSION_PARTNERS[_b].add(_a)


def _edit_distance(a, b, cap):
    """Weighted Damerau-Levenshtein; confusion substitutions are cheap.

    Returns a value > cap as soon as the distance provably exceeds cap.
    """
    la, lb = len(a), len(b)
    if abs(la - lb) > 2:
        return cap + 1
    prev2 = None
    prev = [float(j) for j in range(lb + 1)]
    for i in range(1, la + 1):
        cur = [float(i)] + [0.0] * lb
        row_min = cur[0]
        for j in range(1, lb + 1):
            ca, cb = a[i - 1], b[j - 1]
            if ca == cb:
                sub = prev[j - 1]
            elif frozenset((ca, cb)) in _CONFUSION_PAIRS:
                sub = prev[j - 1] + 0.3
            else:
                sub = prev[j - 1] + 1.0
            delete = prev[j] + (0.6 if ca in _VOWELS else 1.0)
            insert = cur[j - 1] + (0.6 if cb in _VOWELS else 1.0)
            best = min(sub, delete, insert)
            if (prev2 is not None and j > 1
                    and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]):
                best = min(best, prev2[j - 2] + 0.7)  # transposition
            cur[j] = best
            row_min = min(row_min, best)
        if row_min > cap:
            return cap + 1
        prev2, prev = prev, cur
    return prev[lb]


def _threshold(length):
    if length <= 2:
        return 0.35
    if length == 3:
        return 0.65
    if length <= 5:
        return 1.0
    if length <= 8:
        return 1.3
    return 1.6


def _correct_token(token):
    """Return (corrected_token, meaningful_change)."""
    normalized = normalize_sorani_chars(token)
    if normalized in MISSPELLINGS:
        fixed = MISSPELLINGS[normalized]
        return fixed, fixed != normalized
    if token in MISSPELLINGS:
        fixed = MISSPELLINGS[token]
        return fixed, fixed != normalized
    if normalized in SORANI_WORDS:
        # Only Arabic-keyboard letter normalisation, if anything.
        return normalized, False
    if len(normalized) < 3 or not re.fullmatch(r"[ء-يٮ-ە]+", normalized):
        return normalized, False
    cap = _threshold(len(normalized))
    first = normalized[0]
    scored = []
    firsts = {first} | _CONFUSION_PARTNERS.get(first, set())
    for length in range(max(2, len(normalized) - 2), len(normalized) + 3):
        for cand_first in firsts:
            for cand in _BY_LENGTH.get((length, cand_first), ()):
                dist = _edit_distance(normalized, cand, cap)
                if dist <= cap:
                    scored.append((dist, cand))
    if not scored:
        return normalized, False
    scored.sort()
    best_dist, best = scored[0]
    if normalized[:-1] == best and normalized[-1] in _VOWELS:
        return normalized, False
    # Ambiguous correction (another word just as close): leave it alone.
    if len(scored) > 1 and scored[1][0] - best_dist < 0.25 \
            and scored[1][1] != best:
        return normalized, False
    return best, best != normalized


_TOKEN_RE = re.compile(r"[ء-يٮ-ە]+")
_QUESTION_ENDINGS = {"چۆنیت", "چییە", "کوێیە", "کوێیت", "کەیە", "چەندە",
                     "چۆنە", "دەزانیت", "دەتوانیت"}

# Multi-word joins (Gemini Pro review): split compound words written
# apart. Applied before token correction; each is unambiguous.
_MULTIWORD_JOINS = {
    "نەخۆش خانە": "نەخۆشخانە", "خۆشە ویست": "خۆشەویست",
    "بە خێر بێیت": "بەخێربێیت", "بە خێربێیت": "بەخێربێیت",
    "لە گەڵ": "لەگەڵ", "لەبەر ئەوەی": "لەبەرئەوەی",
    "هیوا دارم": "هیوادارم", "پێنج شەممە": "پێنجشەممە",
    "ئەنجام ئەدەین": "ئەنجام دەدەین",
}

class Correction(collections.namedtuple(
        "Correction", ["text", "changed", "meaningful"])):
    """Result of correct_sorani: corrected text + whether to show it."""
    __slots__ = ()


def correct_sorani(text):
    """Correct likely Sorani misspellings.

    Returns Correction(text, changed, meaningful). `meaningful` is True
    only when a real spelling fix happened (not mere Arabic-keyboard
    letter normalisation like ي->ی), i.e. when a "did you mean" line
    is worth showing. Punctuation, numbers and Latin words are kept.
    """
    meaningful = False
    original = text
    for wrong, right in _MULTIWORD_JOINS.items():
        if wrong in text:
            text = text.replace(wrong, right)
            meaningful = True
    tokens = _TOKEN_RE.findall(text)
    out = []
    pos = 0
    prev_corrected = None
    for match in _TOKEN_RE.finditer(text):
        out.append(text[pos:match.start()])
        token = match.group(0)
        # چۆنە means "how is it" in general, but after a greeting (or
        # alone) the user almost always means چۆنیت "how are you".
        if normalize_sorani_chars(token) == "چۆنە" and (
                prev_corrected in ("سڵاو", None) and len(tokens) <= 3):
            corrected, changed = "چۆنیت", True
        else:
            corrected, changed = _correct_token(token)
        meaningful = meaningful or changed
        prev_corrected = corrected.split()[-1]
        out.append(corrected)
        pos = match.end()
    out.append(text[pos:])
    corrected_text = "".join(out)
    return Correction(corrected_text, corrected_text != original, meaningful)


def did_you_mean_line(corrected_text):
    """«مەبەستت ئەوە بوو؟ سڵاو چۆنیت؟» display line for a correction."""
    shown = corrected_text.strip()
    words = _TOKEN_RE.findall(shown)
    if words and words[-1] in _QUESTION_ENDINGS \
            and not shown.endswith(("؟", "?", "!", ".")):
        shown += "؟"
    return f"مەبەستت ئەوە بوو؟ {shown}"


# ---------------------------------------------------------------------------
# Phrase dictionary: common expressions overriding the model
# ---------------------------------------------------------------------------
# Each row: (ckb, en, ar, fa, tr); "|" separates aliases of one language.
# Any pair among the five languages is served from the same row, so e.g.
# ar->ckb and ckb->tr both hit the greeting row.
_PHRASE_ROWS = [
    ("سڵاو", "hello|hi|hey", "مرحبا|السلام عليكم|أهلا", "سلام|درود", "merhaba|selam"),
    ("سڵاو، چۆنیت؟|سڵاو چۆنیت", "hello, how are you|hi, how are you",
     "مرحبا، كيف حالك", "سلام، چطوری", "merhaba, nasılsın"),
    ("سڵاو، ئەمڕۆ چۆنیت؟", "hello, how are you today|hi, how are you today",
     "مرحبا، كيف حالك اليوم", "سلام، امروز چطوری", "merhaba, bugün nasılsın"),
    ("چۆنیت؟|چۆنیت", "how are you", "كيف حالك|كيفك", "چطوری|چطور هستی|حالت چطور است",
     "nasılsın|nasılsınız"),
    ("باشم، سوپاس|باشم سوپاس", "i'm fine, thank you|i am fine, thank you|fine, thanks",
     "أنا بخير، شكرا", "خوبم، ممنون", "iyiyim, teşekkür ederim"),
    ("باشم", "i'm fine|i am fine|i'm good", "أنا بخير", "خوبم", "iyiyim"),
    ("بەیانی باش", "good morning", "صباح الخير", "صبح بخیر", "günaydın"),
    ("ڕۆژباش", "good day", "نهارك سعيد|طاب يومك", "روز بخیر", "iyi günler"),
    ("ئێوارە باش", "good evening|good afternoon", "مساء الخير", "عصر بخیر|عصرانه بخیر",
     "iyi akşamlar"),
    ("شەوباش", "good night", "تصبح على خير|ليلة سعيدة", "شب بخیر", "iyi geceler"),
    ("سوپاس", "thank you|thanks", "شكرا|شكراً", "ممنون|مرسی|تشکر", "teşekkür ederim|teşekkürler|sağ ol"),
    ("زۆر سوپاس", "thank you very much|thanks a lot", "شكرا جزيلا|شكراً جزيلاً",
     "خیلی ممنون", "çok teşekkür ederim"),
    ("سوپاست دەکەم", "i thank you|thank you so much", "أشكرك", "از تو ممنونم|از شما ممنونم",
     "sana teşekkür ederim|size teşekkür ederim"),
    ("بەخێربێیت|بەخێربێن", "welcome|you are welcome", "أهلا وسهلا|مرحبا بك",
     "خوش آمدی|خوش آمدید", "hoş geldin|hoş geldiniz"),
    ("شایانی نییە", "you're welcome|you are welcome|don't mention it",
     "عفوا|على الرحب والسعة", "خواهش می‌کنم|قابل نداشت", "rica ederim|bir şey değil"),
    ("تکایە", "please", "من فضلك|رجاء", "لطفا|لطفاً", "lütfen"),
    ("ببوورە|ببورە", "sorry|i'm sorry|excuse me", "آسف|عذرا|عفوا", "ببخشید|معذرت می‌خواهم",
     "özür dilerim|pardon|affedersin"),
    ("بەڵێ", "yes", "نعم", "بله|آره", "evet"),
    ("نا|نەخێر", "no", "لا", "نه|خیر", "hayır"),
    ("خواحافیز|خوات لەگەڵ", "goodbye|bye", "إلى اللقاء|مع السلامة", "خداحافظ",
     "hoşça kal|güle güle"),
    ("دوایی دەتبینمەوە|بە هیوای بینینەوە", "see you later|see you soon",
     "أراك لاحقا|إلى اللقاء قريبا", "بعدا می‌بینمت|به زودی می‌بینمت", "sonra görüşürüz|görüşmek üzere"),
    ("پیرۆزە", "congratulations", "مبروك|تهانينا", "تبریک", "tebrikler|tebrik ederim"),
    ("ڕۆژی لەدایکبوونت پیرۆز بێت", "happy birthday", "عيد ميلاد سعيد",
     "تولدت مبارک", "doğum günün kutlu olsun|iyi ki doğdun"),
    ("ساڵی نوێت پیرۆز بێت", "happy new year", "سنة جديدة سعيدة|كل عام وأنت بخير",
     "سال نو مبارک", "mutlu yıllar|yeni yılın kutlu olsun"),
    ("جەژنت پیرۆز بێت", "eid mubarak|happy eid", "عيد مبارك", "عید مبارک",
     "bayramın kutlu olsun|iyi bayramlar"),
    ("بەختی باش|بە هیوای سەرکەوتن", "good luck", "حظا سعيدا|بالتوفيق",
     "موفق باشی", "bol şans|başarılar"),
    ("خۆشم دەوێیت", "i love you", "أحبك", "دوستت دارم|عاشقتم", "seni seviyorum"),
    ("بیرت دەکەم", "i miss you", "اشتقت إليك|أفتقدك", "دلم برایت تنگ شده",
     "seni özledim|seni özlüyorum"),
    ("ناوت چییە؟|ناوت چییە", "what is your name|what's your name",
     "ما اسمك", "اسمت چیست|اسم شما چیست", "adın ne|ismin ne"),
    ("لە کوێیت؟|لە کوێیت", "where are you", "أين أنت", "کجایی|کجا هستی",
     "neredesin"),
    ("خەڵکی کوێیت؟|خەڵکی کوێیت", "where are you from", "من أين أنت",
     "اهل کجایی", "nerelisin"),
    ("تەمەنت چەندە؟|تەمەنت چەندە", "how old are you", "كم عمرك",
     "چند سالته|چند سال داری", "kaç yaşındasın"),
    ("کاتژمێر چەندە؟|کاتژمێر چەندە", "what time is it", "كم الساعة",
     "ساعت چنده|ساعت چند است", "saat kaç"),
    ("ئەمە چییە؟|ئەمە چییە", "what is this|what's this", "ما هذا",
     "این چیست|این چیه", "bu ne|bu nedir"),
    ("نرخەکەی چەندە؟|نرخەکەی چەندە|ئەمە چەندە", "how much is it|how much does it cost|how much",
     "كم ثمنه|بكم هذا", "قیمتش چنده|چند است", "bu ne kadar|ne kadar"),
    ("تێناگەم", "i don't understand|i do not understand", "لا أفهم",
     "نمی‌فهمم|متوجه نمی‌شوم", "anlamıyorum|anlamadım"),
    ("تێدەگەم", "i understand", "أفهم", "می‌فهمم|متوجه می‌شوم", "anlıyorum|anladım"),
    ("دەتوانیت یارمەتیم بدەیت؟|دەتوانیت یارمەتیم بدەیت",
     "can you help me|could you help me", "هل يمكنك مساعدتي",
     "می‌توانی کمکم کنی|می‌توانید کمکم کنید", "bana yardım edebilir misin"),
    ("یارمەتیم بدە|یارمەتی", "help me|help", "ساعدني|النجدة", "کمکم کن|کمک",
     "bana yardım et|yardım et|imdat"),
    ("پێویستم بە یارمەتییە", "i need help", "أحتاج إلى مساعدة",
     "به کمک نیاز دارم", "yardıma ihtiyacım var"),
    ("دەستشۆرەکە لە کوێیە؟|دەستشۆرەکە لە کوێیە",
     "where is the bathroom|where is the toilet", "أين الحمام",
     "دستشویی کجاست", "tuvalet nerede"),
    ("نەخۆشخانەکە لە کوێیە؟|نەخۆشخانەکە لە کوێیە", "where is the hospital",
     "أين المستشفى", "بیمارستان کجاست", "hastane nerede"),
    ("برسیمە", "i'm hungry|i am hungry", "أنا جائع", "گرسنه‌ام|گرسنمه", "açım"),
    ("تینوومە", "i'm thirsty|i am thirsty", "أنا عطشان", "تشنه‌ام|تشنمه", "susadım"),
    ("ماندووم", "i'm tired|i am tired", "أنا متعب", "خسته‌ام", "yorgunum"),
    ("دڵخۆشم", "i'm happy|i am happy", "أنا سعيد", "خوشحالم", "mutluyum"),
    ("دڵتەنگم", "i'm sad|i am sad", "أنا حزين", "ناراحتم|غمگینم", "üzgünüm"),
    ("نەخۆشم", "i'm sick|i am sick|i'm ill", "أنا مريض", "مریضم|بیمارم", "hastayım"),
    ("ئەمڕۆ", "today", "اليوم", "امروز", "bugün"),
    ("سبەی", "tomorrow", "غدا|غداً", "فردا", "yarın"),
    ("دوێنێ", "yesterday", "أمس", "دیروز", "dün"),
    ("ئێستا", "now", "الآن", "الان|حالا", "şimdi"),
    ("دواتر", "later", "لاحقا|بعدا", "بعدا|بعداً", "sonra"),
    ("لەوانەیە", "maybe|perhaps", "ربما", "شاید", "belki"),
    ("بە دڵنیاییەوە|هەڵبەتە", "of course|certainly", "بالطبع|طبعا",
     "البته|حتماً", "tabii ki|elbette"),
    ("کەمێک چاوەڕێ بکە|چاوەڕێ بکە", "wait a moment|wait", "انتظر لحظة|انتظر",
     "یک لحظه صبر کن|صبر کن", "bir dakika bekle|bekle"),
    ("وەرە ئێرە", "come here", "تعال إلى هنا|تعال هنا", "بیا اینجا", "buraya gel"),
    ("دانیشە", "sit down", "اجلس", "بنشین", "otur"),
    ("هەستە", "stand up|get up", "قف|انهض", "بلند شو|برخیز", "kalk|ayağa kalk"),
    ("با بڕۆین", "let's go|lets go", "هيا نذهب|لنذهب", "بریم|بیا بریم", "hadi gidelim|gidelim"),
    ("ئاگادار بە", "be careful", "انتبه|كن حذرا", "مراقب باش", "dikkatli ol|dikkat et"),
    ("خەم مەخۆ", "don't worry|do not worry", "لا تقلق", "نگران نباش", "endişelenme|merak etme"),
    ("کێشە نییە", "no problem", "لا مشكلة|ليس هناك مشكلة", "مشکلی نیست|اشکالی ندارد",
     "sorun değil|problem yok"),
    ("باشە", "it's okay|it is okay|okay|ok|alright", "لا بأس|حسنا",
     "باشه|خوب است", "tamam|olur"),
    ("زۆر باشە", "very good", "جيد جدا", "خیلی خوبه|خیلی خوب است", "çok iyi"),
    ("نایابە", "excellent|wonderful|great", "ممتاز|رائع", "عالیه|فوق‌العاده است",
     "mükemmel|harika"),
    ("جوانە", "beautiful|it's beautiful", "جميل|إنها جميلة", "زیباست|قشنگه",
     "güzel"),
    ("نازانم", "i don't know|i do not know", "لا أعرف|لا أدري", "نمی‌دانم|نمی‌دونم",
     "bilmiyorum"),
    ("دەزانم", "i know", "أعرف", "می‌دانم|می‌دونم", "biliyorum"),
    ("خۆشحاڵم بە ناسینت", "nice to meet you|pleased to meet you",
     "سعيد بلقائك|تشرفت بمعرفتك", "از آشنایی با تو خوشحالم|خوشبختم",
     "tanıştığımıza memnun oldum|memnun oldum"),
    ("ئاگاداری خۆت بە", "take care", "اعتن بنفسك", "مراقب خودت باش",
     "kendine iyi bak"),
    ("خوا بتپارێزێت", "god bless you|may god protect you", "بارك الله فيك|حفظك الله",
     "خدا حفظت کند", "allah korusun|tanrı seni korusun"),
    ("نۆشی گیانت بێت", "bon appetit|enjoy your meal", "بالهناء والشفاء|شهية طيبة",
     "نوش جان", "afiyet olsun"),
    ("بە هیوای چاکبوونەوەت|بە هیوای چاکبوونەوە", "get well soon",
     "أتمنى لك الشفاء العاجل|سلامتك", "امیدوارم زود خوب شوی", "geçmiş olsun"),
    ("پۆلیس بانگ بکە", "call the police", "اتصل بالشرطة", "به پلیس زنگ بزن",
     "polisi ara"),
    ("بوەستە", "stop", "قف|توقف", "بایست|ایست", "dur"),
    ("دەرگاکە بکەرەوە", "open the door", "افتح الباب", "در را باز کن", "kapıyı aç"),
    ("دەرگاکە دابخە", "close the door", "أغلق الباب", "در را ببند", "kapıyı kapat"),
    ("چەپ", "left", "يسار|اليسار", "چپ", "sol"),
    ("ڕاست", "right", "يمين|اليمين", "راست", "sağ"),
    ("نزیکە", "it's near|near|close", "قريب|إنه قريب", "نزدیک است|نزدیکه", "yakın"),
    ("دوورە", "it's far|far", "بعيد|إنه بعيد", "دور است|دوره", "uzak"),
    ("گەورە", "big|large", "كبير", "بزرگ", "büyük"),
    ("بچووک", "small|little", "صغير", "کوچک", "küçük"),
    ("گەرم", "hot|warm", "حار|ساخن", "گرم", "sıcak"),
    ("سارد", "cold", "بارد", "سرد", "soğuk"),
    ("ئاو", "water", "ماء", "آب", "su"),
    ("خواردن", "food", "طعام|أكل", "غذا|خوراک", "yemek"),
    ("چا", "tea", "شاي", "چای", "çay"),
    ("قاوە", "coffee", "قهوة", "قهوه", "kahve"),
    ("نان", "bread", "خبز", "نان", "ekmek"),
    ("ماڵ", "house|home", "بيت|منزل", "خانه", "ev"),
    ("قوتابخانە", "school", "مدرسة", "مدرسه", "okul"),
    ("نەخۆشخانە", "hospital", "مستشفى", "بیمارستان", "hastane"),
    ("بازاڕ", "market|bazaar", "سوق", "بازار", "pazar|çarşı"),
    ("شار", "city", "مدينة", "شهر", "şehir"),
    ("گوند", "village", "قرية", "روستا", "köy"),
    ("هاوڕێ", "friend", "صديق", "دوست|رفیق", "arkadaş|dost"),
    ("خێزان", "family", "عائلة|أسرة", "خانواده", "aile"),
    ("دایک", "mother|mom", "أم|والدة", "مادر", "anne"),
    ("باوک", "father|dad", "أب|والد", "پدر", "baba"),
    ("برا", "brother", "أخ", "برادر", "kardeş|erkek kardeş"),
    ("خوشک", "sister", "أخت", "خواهر", "kız kardeş"),
    ("منداڵ", "child|kid", "طفل", "کودک|بچه", "çocuk"),
    ("پیاو", "man", "رجل", "مرد", "adam|erkek"),
    ("ژن", "woman", "امرأة", "زن", "kadın"),
    ("خۆشەویستی", "love", "حب", "عشق|دوست داشتن", "aşk|sevgi"),
    ("ئاشتی", "peace", "سلام", "صلح|آشتی", "barış"),
    ("ئازادی", "freedom|liberty", "حرية", "آزادی", "özgürlük"),
    ("کوردستان", "kurdistan", "كردستان", "کردستان", "kürdistan"),
    ("کوردی", "kurdish", "كردي|الكردية", "کردی", "kürtçe"),
    ("ئینگلیزی", "english", "إنجليزي|الإنجليزية", "انگلیسی", "ingilizce"),
    ("زمان", "language|tongue", "لغة", "زبان", "dil"),
    ("کتێب", "book", "كتاب", "کتاب", "kitap"),
    ("مۆبایل", "phone|mobile phone", "هاتف|جوال", "تلفن|موبایل", "telefon"),
    ("ئۆتۆمبێل", "car", "سيارة", "ماشین|خودرو", "araba"),
    ("پارە", "money", "مال|نقود", "پول", "para"),
    ("کات", "time", "وقت|زمن", "وقت|زمان", "zaman|vakit"),
    ("ڕۆژ", "day", "يوم", "روز", "gün"),
    ("شەو", "night", "ليل", "شب", "gece"),
    ("هەفتە", "week", "أسبوع", "هفته", "hafta"),
    ("مانگ", "month|moon", "شهر|قمر", "ماه", "ay"),
    ("ساڵ", "year", "سنة|عام", "سال", "yıl|sene"),
    ("یەک", "one", "واحد", "یک", "bir"),
    ("دوو", "two", "اثنان", "دو", "iki"),
    ("سێ", "three", "ثلاثة", "سه", "üç"),
    ("چوار", "four", "أربعة", "چهار", "dört"),
    ("پێنج", "five", "خمسة", "پنج", "beş"),
    ("شەش", "six", "ستة", "شش", "altı"),
    ("حەوت", "seven", "سبعة", "هفت", "yedi"),
    ("هەشت", "eight", "ثمانية", "هشت", "sekiz"),
    ("نۆ", "nine", "تسعة", "نه", "dokuz"),
    ("دە", "ten", "عشرة", "ده", "on"),
    ("هێواشتر قسە بکە", "speak slowly|please speak slowly", "تحدث ببطء",
     "آهسته‌تر صحبت کن", "daha yavaş konuş"),
    ("دووبارە بیڵێوە|دووبارەی بکەرەوە", "say it again|repeat please|please repeat",
     "قل ذلك مرة أخرى|كرر من فضلك", "دوباره بگو|لطفا تکرار کن",
     "tekrar söyle|lütfen tekrar et"),
    ("ئینگلیزی دەزانیت؟|ئینگلیزی دەزانیت", "do you speak english",
     "هل تتحدث الإنجليزية", "انگلیسی بلدی|انگلیسی صحبت می‌کنی",
     "ingilizce biliyor musun"),
    ("کوردی دەزانیت؟|کوردی دەزانیت", "do you speak kurdish",
     "هل تتحدث الكردية", "کردی بلدی|کردی صحبت می‌کنی", "kürtçe biliyor musun"),
    ("پارەم نییە", "i have no money|i don't have money", "ليس لدي مال",
     "پول ندارم", "param yok"),
    ("دەمەوێت بچم", "i want to go", "أريد أن أذهب", "می‌خواهم بروم", "gitmek istiyorum"),
    ("ناتوانم", "i can't|i cannot", "لا أستطيع", "نمی‌توانم", "yapamam|edemem"),
    ("دەتوانم", "i can", "أستطيع", "می‌توانم", "yapabilirim|edebilirim"),
    ("هەواڵەکە چییە؟|هەواڵ چییە", "what's the news|what is the news",
     "ما هي الأخبار", "چه خبر", "haberler ne|ne haber"),
    ("زۆر جوانە", "very beautiful", "جميل جدا", "خیلی زیباست", "çok güzel"),
    ("ئەمە زۆر گرانە", "this is very expensive|it's too expensive",
     "هذا غال جدا", "این خیلی گران است", "bu çok pahalı"),
    ("هەرزانە", "it's cheap|cheap", "رخيص|إنه رخيص", "ارزان است", "ucuz"),
    ("گرانە", "it's expensive|expensive", "غال|إنه غال", "گران است", "pahalı"),
    # Gemini Pro daily phrases (2026-12-25)
    ("بەیانیت باش", "good morning", "صباح الخير", "صبح بخیر", "günaydın"),
    ("ئێوارەت باش", "good evening", "مساء الخير", "عصر بخیر", "iyi akşamlar"),
    ("شەوت شاد", "good night", "تصبح على خير", "شب بخیر", "iyi geceler"),
    ("شایەنی نییە", "you're welcome|you are welcome", "عفواً", "خواهش می‌کنم", "rica ederim"),
    ("ببوورە", "excuse me|sorry", "عذراً|آسف", "ببخشید", "özür dilerim"),
    ("دەستت خۆش بێت", "well done", "تسلم يدك", "دستت درد نکنه", "eline sağlık"),
    ("ئەم شوێنە لە کوێیە؟", "where is this place", "أين هذا المكان", "این مکان کجاست", "bu yer nerede"),
    ("دەستشۆرەکە لە کوێیە؟", "where is the restroom|where is the toilet", "أين دورة المياه", "دستشویی کجاست", "tuvalet nerede"),
    ("چۆن بچم بۆ بازاڕ؟", "how do i get to the market", "كيف أذهب إلى السوق", "چطور به بازار بروم", "pazara nasıl gidebilirim"),
    ("ڕاستەوخۆ بڕۆ", "go straight ahead|go straight", "اذهب مباشرة", "مستقیم برو", "düz git"),
    ("بپێچەرەوە بە دەستی ڕاستدا", "turn right", "انعطف يميناً", "به راست بپیچ", "sağa dön"),
    ("ئایا لێرەوە دوورە؟", "is it far from here", "هل هو بعيد من هنا", "آیا از اینجا دور است", "buradan uzak mı"),
    ("ئەمە بە چەندە؟", "how much is this", "بكم هذا", "این چند است", "bu ne kadar"),
    ("زۆر گرانە", "it is too expensive|it's too expensive", "إنه غالٍ جداً", "خیلی گران است", "çok pahalı"),
    ("دەتوانیت داشکاندنی بۆ بکەیت؟", "can you give a discount", "هل يمكنك عمل خصم", "می‌توانید تخفیف بدهید", "indirim yapabilir misiniz"),
    ("ئەمەم دەوێت", "i want this", "أريد هذا", "این را می‌خواهم", "bunu istiyorum"),
    ("ئایا قەبارەی گەورەترتان هەیە؟", "do you have a larger size", "هل لديكم مقاس أكبر", "آیا سایز بزرگ‌تر دارید", "daha büyük bedeni var mı"),
    ("دەتوانم بە کارت پارە بدەم؟", "can i pay by card", "هل يمكنني الدفع بالبطاقة", "می‌توانم با کارت پرداخت کنم", "kartla ödeyebilir miyim"),
    ("فڕۆکەخانە لە کوێیە؟", "where is the airport", "أين المطار", "فرودگاه کجاست", "havalimanı nerede"),
    ("بلیتێکم دەوێت", "i want a ticket", "أريد تذكرة", "یک بلیط می‌خواهم", "bir bilet istiyorum"),
    ("پاسپۆرتەکەم ون بووە", "i lost my passport", "فقدت جواز سفري", "گذرنامه‌ام گم شده است", "pasaportumu kaybettim"),
    ("شەمەندەفەرەکە کەی دەڕوات؟", "when does the train leave", "متى يغادر القطار", "قطار کی حرکت می‌کند", "tren ne zaman kalkıyor"),
    ("ژوورێکم بۆ یەک شەو دەوێت", "i want a room for one night", "أريد غرفة لليلة واحدة", "یک اتاق برای یک شب می‌خواهم", "bir gecelik oda istiyorum"),
    ("دەتوانیت تاکسییەکم بۆ بانگ بکەیت؟", "can you call a taxi for me", "هل يمكنك طلب سيارة أجرة لي", "می‌توانید برایم تاکسی بگیرید", "benim için bir taksi çağırabilir misiniz"),
    # Gemini Pro daily words (2026-12-25, second list)
    ("دەرمان", "medicine", "دواء", "دارو", "ilaç"),
    ("پزیشک", "doctor", "طبيب", "پزشک", "doktor"),
    ("سەرم دێشێت", "i have a headache", "لدي صداع", "سرم درد می‌کند", "başım ağrıyor"),
    ("تاقیکردنەوە", "exam", "امتحان", "امتحان", "sınav"),
    ("کار", "work|job", "عمل", "کار", "iş"),
    ("کۆبوونەوە", "meeting", "اجتماع", "جلسه", "toplantı"),
    ("مووچە", "salary", "راتب", "حقوق", "maaş"),
    ("فەرمانبەر", "employee", "موظف", "کارمند", "çalışan"),
    ("کەشوهەوا", "weather", "الطقس", "آب‌وهوا", "hava durumu"),
    ("باران دەبارێت", "it is raining", "إنها تمطر", "باران می‌بارد", "yağmur yağıyor"),
    ("ئەمڕۆ گەرمە", "today is hot", "اليوم حار", "امروز گرم است", "bugün sıcak"),
    ("ساردە", "it is cold", "الجو بارد", "هوا سرد است", "hava soğuk"),
    ("خواردنەکە خۆشە", "the food is delicious", "الطعام لذيذ", "غذا خوشمزه است", "yemek lezzetli"),
    ("برسیمە|برسمە", "i am hungry|i'm hungry", "أنا جائع", "گرسنه‌ام", "açım"),
    # Expanded wordlist 2026-12-25 (health/school/work/weather/family/food/emergencies)
    ('سەرم دەئێشێت', 'My head hurts', 'رأسي يؤلمني', 'سرم درد می\u200cکند', 'Başım ağrıyor'),
    ('گەدەم دەئێشێت', 'My stomach hurts', 'معدتي تؤلمني', 'معده\u200cام درد می\u200cکند', 'Midem ağrıyor'),
    ('تام هەیە', 'I have a fever', 'لديّ حمّى', 'تب دارم', 'Ateşim var'),
    ('کۆکەم هەیە', 'I have a cough', 'لديّ سعال', 'سرفه می\u200cکنم', 'Öksürüyorum'),
    ('پێویستم بە پزیشکە', 'I need a doctor', 'أحتاج إلى طبيب', 'به پزشک نیاز دارم', 'Bir doktora ihtiyacım var'),
    ('دەرمانەکەم لە کوێ بکڕم؟', 'Where can I buy my medicine?', 'أين أشتري دوائي؟', 'دارویم را از کجا بخرم؟', 'İlacımı nereden alabilirim?'),
    ('ئەم دەرمانە چۆن بەکاربهێنم؟', 'How should I take this medicine?', 'كيف أستعمل هذا الدواء؟', 'این دارو را چطور مصرف کنم؟', 'Bu ilacı nasıl kullanmalıyım?'),
    ('هەستیاریم بە تۆز هەیە', 'I am allergic to dust', 'لديّ حساسية من الغبار', 'به گرد و غبار حساسیت دارم', 'Toza alerjim var'),
    ('پشتم دەئێشێت', 'My back hurts', 'ظهري يؤلمني', 'کمرم درد می\u200cکند', 'Sırtım ağrıyor'),
    ('ددانم دەئێشێت', 'My tooth hurts', 'سنّي يؤلمني', 'دندانم درد می\u200cکند', 'Dişim ağrıyor'),
    ('هەست بە باشی ناکەم', "I don't feel well", 'لا أشعر أنني بخير', 'حالم خوب نیست', 'Kendimi iyi hissetmiyorum'),
    ('ئێستا باشترم', 'I feel better now', 'أشعر بتحسّن الآن', 'الان بهترم', 'Şimdi daha iyiyim'),
    ('چاوم باش نابینێت', "I can't see well", 'لا أرى جيدًا', 'خوب نمی\u200cبینم', 'İyi göremiyorum'),
    ('فشاری خوێنم بەرزە', 'My blood pressure is high', 'ضغط دمي مرتفع', 'فشار خونم بالاست', 'Tansiyonum yüksek'),
    ('دەمەوێت کاتێک بۆ پشکنین بگرم', 'I want to make an appointment for a check-up', 'أريد حجز موعد للفحص', 'می\u200cخواهم برای معاینه وقت بگیرم', 'Muayene için randevu almak istiyorum'),
    ('قوتابخانەکەم خۆش دەوێت', 'I love my school', 'أحبّ مدرستي', 'مدرسه\u200cام را دوست دارم', 'Okulumu seviyorum'),
    ('وانەکەم تەواو کرد', 'I finished my lesson', 'أنهيت درسي', 'درسم را تمام کردم', 'Dersimi bitirdim'),
    ('ئەرکی ماڵەوەم هەیە', 'I have homework', 'لديّ واجب منزلي', 'تکلیف دارم', 'Ödevim var'),
    ('تاقیکردنەوەمان سبەیە', 'Our exam is tomorrow', 'امتحاننا غدًا', 'امتحانمان فرداست', 'Sınavımız yarın'),
    ('مامۆستا، دەتوانم پرسیار بکەم؟', 'Teacher, can I ask a question?', 'أستاذ، هل يمكنني أن أسأل؟', 'معلم، می\u200cتوانم سؤال بپرسم؟', 'Öğretmenim, soru sorabilir miyim?'),
    ('لە وانەکە تێنەگەیشتم', "I didn't understand the lesson", 'لم أفهم الدرس', 'درس را نفهمیدم', 'Dersi anlamadım'),
    ('کتێبەکەم لە ماڵەوە لەبیر کرد', 'I forgot my book at home', 'نسيت كتابي في البيت', 'کتابم را در خانه جا گذاشتم', 'Kitabımı evde unuttum'),
    ('پۆلەکەمان گەورەیە', 'Our classroom is big', 'صفّنا كبير', 'کلاس ما بزرگ است', 'Sınıfımız büyük'),
    ('ئەمڕۆ وەرزشمان هەیە', 'We have sports today', 'لدينا رياضة اليوم', 'امروز ورزش داریم', 'Bugün spor dersimiz var'),
    ('هاوپۆلەکەم یارمەتیی دام', 'My classmate helped me', 'ساعدني زميلي في الصف', 'هم\u200cکلاسی\u200cام به من کمک کرد', 'Sınıf arkadaşım bana yardım etti'),
    ('دەمەوێت بە باشی فێری ئینگلیزی ببم', 'I want to learn English well', 'أريد أن أتعلّم الإنجليزية جيدًا', 'می\u200cخواهم انگلیسی را خوب یاد بگیرم', 'İngilizceyi iyi öğrenmek istiyorum'),
    ('خوێندن داهاتوو دەگۆڕێت', 'Education changes the future', 'التعليم يغيّر المستقبل', 'تحصیل آینده را تغییر می\u200cدهد', 'Eğitim geleceği değiştirir'),
    ('کارەکەم لە کاتژمێر هەشت دەست پێ دەکات', "My work starts at eight o'clock", 'يبدأ عملي في الساعة الثامنة', 'کارم ساعت هشت شروع می\u200cشود', 'İşim saat sekizde başlıyor'),
    ('کۆبوونەوەمان هەیە', 'We have a meeting', 'لدينا اجتماع', 'جلسه داریم', 'Toplantımız var'),
    ('ڕاپۆرتەکە ئامادەیە', 'The report is ready', 'التقرير جاهز', 'گزارش آماده است', 'Rapor hazır'),
    ('مووچەکەم ئەم مانگە وەرگرت', 'I received my salary this month', 'استلمت راتبي هذا الشهر', 'حقوقم را این ماه گرفتم', 'Bu ay maaşımı aldım'),
    ('پێویستم بە پشووە', 'I need a break', 'أحتاج إلى استراحة', 'به استراحت نیاز دارم', 'Dinlenmeye ihtiyacım var'),
    ('هاوکارەکەم زۆر یارمەتیدەرە', 'My colleague is very helpful', 'زميلي في العمل متعاون جدًا', 'همکارم خیلی کمک می\u200cکند', 'İş arkadaşım çok yardımsever'),
    ('ئەم کارە دەبێت ئەمڕۆ تەواو بکرێت', 'This work must be finished today', 'يجب إنهاء هذا العمل اليوم', 'این کار باید امروز تمام شود', 'Bu iş bugün bitirilmeli'),
    ('بەڕێوەبەرەکە داوای کرد', 'The manager asked for it', 'طلب المدير ذلك', 'مدیر آن را خواست', 'Müdür bunu istedi'),
    ('دەتوانم لە ماڵەوە کار بکەم؟', 'Can I work from home?', 'هل يمكنني العمل من البيت؟', 'می\u200cتوانم از خانه کار کنم؟', 'Evden çalışabilir miyim?'),
    ('کاتێکی زیاترم دەوێت بۆ تەواوکردنی', 'I need more time to finish it', 'أحتاج إلى وقت أكثر لإنهائه', 'برای تمام کردنش وقت بیشتری می\u200cخواهم', 'Bitirmek için daha fazla zamana ihtiyacım var'),
    ('کارێکی نوێم دۆزیوەتەوە', 'I found a new job', 'وجدت عملًا جديدًا', 'کار جدیدی پیدا کرده\u200cام', 'Yeni bir iş buldum'),
    ('لە کارەکەم ڕازیم', 'I am happy with my job', 'أنا راضٍ عن عملي', 'از کارم راضی\u200cام', 'İşimden memnunum'),
    ('ئەمڕۆ هەوا زۆر گەرمە', 'The weather is very hot today', 'الجو حار جدًا اليوم', 'امروز هوا خیلی گرم است', 'Bugün hava çok sıcak'),
    ('بەفر دەبارێت لە شاخەکان', 'It is snowing in the mountains', 'يتساقط الثلج في الجبال', 'در کوه\u200cها برف می\u200cبارد', 'Dağlarda kar yağıyor'),
    ('هەوا ساردە، چاکەتەکەت لەبەر بکە', 'It is cold, wear your jacket', 'الجو بارد، البس سترتك', 'هوا سرد است، کتت را بپوش', 'Hava soğuk, ceketini giy'),
    ('ئاسمان ساماڵە', 'The sky is clear', 'السماء صافية', 'آسمان صاف است', 'Gökyüzü açık'),
    ('با زۆرە ئەمڕۆ', 'It is very windy today', 'الرياح قوية اليوم', 'امروز باد زیادی می\u200cوزد', 'Bugün çok rüzgar var'),
    ('سبەی هەوا خۆش دەبێت', 'The weather will be nice tomorrow', 'سيكون الجو جميلًا غدًا', 'فردا هوا خوب می\u200cشود', 'Yarın hava güzel olacak'),
    ('تەم هەیە لە ڕێگاکەدا', 'There is fog on the road', 'يوجد ضباب على الطريق', 'در جاده مه هست', 'Yolda sis var'),
    ('بروسکە دەدات', 'There is lightning', 'يوجد برق', 'رعد و برق می\u200cزند', 'Şimşek çakıyor'),
    ('بەهارە و گوڵەکان دەپشکوێن', 'It is spring and the flowers are blooming', 'إنه الربيع والزهور تتفتّح', 'بهار است و گل\u200cها شکوفه می\u200cدهند', 'Bahar geldi, çiçekler açıyor'),
    ('کاتژمێر حەوت و نیوە', 'It is half past seven', 'الساعة السابعة والنصف', 'ساعت هفت و نیم است', 'Saat yedi buçuk'),
    ('سبەی بەیانی دەتبینم', 'I will see you tomorrow morning', 'أراك غدًا صباحًا', 'فردا صبح می\u200cبینمت', 'Yarın sabah görüşürüz'),
    ('دوێنێ شەو درەنگ خەوتم', 'I slept late last night', 'نمت متأخرًا الليلة الماضية', 'دیشب دیر خوابیدم', 'Dün gece geç uyudum'),
    ('هەفتەی داهاتوو دەگەڕێمەوە', 'I will return next week', 'سأعود الأسبوع المقبل', 'هفته آینده برمی\u200cگردم', 'Gelecek hafta döneceğim'),
    ('مانگێکە لێرەم', 'I have been here for a month', 'أنا هنا منذ شهر', 'یک ماه است که اینجام', 'Bir aydır buradayım'),
    ('یەکەم جارمە دێمە ئێرە', 'This is my first time coming here', 'هذه أول مرة آتي فيها إلى هنا', 'اولین بارم است که به اینجا می\u200cآیم', 'Buraya ilk kez geliyorum'),
    ('دوو سەعات چاوەڕێم کرد', 'I waited for two hours', 'انتظرت ساعتين', 'دو ساعت منتظر ماندم', 'İki saat bekledim'),
    ('نیوەڕۆ نان دەخۆین', 'We eat lunch at noon', 'نتناول الغداء ظهرًا', 'ظهر ناهار می\u200cخوریم', 'Öğlen yemek yiyoruz'),
    ('ئێوارە دەچینە دەرەوە', 'We go out in the evening', 'نخرج في المساء', 'عصر بیرون می\u200cرویم', 'Akşam dışarı çıkıyoruz'),
    ('لە کاتژمێر نۆدا لێرە بە', "Be here at nine o'clock", 'كن هنا في الساعة التاسعة', 'ساعت نه اینجا باش', 'Saat dokuzda burada ol'),
    ('دایکم لە ماڵەوەیە', 'My mother is at home', 'أمي في البيت', 'مادرم در خانه است', 'Annem evde'),
    ('باوکم لە کارە', 'My father is at work', 'أبي في العمل', 'پدرم سر کار است', 'Babam işte'),
    ('خوشکەکەم لە من گەورەترە', 'My sister is older than me', 'أختي أكبر مني', 'خواهرم از من بزرگ\u200cتر است', 'Kız kardeşim benden büyük'),
    ('براکەم لە هەولێر دەژی', 'My brother lives in Erbil', 'أخي يعيش في أربيل', 'برادرم در اربیل زندگی می\u200cکند', "Erkek kardeşim Erbil'de yaşıyor"),
    ('منداڵەکان لە باخچە یاری دەکەن', 'The children are playing in the garden', 'الأطفال يلعبون في الحديقة', 'بچه\u200cها در باغ بازی می\u200cکنند', 'Çocuklar bahçede oynuyor'),
    ('داپیرەم چیرۆک دەگێڕێتەوە', 'My grandmother tells stories', 'جدّتي تروي القصص', 'مادربزرگم قصه می\u200cگوید', 'Büyükannem hikayeler anlatıyor'),
    ('خێزانەکەمان گەورەیە', 'Our family is big', 'عائلتنا كبيرة', 'خانواده ما بزرگ است', 'Ailemiz büyük'),
    ('هاوسەرەکەم یارمەتیی دام', 'My spouse helped me', 'ساعدني زوجي', 'همسرم به من کمک کرد', 'Eşim bana yardım etti'),
    ('کچەکەم دەچێتە قوتابخانە', 'My daughter goes to school', 'ابنتي تذهب إلى المدرسة', 'دخترم به مدرسه می\u200cرود', 'Kızım okula gidiyor'),
    ('کوڕەکەم حەزی لە تۆپی پێیە', 'My son loves football', 'ابني يحب كرة القدم', 'پسرم فوتبال دوست دارد', 'Oğlum futbolu seviyor'),
    ('برنج و مریشکم دەوێت', 'I want rice and chicken', 'أريد أرزًا ودجاجًا', 'برنج و مرغ می\u200cخواهم', 'Pilav ve tavuk istiyorum'),
    ('چایەکە زۆر گەرمە', 'The tea is very hot', 'الشاي حار جدًا', 'چای خیلی داغ است', 'Çay çok sıcak'),
    ('نانەکە تازەیە', 'The bread is fresh', 'الخبز طازج', 'نان تازه است', 'Ekmek taze'),
    ('ئەم خواردنە زۆر بەتامە', 'This food is very delicious', 'هذا الطعام لذيذ جدًا', 'این غذا خیلی خوشمزه است', 'Bu yemek çok lezzetli'),
    ('کەمێک خوێی تێبکە', 'Add a little salt', 'أضف قليلًا من الملح', 'کمی نمک اضافه کن', 'Biraz tuz ekle'),
    ('حەزم لە شیرینییە', 'I like sweets', 'أحبّ الحلويات', 'شیرینی دوست دارم', 'Tatlıları severim'),
    ('قاوەکە بێ شەکر بخۆرەوە', 'Drink the coffee without sugar', 'اشرب القهوة دون سكر', 'قهوه را بدون شکر بنوش', 'Kahveyi şekersiz iç'),
    ('میوەکە شیرینە', 'The fruit is sweet', 'الفاكهة حلوة', 'میوه شیرین است', 'Meyve tatlı'),
    ('ئاوەکە ساردە', 'The water is cold', 'الماء بارد', 'آب سرد است', 'Su soğuk'),
    ('دۆڵمە خواردنێکی کوردییە', 'Dolma is a Kurdish dish', 'الدولمة طبق كردي', 'دلمه یک غذای کردی است', 'Dolma bir Kürt yemeğidir'),
    ('هێشتا برسیمە', 'I am still hungry', 'ما زلت جائعًا', 'هنوز گرسنه\u200cام', 'Hâlâ açım'),
    ('تێر بووم، سوپاس', 'I am full, thank you', 'شبعت، شكرًا', 'سیر شدم، ممنون', 'Doydum, teşekkür ederim'),
    ('بازاڕەکە لە کوێیە؟', 'Where is the market?', 'أين السوق؟', 'بازار کجاست؟', 'Pazar nerede?'),
    ('ڕاست بڕۆ، دواتر بپیچەرەوە بۆ چەپ', 'Go straight, then turn left', 'امضِ مباشرة ثم انعطف يسارًا', 'مستقیم برو، بعد به چپ بپیچ', 'Düz git, sonra sola dön'),
    ('وێستگەی پاسەکە نزیکە', 'The bus station is nearby', 'محطة الحافلات قريبة', 'ایستگاه اتوبوس نزدیک است', 'Otobüs durağı yakın'),
    ('ئەم شەقامە دەچێتە کوێ؟', 'Where does this street go?', 'إلى أين يؤدي هذا الشارع؟', 'این خیابان به کجا می\u200cرود؟', 'Bu cadde nereye gidiyor?'),
    ('مزگەوتەکە لە پشت ئەم بینایەیە', 'The mosque is behind this building', 'المسجد خلف هذا المبنى', 'مسجد پشت این ساختمان است', 'Cami bu binanın arkasında'),
    ('پارکەکە لە تەنیشت قوتابخانەکەیە', 'The park is next to the school', 'الحديقة بجانب المدرسة', 'پارک کنار مدرسه است', 'Park okulun yanında'),
    ('چۆن دەگەمە فڕۆکەخانە؟', 'How do I get to the airport?', 'كيف أصل إلى المطار؟', 'چطور به فرودگاه برسم؟', 'Havaalanına nasıl giderim?'),
    ('ئەم شوێنە دوورە لە ئێرە؟', 'Is this place far from here?', 'هل هذا المكان بعيد عن هنا؟', 'این مکان از اینجا دور است؟', 'Bu yer buradan uzak mı?'),
    ('لەسەر پردەکە بپەڕەوە', 'Cross the bridge', 'اعبر الجسر', 'از روی پل رد شو', 'Köprüden geç'),
    ('هۆتێلەکە لە ناوەڕاستی شارە', 'The hotel is in the city centre', 'الفندق في وسط المدينة', 'هتل در مرکز شهر است', 'Otel şehir merkezinde'),
    ('دوکانەکە لە گۆشەکەدایە', 'The shop is on the corner', 'المتجر عند الزاوية', 'مغازه سر نبش است', 'Dükkan köşede'),
    ('ڕێگاکە داخراوە', 'The road is closed', 'الطريق مغلق', 'جاده بسته است', 'Yol kapalı'),
    ('یارمەتی بدە، تکایە!', 'Help me, please!', 'ساعدني من فضلك!', 'لطفاً کمک کن!', 'Yardım et, lütfen!'),
    ('ئاگر کەوتووەتەوە!', 'There is a fire!', 'هناك حريق!', 'آتش\u200cسوزی شده است!', 'Yangın var!'),
    ('ئەمبوڵانسێک بانگ بکە', 'Call an ambulance', 'اتصل بسيارة إسعاف', 'آمبولانس خبر کن', 'Ambulans çağır'),
    ('کەسێک بریندار بووە', 'Someone is injured', 'شخص ما مصاب', 'کسی زخمی شده است', 'Birisi yaralandı'),
    ('منداڵەکە ون بووە', 'The child is lost', 'الطفل مفقود', 'بچه گم شده است', 'Çocuk kayboldu'),
    ('جزدانەکەم دزرا', 'My wallet was stolen', 'سُرقت محفظتي', 'کیف پولم دزدیده شد', 'Cüzdanım çalındı'),
    ('ئۆتۆمبێلەکە لە ڕێگادا وەستا', 'The car broke down on the road', 'تعطّلت السيارة في الطريق', 'ماشین در جاده خراب شد', 'Araba yolda bozuldu'),
    ('مەترسی هەیە، مەچۆ نزیک', "There is danger, don't go near", 'يوجد خطر، لا تقترب', 'خطر هست، نزدیک نشو', 'Tehlike var, yaklaşma'),
    ('بە خێرایی وەرە ئێرە', 'Come here quickly', 'تعال إلى هنا بسرعة', 'سریع بیا اینجا', 'Çabuk buraya gel'),
    ('بەیانی باش، چۆن خەوتیت؟', 'Good morning, how did you sleep?', 'صباح الخير، كيف نمت؟', 'صبح بخیر، چطور خوابیدی؟', 'Günaydın, nasıl uyudun?'),
    ('دەچم دەموچاوم دەشۆم', 'I am going to wash my face', 'سأذهب لغسل وجهي', 'می\u200cروم صورتم را بشویم', 'Yüzümü yıkamaya gidiyorum'),
    ('جلەکانم دەگۆڕم', 'I am changing my clothes', 'أغيّر ملابسي', 'لباس\u200cهایم را عوض می\u200cکنم', 'Kıyafetlerimi değiştiriyorum'),
    ('بازاڕی دەکەم بۆ ماڵەوە', 'I am shopping for the house', 'أتسوّق للبيت', 'برای خانه خرید می\u200cکنم', 'Ev için alışveriş yapıyorum'),
    ('مۆبایلەکەم شەحنەکەی تەواو بووە', 'My phone battery is dead', 'بطارية هاتفي نفدت', 'شارژ گوشی\u200cام تمام شده است', 'Telefonumun şarjı bitti'),
    ('ئینتەرنێتەکە خاوە', 'The internet is slow', 'الإنترنت بطيء', 'اینترنت کند است', 'İnternet yavaş'),
    ('کلیلەکەم لەبیر کرد', 'I forgot my key', 'نسيت مفتاحي', 'کلیدم را فراموش کردم', 'Anahtarımı unuttum'),
    ('دەرگاکە دابخە، تکایە', 'Close the door, please', 'أغلق الباب من فضلك', 'لطفاً در را ببند', 'Kapıyı kapat, lütfen'),
    ('پەنجەرەکە بکەرەوە', 'Open the window', 'افتح النافذة', 'پنجره را باز کن', 'Pencereyi aç'),
    ('هەستام لە خەو و قاوەم خواردەوە', 'I woke up and drank coffee', 'استيقظت وشربت القهوة', 'بیدار شدم و قهوه خوردم', 'Uyandım ve kahve içtim'),
    ('ئەمڕۆ زۆر سەرقاڵم', 'I am very busy today', 'أنا مشغول جدًا اليوم', 'امروز خیلی سرم شلوغ است', 'Bugün çok meşgulüm'),
    ('نیوەڕۆ کەمێک دەخەوم', 'I sleep a little at noon', 'أنام قليلًا ظهرًا', 'ظهر کمی می\u200cخوابم', 'Öğlen biraz uyurum'),
    ('ماڵەکە پاک دەکەمەوە', 'I am cleaning the house', 'أنظّف البيت', 'خانه را تمیز می\u200cکنم', 'Evi temizliyorum'),
    ('جلەکان دەشۆم', 'I am washing the clothes', 'أغسل الملابس', 'لباس\u200cها را می\u200cشویم', 'Çamaşırları yıkıyorum'),
    ('سبەی پشوومە و دەچمە گەشت', 'Tomorrow is my day off and I am going on a trip', 'غدًا عطلتي وسأذهب في رحلة', 'فردا تعطیلم است و به سفر می\u200cروم', 'Yarın izin günüm, geziye gidiyorum'),
    # Batch 2026-12-25 #2: travel/money/phone/emotions/time/colors/body/nature/sports/tech
    ('گەشتەکەم سبەی دەست پێ دەکات', 'My trip starts tomorrow', 'تبدأ رحلتي غدًا', 'سفرم فردا شروع می\u200cشود', 'Yolculuğum yarın başlıyor'),
    ('دەمەوێت ژوورێک حجز بکەم', 'I want to book a room', 'أريد حجز غرفة', 'می\u200cخواهم یک اتاق رزرو کنم', 'Bir oda ayırtmak istiyorum'),
    ('ژوورەکە بۆ دوو کەسە', 'The room is for two people', 'الغرفة لشخصين', 'اتاق برای دو نفر است', 'Oda iki kişilik'),
    ('نانی بەیانی لە نرخەکەدایە؟', 'Is breakfast included in the price?', 'هل الفطور مشمول في السعر؟', 'صبحانه در قیمت حساب شده است؟', 'Kahvaltı fiyata dahil mi?'),
    ('کلیلەکەی ژوورەکەم ون کردووە', 'I lost my room key', 'فقدت مفتاح غرفتي', 'کلید اتاقم را گم کرده\u200cام', 'Oda anahtarımı kaybettim'),
    ('فڕۆکەکە دوا کەوتووە', 'The flight is delayed', 'تأخرت الرحلة', 'پرواز تأخیر دارد', 'Uçuş gecikti'),
    ('گەشتەکە چەند کاتژمێر دەخایەنێت؟', 'How many hours does the trip take?', 'كم ساعة تستغرق الرحلة؟', 'سفر چند ساعت طول می\u200cکشد؟', 'Yolculuk kaç saat sürüyor?'),
    ('پاسپۆرتەکەت ئامادە بکە', 'Prepare your passport', 'جهّز جواز سفرك', 'گذرنامه\u200cات را آماده کن', 'Pasaportunu hazırla'),
    ('دەمەوێت لە پەنجەرەکە دابنیشم', 'I want to sit by the window', 'أريد الجلوس بجانب النافذة', 'می\u200cخواهم کنار پنجره بنشینم', 'Pencere kenarında oturmak istiyorum'),
    ('گەشتێکی خۆشت بۆ دەخوازم', 'I wish you a nice trip', 'أتمنى لك رحلة سعيدة', 'سفر خوبی برایت آرزو می\u200cکنم', 'İyi yolculuklar dilerim'),
    ('دەمەوێت هەژمارێکی بانکی بکەمەوە', 'I want to open a bank account', 'أريد فتح حساب مصرفي', 'می\u200cخواهم یک حساب بانکی باز کنم', 'Bir banka hesabı açmak istiyorum'),
    ('پارەکەم لە بانکەکە دانا', 'I put my money in the bank', 'وضعت أموالي في البنك', 'پولم را در بانک گذاشتم', 'Paramı bankaya yatırdım'),
    ('دەتوانم پارە بگۆڕمەوە؟', 'Can I exchange money?', 'هل يمكنني صرف النقود؟', 'می\u200cتوانم پول تبدیل کنم؟', 'Para bozdurabilir miyim?'),
    ('نرخی دۆلار ئەمڕۆ چەندە؟', 'What is the dollar rate today?', 'كم سعر الدولار اليوم؟', 'قیمت دلار امروز چقدر است؟', 'Bugün dolar kuru ne kadar?'),
    ('قەرزەکەم دەدەمەوە', 'I will pay back my debt', 'سأسدد ديني', 'بدهی\u200cام را پس می\u200cدهم', 'Borcumu ödeyeceğim'),
    ('پارەی پێویستم نییە', 'I do not have enough money', 'ليس لدي مال كافٍ', 'پول کافی ندارم', 'Yeterli param yok'),
    ('ئەمە زۆر گرانە، داشکاندن بکە', 'This is very expensive, give a discount', 'هذا غالٍ جدًا، اعمل خصمًا', 'این خیلی گران است، تخفیف بده', 'Bu çok pahalı, indirim yap'),
    ('وەسڵەکەم پێ بدە', 'Give me the receipt', 'أعطني الإيصال', 'رسید را به من بده', 'Fişi bana ver'),
    ('بە نەقدی دەیدەم', 'I will pay in cash', 'سأدفع نقدًا', 'نقدی پرداخت می\u200cکنم', 'Nakit ödeyeceğim'),
    ('مووچەکەم هێشتا نەهاتووە', 'My salary has not arrived yet', 'راتبي لم يصل بعد', 'حقوقم هنوز نرسیده است', 'Maaşım henüz gelmedi'),
    ('ژمارەی تەلەفۆنەکەت چەندە؟', 'What is your phone number?', 'ما رقم هاتفك؟', 'شماره تلفنت چیست؟', 'Telefon numaran ne?'),
    ('پەیوەندیم پێوە بکە', 'Call me', 'اتصل بي', 'به من زنگ بزن', 'Beni ara'),
    ('نامەیەکم بۆ بنێرە', 'Send me a message', 'أرسل لي رسالة', 'برایم پیام بفرست', 'Bana mesaj gönder'),
    ('ئینتەرنێتەکە کار ناکات', 'The internet is not working', 'الإنترنت لا يعمل', 'اینترنت کار نمی\u200cکند', 'İnternet çalışmıyor'),
    ('وشەی نهێنیی وایفایەکە چییە؟', 'What is the wifi password?', 'ما كلمة سر الواي فاي؟', 'رمز وای\u200cفای چیست؟', 'Wifi şifresi nedir?'),
    ('مۆبایلەکەم دەنگ نادات', 'My phone has no sound', 'هاتفي بلا صوت', 'گوشی\u200cام صدا ندارد', 'Telefonumun sesi yok'),
    ('وێنەیەکم بۆ بنێرە', 'Send me a photo', 'أرسل لي صورة', 'برایم عکس بفرست', 'Bana fotoğraf gönder'),
    ('دەنگت نابیستم', 'I cannot hear you', 'لا أسمعك', 'صدایت را نمی\u200cشنوم', 'Seni duyamıyorum'),
    ('پەیوەندییەکە پچڕا', 'The call was cut off', 'انقطع الاتصال', 'تماس قطع شد', 'Arama kesildi'),
    ('شەحنی مۆبایلەکەم کەمە', 'My phone battery is low', 'بطارية هاتفي منخفضة', 'شارژ گوشی\u200cام کم است', 'Telefonumun şarjı az'),
    ('ئەمڕۆ زۆر دڵخۆشم', 'I am very happy today', 'أنا سعيد جدًا اليوم', 'امروز خیلی خوشحالم', 'Bugün çok mutluyum'),
    ('دڵم تەنگە', 'I feel sad', 'أشعر بالحزن', 'دلم گرفته است', 'Üzgün hissediyorum'),
    ('تووڕەم', 'I am angry', 'أنا غاضب', 'عصبانی هستم', 'Kızgınım'),
    ('دەترسم', 'I am afraid', 'أنا خائف', 'می\u200cترسم', 'Korkuyorum'),
    ('شەرم دەکەم', 'I feel shy', 'أشعر بالخجل', 'خجالت می\u200cکشم', 'Utanıyorum'),
    ('زۆر سەرسام بووم', 'I was very surprised', 'تفاجأت كثيرًا', 'خیلی تعجب کردم', 'Çok şaşırdım'),
    ('ئارامم', 'I am calm', 'أنا هادئ', 'آرام هستم', 'Sakinim'),
    ('نیگەرانم بۆ تۆ', 'I am worried about you', 'أنا قلق عليك', 'نگران تو هستم', 'Senin için endişeleniyorum'),
    ('هیوام وایە باش بیت', 'I hope you are well', 'آمل أن تكون بخير', 'امیدوارم خوب باشی', 'Umarım iyisindir'),
    ('دڵم خۆشە بە بینینت', 'I am glad to see you', 'سعيد برؤيتك', 'از دیدنت خوشحالم', 'Seni gördüğüme sevindim'),
    ('ئەمڕۆ چ ڕۆژێکە؟', 'What day is today?', 'ما اليوم؟', 'امروز چه روزی است؟', 'Bugün günlerden ne?'),
    ('سبەی هەینییە', 'Tomorrow is Friday', 'غدًا الجمعة', 'فردا جمعه است', 'Yarın cuma'),
    ('کاتژمێر پێنجە', "It is five o'clock", 'الساعة الخامسة', 'ساعت پنج است', 'Saat beş'),
    ('نیو کاتژمێر ماوە', 'Half an hour is left', 'تبقى نصف ساعة', 'نیم ساعت مانده است', 'Yarım saat kaldı'),
    ('هەفتەی ڕابردوو', 'Last week', 'الأسبوع الماضي', 'هفته گذشته', 'Geçen hafta'),
    ('مانگی داهاتوو', 'Next month', 'الشهر القادم', 'ماه آینده', 'Gelecek ay'),
    ('ساڵی ڕابردوو گەشتم کرد', 'I traveled last year', 'سافرت العام الماضي', 'سال گذشته سفر کردم', 'Geçen yıl seyahat ettim'),
    ('لە کاتی خۆیدا وەرە', 'Come on time', 'تعال في الوقت المحدد', 'سر وقت بیا', 'Zamanında gel'),
    ('درەنگ کەوتووم', 'I am late', 'أنا متأخر', 'دیر کرده\u200cام', 'Geç kaldım'),
    ('کاتمان کەمە', 'We have little time', 'وقتنا قليل', 'وقتمان کم است', 'Az zamanımız var'),
    ('سوور', 'Red', 'أحمر', 'قرمز', 'Kırmızı'),
    ('شین', 'Blue', 'أزرق', 'آبی', 'Mavi'),
    ('سەوز', 'Green', 'أخضر', 'سبز', 'Yeşil'),
    ('زەرد', 'Yellow', 'أصفر', 'زرد', 'Sarı'),
    ('ڕەش', 'Black', 'أسود', 'سیاه', 'Siyah'),
    ('سپی', 'White', 'أبيض', 'سفید', 'Beyaz'),
    ('پەمەیی', 'Pink', 'وردي', 'صورتی', 'Pembe'),
    ('قاوەیی', 'Brown', 'بني', 'قهوه\u200cای', 'Kahverengi'),
    ('خۆڵەمێشی', 'Grey', 'رمادي', 'خاکستری', 'Gri'),
    ('ڕەنگەکەی جوانە', 'Its color is beautiful', 'لونه جميل', 'رنگش زیباست', 'Rengi güzel'),
    ('سەر', 'Head', 'رأس', 'سر', 'Baş'),
    ('دەست', 'Hand', 'يد', 'دست', 'El'),
    ('چاو', 'Eye', 'عين', 'چشم', 'Göz'),
    ('گوێ', 'Ear', 'أذن', 'گوش', 'Kulak'),
    ('لووت', 'Nose', 'أنف', 'بینی', 'Burun'),
    ('دەم', 'Mouth', 'فم', 'دهان', 'Ağız'),
    ('دڵ', 'Heart', 'قلب', 'قلب', 'Kalp'),
    ('پێ', 'Foot', 'قدم', 'پا', 'Ayak'),
    ('قۆڵم دەئێشێت', 'My arm hurts', 'ذراعي تؤلمني', 'بازویم درد می\u200cکند', 'Kolum ağrıyor'),
    ('خوێن دەدەم', 'I am bleeding', 'أنزف', 'خونریزی دارم', 'Kanıyorum'),
    ('شاخەکان بەرزن', 'The mountains are high', 'الجبال عالية', 'کوه\u200cها بلندند', 'Dağlar yüksek'),
    ('ڕووبارەکە گەورەیە', 'The river is big', 'النهر كبير', 'رودخانه بزرگ است', 'Nehir büyük'),
    ('دارەکان سەوزن', 'The trees are green', 'الأشجار خضراء', 'درخت\u200cها سبزند', 'Ağaçlar yeşil'),
    ('خۆر هەڵهاتووە', 'The sun has risen', 'أشرقت الشمس', 'خورشید طلوع کرده است', 'Güneş doğdu'),
    ('مانگ جوانە ئەمشەو', 'The moon is beautiful tonight', 'القمر جميل الليلة', 'ماه امشب زیباست', 'Ay bu gece güzel'),
    ('ئاسمان شینە', 'The sky is blue', 'السماء زرقاء', 'آسمان آبی است', 'Gökyüzü mavi'),
    ('گوڵەکان بۆنی خۆشە', 'The flowers smell nice', 'رائحة الزهور جميلة', 'گل\u200cها بوی خوبی می\u200cدهند', 'Çiçekler güzel kokuyor'),
    ('دەریا گەورەیە', 'The sea is big', 'البحر كبير', 'دریا بزرگ است', 'Deniz büyük'),
    ('زەوی تەڕە دوای باران', 'The ground is wet after the rain', 'الأرض مبتلة بعد المطر', 'زمین بعد از باران خیس است', 'Yağmurdan sonra yer ıslak'),
    ('باڵندەکان دەفڕن', 'The birds are flying', 'الطيور تطير', 'پرنده\u200cها پرواز می\u200cکنند', 'Kuşlar uçuyor'),
    ('حەزم لە تۆپی پێیە', 'I like football', 'أحب كرة القدم', 'فوتبال را دوست دارم', 'Futbolu severim'),
    ('یارییەکە کەی دەست پێ دەکات؟', 'When does the match start?', 'متى تبدأ المباراة؟', 'مسابقه کی شروع می\u200cشود؟', 'Maç ne zaman başlıyor?'),
    ('تیمەکەمان بردەوە', 'Our team won', 'فاز فريقنا', 'تیم ما برد', 'Takımımız kazandı'),
    ('ڕۆژانە وەرزش دەکەم', 'I exercise every day', 'أتمرن كل يوم', 'هر روز ورزش می\u200cکنم', 'Her gün spor yaparım'),
    ('دەمەوێت مەلە بکەم', 'I want to swim', 'أريد السباحة', 'می\u200cخواهم شنا کنم', 'Yüzmek istiyorum'),
    ('ڕاکردن بۆ تەندروستی باشە', 'Running is good for health', 'الجري مفيد للصحة', 'دویدن برای سلامتی خوب است', 'Koşmak sağlık için iyidir'),
    ('گۆڵێکی جوان بوو', 'It was a beautiful goal', 'كان هدفًا جميلًا', 'گل زیبایی بود', 'Güzel bir goldü'),
    ('یاریزانەکە بریندار بوو', 'The player was injured', 'أصيب اللاعب', 'بازیکن مصدوم شد', 'Oyuncu sakatlandı'),
    ('مەشقەکە قورسە', 'The training is hard', 'التدريب صعب', 'تمرین سخت است', 'Antrenman zor'),
    ('پاڵەوانەکە بردییەوە', 'The champion won', 'فاز البطل', 'قهرمان برد', 'Şampiyon kazandı'),
    ('کۆمپیوتەرەکەم خاوە', 'My computer is slow', 'حاسوبي بطيء', 'کامپیوترم کند است', 'Bilgisayarım yavaş'),
    ('بەرنامەکە دانابەزێت', 'The app will not download', 'التطبيق لا يُنزَّل', 'برنامه دانلود نمی\u200cشود', 'Uygulama indirilmiyor'),
    ('وشەی نهێنییەکەم لەبیر کردووە', 'I forgot my password', 'نسيت كلمة المرور', 'رمز عبورم را فراموش کرده\u200cام', 'Şifremi unuttum'),
    ('فایلەکەم بۆ بنێرە', 'Send me the file', 'أرسل لي الملف', 'فایل را برایم بفرست', 'Dosyayı bana gönder'),
    ('شاشەکە شکاوە', 'The screen is broken', 'الشاشة مكسورة', 'صفحه شکسته است', 'Ekran kırık'),
    ('نوێکردنەوەیەک هەیە', 'There is an update', 'يوجد تحديث', 'یک به\u200cروزرسانی هست', 'Bir güncelleme var'),
    ('زیرەکیی دەستکرد', 'Artificial intelligence', 'الذكاء الاصطناعي', 'هوش مصنوعی', 'Yapay zekâ'),
    ('ئیمەیڵەکەم وەرنەگرت', 'I did not receive the email', 'لم أستلم البريد الإلكتروني', 'ایمیل را دریافت نکردم', 'E-postayı almadım'),
    ('ماڵپەڕەکە ناکرێتەوە', 'The website will not open', 'الموقع لا يفتح', 'وب\u200cسایت باز نمی\u200cشود', 'Web sitesi açılmıyor'),
    ('دەمەوێت فێری پرۆگرامسازی ببم', 'I want to learn programming', 'أريد تعلم البرمجة', 'می\u200cخواهم برنامه\u200cنویسی یاد بگیرم', 'Programlama öğrenmek istiyorum'),
]
_PHRASE_LANGS = ("ckb", "en", "ar", "fa", "tr")


def _phrase_key(text):
    text = normalize_sorani_chars(text.casefold())
    text = re.sub(r"[؟?!.،,؛;:«»\"'()\[\]…\-–—]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _build_phrase_index():
    index = {}
    for row in _PHRASE_ROWS:
        cells = {}
        for lang, cell in zip(_PHRASE_LANGS, row):
            aliases = [a.strip() for a in cell.split("|") if a.strip()]
            cells[lang] = aliases
        for src in _PHRASE_LANGS:
            for alias in cells[src]:
                for tgt in _PHRASE_LANGS:
                    if tgt != src:
                        index.setdefault((src, tgt, _phrase_key(alias)),
                                         cells[tgt][0])
    return index


_PHRASES = _build_phrase_index()

# Phrase words join the correction wordlist (e.g. دەستشۆرەکە, نۆشی).
for _row in _PHRASE_ROWS:
    for _word in _TOKEN_RE.findall(_row[0]):
        if _word not in SORANI_WORDS:
            SORANI_WORDS.add(_word)
            _BY_LENGTH[(len(_word), _word[0])].append(_word)


# --- Gorani / Hawrami (هەورامی) phrase dictionary -------------------------
# (gorani, sorani, english). NLLB has no Gorani, so this layer is the whole
# Gorani support; unknown sentences get an honest Sorani note in bot/web.
# Rows verified with Gemini Pro 2026-12-25 plus well-known Hawrami.
GORANI_ROWS = [
    ("سڵام", "سڵاو", "hello"),
    ("وەشەنی؟", "چۆنیت؟", "how are you"),
    ("چەنی؟", "چۆنیت؟", "how are you"),
    ("باشەنی؟", "باشیت؟", "are you well"),
    ("خاسەنا", "باشم", "i am fine"),
    ("سپاس", "سوپاس", "thank you"),
    ("دەستت وەش بۆ", "دەستت خۆش بێت", "thank you"),
    ("سەباحەت وەش", "بەیانیت باش", "good morning"),
    ("شەوەت وەشە بۆ", "شەوت شاد", "good night"),
    ("نامێت چێشەنە؟", "ناوت چییە؟", "what is your name"),
    ("کۆگەنەنی؟", "لە کوێیت؟", "where are you"),
    ("خەڵکوو کۆگەینی؟", "خەڵکی کوێیت؟", "where are you from"),
    ("خوات چەنی بۆ", "خواحافیز", "goodbye"),
    ("وەشم گەرەکەنی", "خۆشم دەوێیت", "i love you"),
    ("بەڵێ", "بەڵێ", "yes"),
    ("نەخێر", "نەخێر", "no"),
    ("ببەخشە", "ببوورە", "sorry"),
    ("بەخێر ئامای", "بەخێربێیت", "welcome"),
    ("چێش مەکەری؟", "چی دەکەیت؟", "what are you doing"),
    ("خاسەن", "باشە", "good"),
    ("ئارۆ", "ئەمڕۆ", "today"),
    ("سبەی", "سبەی", "tomorrow"),
    ("هێزی", "دوێنێ", "yesterday"),
    ("ئاوێم گەرەکەنە", "ئاوم دەوێت", "i want water"),
    ("نەمەزانوو", "نازانم", "i don't know"),
    ("یاریدەم بدە", "یارمەتیم بدە", "help me"),
    # Expanded Hawrami wordlist 2026-12-25 (uncertain rows excluded)
    ('وەشەنا، سپاس', 'باشم، سوپاس', 'I am well, thank you'),
    ('فرە وەشەنا', 'زۆر باشم', 'I am very well'),
    ('نەوەشەنا', 'نەخۆشم / باش نیم', 'I am not well / I am ill'),
    ('وەش ئامای', 'بەخێر بێیت', 'Welcome'),
    ('فرە سپاس', 'زۆر سوپاس', 'Thank you very much'),
    ('دەس وەش', 'دەست خۆش', 'Well done / thank you (lit. good hand)'),
    ('خواحافیز', 'خواحافیز', 'Goodbye'),
    ('نا', 'نەخێر', 'No'),
    ('نامێت چێشا؟', 'ناوت چییە؟', 'What is your name?'),
    ('چێش؟', 'چی؟', 'What?'),
    ('کێ؟', 'کێ؟', 'Who?'),
    ('کەی؟', 'کەی؟', 'When?'),
    ('پەی چێشی؟', 'بۆچی؟', 'Why?'),
    ('چەندێ؟', 'چەندە؟', 'How much?'),
    ('من', 'من', 'I / me'),
    ('تۆ', 'تۆ', 'You (singular)'),
    ('ئێمە', 'ئێمە', 'We'),
    ('شما', 'ئێوە', 'You (plural)'),
    ('تاتە', 'باوک', 'Father'),
    ('ئەدا', 'دایک', 'Mother'),
    ('براڵە', 'برا', 'Brother'),
    ('واڵە', 'خوشک', 'Sister'),
    ('کناچێ', 'کچ', 'Girl / daughter'),
    ('کورە', 'کوڕ', 'Boy / son'),
    ('زاوڵە', 'منداڵ', 'Child'),
    ('ژەنێ', 'ژن', 'Woman / wife'),
    ('مێردە', 'پیاو / هاوسەر', 'Man / husband'),
    ('یانە', 'ماڵ', 'House / home'),
    ('ئاوێ', 'ئاو', 'Water'),
    ('نان', 'نان', 'Bread'),
    ('چایێ', 'چا', 'Tea'),
    ('وەرە', 'خۆر', 'Sun'),
    ('مانگێ', 'مانگ', 'Moon'),
    ('شەوێ', 'شەو', 'Night'),
    ('ئێشەو', 'ئەمشەو', 'Tonight'),
    ('سەبای', 'سبەی', 'Tomorrow'),
    ('دوێکە', 'دوێنێ', 'Yesterday'),
    ('ئیسە', 'ئێستا', 'Now'),
    ('ئێگە', 'ئێرە', 'Here'),
    ('بەهار', 'بەهار', 'Spring'),
    ('هامن', 'هاوین', 'Summer'),
    ('پاییز', 'پاییز', 'Autumn'),
    ('زمسان', 'زستان', 'Winter'),
    ('واران', 'باران', 'Rain'),
    ('وەروە', 'بەفر', 'Snow'),
    ('هەوا وەشا', 'هەوا خۆشە', 'The weather is nice'),
    ('گەرمەن', 'گەرمە', 'It is hot'),
    ('سەردەن', 'ساردە', 'It is cold'),
    ('فرە', 'زۆر', 'Very / a lot'),
    ('کەمێ', 'کەمێک', 'A little'),
    ('وەش', 'باش / خۆش', 'Good'),
    ('خراپ', 'خراپ', 'Bad'),
    ('جوانە', 'جوانە', 'It is beautiful'),
    ('گولانە', 'بچووک', 'Small'),
    ('تازە', 'تازە', 'New / fresh'),
    ('کۆن', 'کۆن', 'Old'),
    ('ڕاس', 'ڕاست', 'True / right'),
    ('درۆ', 'درۆ', 'Lie / false'),
    # Batch 2026-12-25 #2 Hawrami (uncertain excluded, see GEMINI_CHECK.md)
    ('یۆ', 'یەک', 'One'),
    ('دوێ', 'دوو', 'Two'),
    ('یەرێ', 'سێ', 'Three'),
    ('چوار', 'چوار', 'Four'),
    ('پەنج', 'پێنج', 'Five'),
    ('شەش', 'شەش', 'Six'),
    ('حەوت', 'حەوت', 'Seven'),
    ('هەشت', 'هەشت', 'Eight'),
    ('نۆ', 'نۆ', 'Nine'),
    ('دە', 'دە', 'Ten'),
    ('دەگا', 'گوند', 'Village'),
    ('شار', 'شار', 'City'),
    ('بازاڕ', 'بازاڕ', 'Market'),
    ('مزگی', 'مزگەوت', 'Mosque'),
    ('ئاسمان', 'ئاسمان', 'Sky'),
    ('زەمین', 'زەوی', 'Earth / ground'),
    ('دارێ', 'دار', 'Tree'),
    ('گۆڵێ', 'گوڵ', 'Flower'),
    ('هەور', 'هەور', 'Cloud'),
    ('وا', 'با', 'Wind'),
    ('دەریا', 'دەریا', 'Sea'),
    ('ڕووبار', 'ڕووبار', 'River'),
    ('شاخ', 'شاخ', 'Mountain'),
    ('ڕا', 'ڕێگا', 'Road'),
    ('دەس', 'دەست', 'Hand'),
    ('پا', 'پێ / قاچ', 'Foot / leg'),
    ('چەم', 'چاو', 'Eye'),
    ('سەرە', 'سەر', 'Head'),
    ('مەزانوو', 'دەزانم', 'I know'),
    ('گەرەکمە', 'دەمەوێت', 'I want'),
]

_GORANI_INDEX = {}
for _gor, _ckb, _en in GORANI_ROWS:
    for _src, _tgt, _alias, _val in (
            ("gor", "ckb", _gor, _ckb), ("ckb", "gor", _ckb, _gor),
            ("gor", "en", _gor, _en), ("en", "gor", _en, _gor)):
        _GORANI_INDEX.setdefault((_src, _tgt, _phrase_key(_alias)), _val)
    # Pivot through the Sorani phrase rows for ar/fa/tr.
    for _tgt in ("ar", "fa", "tr"):
        _hit = _PHRASES.get(("ckb", _tgt, _phrase_key(_ckb)))
        if _hit:
            _GORANI_INDEX.setdefault(("gor", _tgt, _phrase_key(_gor)), _hit)
    for _row in _PHRASE_ROWS:
        if _phrase_key(_row[0].split("|")[0]) == _phrase_key(_ckb):
            for _i, _src in enumerate(_PHRASE_LANGS):
                if _src in ("ar", "fa", "tr"):
                    _GORANI_INDEX.setdefault(
                        (_src, "gor", _phrase_key(_row[_i].split("|")[0])),
                        _gor)


# --- Core phrases in ALL languages (batch 2026-12-25 #2) -----------------
# 20 everyday concepts x every language in LANGUAGES, so greetings etc.
# work for ku/ur/ru/de/zh/... too, not only ckb/en/ar/fa/tr.
# CORE_CONCEPTS order; "" = not known confidently, skipped.
CORE_CONCEPTS = ['hello', 'how_are_you', 'thank_you', 'yes', 'no', 'please', 'sorry', 'good_morning', 'good_night', 'welcome', 'goodbye', 'i_love_you', 'help', 'where_is_it', 'water', 'food', 'friend', 'house', 'today', 'tomorrow']
CORE_PHRASES = {
    'ckb': ['سڵاو', 'چۆنیت؟', 'سوپاس', 'بەڵێ', 'نەخێر', 'تکایە', 'ببوورە', 'بەیانیت باش', 'شەوت شاد', 'بەخێربێیت', 'خواحافیز', 'خۆشم دەوێیت', 'یارمەتی', 'لە کوێیە؟', 'ئاو', 'خواردن', 'هاوڕێ', 'ماڵ', 'ئەمڕۆ', 'سبەی'],
    'en': ['Hello', 'How are you?', 'Thank you', 'Yes', 'No', 'Please', 'Sorry', 'Good morning', 'Good night', 'Welcome', 'Goodbye', 'I love you', 'Help', 'Where is it?', 'Water', 'Food', 'Friend', 'House', 'Today', 'Tomorrow'],
    'ar': ['مرحباً', 'كيف حالك؟', 'شكراً', 'نعم', 'لا', 'من فضلك', 'آسف', 'صباح الخير', 'تصبح على خير', 'أهلاً وسهلاً', 'إلى اللقاء', 'أحبك', 'مساعدة', 'أين هو؟', 'ماء', 'طعام', 'صديق', 'بيت', 'اليوم', 'غداً'],
    'fa': ['سلام', 'حالت چطور است؟', 'ممنونم', 'بله', 'نه', 'لطفاً', 'ببخشید', 'صبح بخیر', 'شب بخیر', 'خوش آمدید', 'خداحافظ', 'دوستت دارم', 'کمک', 'کجاست؟', 'آب', 'غذا', 'دوست', 'خانه', 'امروز', 'فردا'],
    'tr': ['Merhaba', 'Nasılsın?', 'Teşekkür ederim', 'Evet', 'Hayır', 'Lütfen', 'Özür dilerim', 'Günaydın', 'İyi geceler', 'Hoş geldiniz', 'Hoşça kal', 'Seni seviyorum', 'Yardım', 'Nerede?', 'Su', 'Yemek', 'Arkadaş', 'Ev', 'Bugün', 'Yarın'],
    'gor': ['سڵام', 'وەشەنی؟', 'سپاس', 'بەڵێ', 'نەخێر', '', 'ببەخشە', 'سەباحەت وەش', 'شەوەت وەشە بۆ', 'بەخێر ئامای', 'خوات چەنی بۆ', 'وەشم گەرەکەنی', 'یاریدەم بدە', '', 'ئاوێ', '', ' ', 'یانە', 'ئارۆ', 'سبەی'],
    'ku': ['Silav', 'Tu çawa yî?', 'Spas', 'Erê', 'Na', 'Ji kerema xwe', 'Bibore', 'Beyanî baş', 'Şevbaş', 'Bi xêr hatî', 'Bi xatirê te', 'Ez ji te hez dikim', 'Alîkarî', 'Li ku ye?', 'Av', 'Xwarin', 'Heval', 'Mal', 'Îro', 'Sibê'],
    'ur': ['السلام علیکم', 'آپ کیسے ہیں؟', 'شکریہ', 'جی ہاں', 'نہیں', 'براہ کرم', 'معاف کیجیے', 'صبح بخیر', 'شب بخیر', 'خوش آمدید', 'خدا حافظ', 'میں تم سے محبت کرتا ہوں', 'مدد', 'کہاں ہے؟', 'پانی', 'کھانا', 'دوست', 'گھر', 'آج', 'کل'],
    'ps': ['سلام', 'ته څنګه یې؟', 'مننه', 'هو', 'نه', 'مهرباني وکړئ', 'بخښنه غواړم', 'سهار مو ښه', 'شپه مو ښه', 'ښه راغلاست', 'خدای پامان', 'زه له تا سره مینه لرم', 'مرسته', 'چېرته دی؟', 'اوبه', 'خواړه', 'ملګری', 'کور', 'نن', 'سبا'],
    'az': ['Salam', 'Necəsən?', 'Təşəkkür edirəm', 'Bəli', 'Xeyr', 'Zəhmət olmasa', 'Bağışlayın', 'Sabahınız xeyir', 'Gecəniz xeyrə', 'Xoş gəlmisiniz', 'Sağ olun', 'Səni sevirəm', 'Kömək', 'Haradadır?', 'Su', 'Yemək', 'Dost', 'Ev', 'Bu gün', 'Sabah'],
    'ru': ['Привет', 'Как дела?', 'Спасибо', 'Да', 'Нет', 'Пожалуйста', 'Извините', 'Доброе утро', 'Спокойной ночи', 'Добро пожаловать', 'До свидания', 'Я тебя люблю', 'Помощь', 'Где это?', 'Вода', 'Еда', 'Друг', 'Дом', 'Сегодня', 'Завтра'],
    'de': ['Hallo', 'Wie geht es dir?', 'Danke', 'Ja', 'Nein', 'Bitte', 'Entschuldigung', 'Guten Morgen', 'Gute Nacht', 'Willkommen', 'Auf Wiedersehen', 'Ich liebe dich', 'Hilfe', 'Wo ist es?', 'Wasser', 'Essen', 'Freund', 'Haus', 'Heute', 'Morgen'],
    'fr': ['Bonjour', 'Comment allez-vous?', 'Merci', 'Oui', 'Non', "S'il vous plaît", 'Pardon', 'Bonjour', 'Bonne nuit', 'Bienvenue', 'Au revoir', "Je t'aime", 'Aide', 'Où est-ce?', 'Eau', 'Nourriture', 'Ami', 'Maison', "Aujourd'hui", 'Demain'],
    'es': ['Hola', '¿Cómo estás?', 'Gracias', 'Sí', 'No', 'Por favor', 'Perdón', 'Buenos días', 'Buenas noches', 'Bienvenido', 'Adiós', 'Te quiero', 'Ayuda', '¿Dónde está?', 'Agua', 'Comida', 'Amigo', 'Casa', 'Hoy', 'Mañana'],
    'it': ['Ciao', 'Come stai?', 'Grazie', 'Sì', 'No', 'Per favore', 'Scusa', 'Buongiorno', 'Buonanotte', 'Benvenuto', 'Arrivederci', 'Ti amo', 'Aiuto', "Dov'è?", 'Acqua', 'Cibo', 'Amico', 'Casa', 'Oggi', 'Domani'],
    'pt': ['Olá', 'Como você está?', 'Obrigado', 'Sim', 'Não', 'Por favor', 'Desculpe', 'Bom dia', 'Boa noite', 'Bem-vindo', 'Adeus', 'Eu te amo', 'Ajuda', 'Onde fica?', 'Água', 'Comida', 'Amigo', 'Casa', 'Hoje', 'Amanhã'],
    'nl': ['Hallo', 'Hoe gaat het?', 'Dank je', 'Ja', 'Nee', 'Alsjeblieft', 'Sorry', 'Goedemorgen', 'Goedenacht', 'Welkom', 'Tot ziens', 'Ik hou van je', 'Help', 'Waar is het?', 'Water', 'Eten', 'Vriend', 'Huis', 'Vandaag', 'Morgen'],
    'sv': ['Hej', 'Hur mår du?', 'Tack', 'Ja', 'Nej', 'Snälla', 'Förlåt', 'God morgon', 'God natt', 'Välkommen', 'Hej då', 'Jag älskar dig', 'Hjälp', 'Var är det?', 'Vatten', 'Mat', 'Vän', 'Hus', 'Idag', 'Imorgon'],
    'da': ['Hej', 'Hvordan har du det?', 'Tak', 'Ja', 'Nej', 'Venligst', 'Undskyld', 'Godmorgen', 'Godnat', 'Velkommen', 'Farvel', 'Jeg elsker dig', 'Hjælp', 'Hvor er det?', 'Vand', 'Mad', 'Ven', 'Hus', 'I dag', 'I morgen'],
    'no': ['Hei', 'Hvordan har du det?', 'Takk', 'Ja', 'Nei', 'Vær så snill', 'Unnskyld', 'God morgen', 'God natt', 'Velkommen', 'Ha det', 'Jeg elsker deg', 'Hjelp', 'Hvor er det?', 'Vann', 'Mat', 'Venn', 'Hus', 'I dag', 'I morgen'],
    'fi': ['Hei', 'Mitä kuuluu?', 'Kiitos', 'Kyllä', 'Ei', 'Ole hyvä', 'Anteeksi', 'Hyvää huomenta', 'Hyvää yötä', 'Tervetuloa', 'Näkemiin', 'Rakastan sinua', 'Apua', 'Missä se on?', 'Vesi', 'Ruoka', 'Ystävä', 'Talo', 'Tänään', 'Huomenna'],
    'pl': ['Cześć', 'Jak się masz?', 'Dziękuję', 'Tak', 'Nie', 'Proszę', 'Przepraszam', 'Dzień dobry', 'Dobranoc', 'Witamy', 'Do widzenia', 'Kocham cię', 'Pomocy', 'Gdzie to jest?', 'Woda', 'Jedzenie', 'Przyjaciel', 'Dom', 'Dzisiaj', 'Jutro'],
    'uk': ['Привіт', 'Як справи?', 'Дякую', 'Так', 'Ні', 'Будь ласка', 'Вибачте', 'Доброго ранку', 'На добраніч', 'Ласкаво просимо', 'До побачення', 'Я тебе кохаю', 'Допомога', 'Де це?', 'Вода', 'Їжа', 'Друг', 'Дім', 'Сьогодні', 'Завтра'],
    'cs': ['Ahoj', 'Jak se máš?', 'Děkuji', 'Ano', 'Ne', 'Prosím', 'Promiň', 'Dobré ráno', 'Dobrou noc', 'Vítejte', 'Nashledanou', 'Miluji tě', 'Pomoc', 'Kde to je?', 'Voda', 'Jídlo', 'Přítel', 'Dům', 'Dnes', 'Zítra'],
    'el': ['Γεια σου', 'Τι κάνεις;', 'Ευχαριστώ', 'Ναι', 'Όχι', 'Παρακαλώ', 'Συγγνώμη', 'Καλημέρα', 'Καληνύχτα', 'Καλώς ήρθες', 'Αντίο', "Σ' αγαπώ", 'Βοήθεια', 'Πού είναι;', 'Νερό', 'Φαγητό', 'Φίλος', 'Σπίτι', 'Σήμερα', 'Αύριο'],
    'he': ['שלום', 'מה שלומך?', 'תודה', 'כן', 'לא', 'בבקשה', 'סליחה', 'בוקר טוב', 'לילה טוב', 'ברוך הבא', 'להתראות', 'אני אוהב אותך', 'עזרה', 'איפה זה?', 'מים', 'אוכל', 'חבר', 'בית', 'היום', 'מחר'],
    'hi': ['नमस्ते', 'आप कैसे हैं?', 'धन्यवाद', 'हाँ', 'नहीं', 'कृपया', 'माफ़ कीजिए', 'सुप्रभात', 'शुभ रात्रि', 'स्वागत है', 'अलविदा', 'मैं तुमसे प्यार करता हूँ', 'मदद', 'यह कहाँ है?', 'पानी', 'खाना', 'दोस्त', 'घर', 'आज', 'कल'],
    'bn': ['হ্যালো', 'আপনি কেমন আছেন?', 'ধন্যবাদ', 'হ্যাঁ', 'না', 'অনুগ্রহ করে', 'দুঃখিত', 'সুপ্রভাত', 'শুভ রাত্রি', 'স্বাগতম', 'বিদায়', 'আমি তোমাকে ভালোবাসি', 'সাহায্য', 'এটা কোথায়?', 'পানি', 'খাবার', 'বন্ধু', 'বাড়ি', 'আজ', 'আগামীকাল'],
    'ta': ['வணக்கம்', 'எப்படி இருக்கீங்க?', 'நன்றி', 'ஆம்', 'இல்லை', 'தயவுசெய்து', 'மன்னிக்கவும்', 'காலை வணக்கம்', 'இரவு வணக்கம்', 'வரவேற்கிறோம்', 'போய் வருகிறேன்', 'நான் உன்னை காதலிக்கிறேன்', 'உதவி', 'இது எங்கே?', 'தண்ணீர்', 'உணவு', 'நண்பன்', 'வீடு', 'இன்று', 'நாளை'],
    'te': ['నమస్కారం', 'మీరు ఎలా ఉన్నారు?', 'ధన్యవాదాలు', 'అవును', 'కాదు', 'దయచేసి', 'క్షమించండి', 'శుభోదయం', 'శుభ రాత్రి', 'స్వాగతం', 'వీడ్కోలు', 'నేను నిన్ను ప్రేమిస్తున్నాను', 'సహాయం', 'ఇది ఎక్కడ ఉంది?', 'నీరు', 'ఆహారం', 'స్నేహితుడు', 'ఇల్లు', 'ఈరోజు', 'రేపు'],
    'zh': ['你好', '你好吗？', '谢谢', '是', '不', '请', '对不起', '早上好', '晚安', '欢迎', '再见', '我爱你', '帮助', '它在哪里？', '水', '食物', '朋友', '房子', '今天', '明天'],
    'ja': ['こんにちは', 'お元気ですか？', 'ありがとう', 'はい', 'いいえ', 'お願いします', 'すみません', 'おはようございます', 'おやすみなさい', 'ようこそ', 'さようなら', '愛しています', '助けて', 'それはどこですか？', '水', '食べ物', '友達', '家', '今日', '明日'],
    'ko': ['안녕하세요', '어떻게 지내세요?', '감사합니다', '네', '아니요', '부탁합니다', '죄송합니다', '좋은 아침', '안녕히 주무세요', '환영합니다', '안녕히 가세요', '사랑해요', '도와주세요', '그것은 어디에 있습니까?', '물', '음식', '친구', '집', '오늘', '내일'],
    'id': ['Halo', 'Apa kabar?', 'Terima kasih', 'Ya', 'Tidak', 'Tolong', 'Maaf', 'Selamat pagi', 'Selamat malam', 'Selamat datang', 'Selamat tinggal', 'Aku cinta kamu', 'Bantuan', 'Di mana itu?', 'Air', 'Makanan', 'Teman', 'Rumah', 'Hari ini', 'Besok'],
    'ms': ['Helo', 'Apa khabar?', 'Terima kasih', 'Ya', 'Tidak', 'Sila', 'Maaf', 'Selamat pagi', 'Selamat malam', 'Selamat datang', 'Selamat tinggal', 'Saya cinta awak', 'Tolong', 'Di mana ia?', 'Air', 'Makanan', 'Kawan', 'Rumah', 'Hari ini', 'Esok'],
    'th': ['สวัสดี', 'สบายดีไหม?', 'ขอบคุณ', 'ใช่', 'ไม่', 'กรุณา', 'ขอโทษ', 'สวัสดีตอนเช้า', 'ราตรีสวัสดิ์', 'ยินดีต้อนรับ', 'ลาก่อน', 'ฉันรักคุณ', 'ช่วยด้วย', 'มันอยู่ที่ไหน?', 'น้ำ', 'อาหาร', 'เพื่อน', 'บ้าน', 'วันนี้', 'พรุ่งนี้'],
    'vi': ['Xin chào', 'Bạn khỏe không?', 'Cảm ơn', 'Vâng', 'Không', 'Làm ơn', 'Xin lỗi', 'Chào buổi sáng', 'Chúc ngủ ngon', 'Chào mừng', 'Tạm biệt', 'Tôi yêu bạn', 'Giúp đỡ', 'Nó ở đâu?', 'Nước', 'Thức ăn', 'Bạn', 'Nhà', 'Hôm nay', 'Ngày mai'],
    'tl': ['Kamusta', 'Kamusta ka?', 'Salamat', 'Oo', 'Hindi', 'Pakiusap', 'Paumanhin', 'Magandang umaga', 'Magandang gabi', 'Maligayang pagdating', 'Paalam', 'Mahal kita', 'Tulong', 'Nasaan ito?', 'Tubig', 'Pagkain', 'Kaibigan', 'Bahay', 'Ngayon', 'Bukas'],
    'sw': ['Jambo', 'Habari yako?', 'Asante', 'Ndiyo', 'Hapana', 'Tafadhali', 'Samahani', 'Habari za asubuhi', 'Usiku mwema', 'Karibu', 'Kwaheri', 'Nakupenda', 'Msaada', 'Iko wapi?', 'Maji', 'Chakula', 'Rafiki', 'Nyumba', 'Leo', 'Kesho'],
    'am': ['ሰላም', 'እንዴት ነህ?', 'አመሰግናለሁ', 'አዎ', 'አይ', 'እባክዎ', 'ይቅርታ', 'እንደምን አደርክ', 'መልካም ምሽት', 'እንኳን ደህና መጣህ', 'ቻው', 'እወድሻለሁ', 'እርዳታ', 'የት ነው?', 'ውሃ', 'ምግብ', 'ጓደኛ', 'ቤት', 'ዛሬ', 'ነገ'],
    'hy': ['Բարև', 'Ինչպե՞ս ես', 'Շնորհակալություն', 'Այո', 'Ոչ', 'Խնդրում եմ', 'Ներողություն', 'Բարի լույս', 'Բարի գիշեր', 'Բարի գալուստ', 'Ցտեսություն', 'Ես սիրում եմ քեզ', 'Օգնություն', 'Որտե՞ղ է դա', 'Ջուր', 'Սնունդ', 'Ընկեր', 'Տուն', 'Այսօր', 'Վաղը'],
}

_CORE_INDEX = {}
for _i in range(len(CORE_CONCEPTS)):
    for _src, _row in CORE_PHRASES.items():
        _alias = _row[_i].strip()
        if not _alias:
            continue
        for _tgt, _trow in CORE_PHRASES.items():
            if _tgt != _src and _trow[_i].strip():
                _CORE_INDEX.setdefault((_src, _tgt, _phrase_key(_alias)),
                                       _trow[_i].strip())

GORANI_NOT_FOUND_NOTE = (
    "ببوورە، هێشتا ئەم دەقە لە فەرهەنگی گۆرانی (هەورامی)دا نییە. "
    "دەستەواژەیەکی باو تاقی بکەرەوە، وەک «وەشەنی؟» یان «سپاس»."
)

# --- Phrase templates with a variable part --------------------------------
_TEMPLATE_PATTERNS = [
    # (src, tgt, regex with one group, format with {x})
    ("en", "ckb", r"where is (?:the )?(.+)", "{x} لە کوێیە؟"),
    ("en", "ckb", r"my name is (.+)", "ناوم {x}ە"),
    ("en", "ckb", r"i am from (.+)|i'm from (.+)", "من خەڵکی {x}م"),
    ("en", "ckb", r"i love (.+)", "من {x}م خۆش دەوێت"),
    ("ar", "ckb", r"أين (.+)", "{x} لە کوێیە؟"),
    ("ar", "ckb", r"اسمي (.+)", "ناوم {x}ە"),
    ("ar", "ckb", r"أنا من (.+)", "من خەڵکی {x}م"),
    ("fa", "ckb", r"(.+) کجاست", "{x} لە کوێیە؟"),
    ("fa", "ckb", r"اسم من (.+) است", "ناوم {x}ە"),
    ("fa", "ckb", r"من اهل (.+) هستم", "من خەڵکی {x}م"),
    ("tr", "ckb", r"(.+) nerede", "{x} لە کوێیە؟"),
    ("tr", "ckb", r"benim adım (.+)|adım (.+)", "ناوم {x}ە"),
    ("ckb", "en", r"(.+) لە کوێیە", "Where is {x}?"),
    ("ckb", "en", r"ناوم (.+?)(?:یە|ە)", "My name is {x}"),
    ("ckb", "en", r"من خەڵکی (.+)م", "I am from {x}"),
    ("ckb", "ar", r"(.+) لە کوێیە", "أين {x}؟"),
    ("ckb", "fa", r"(.+) لە کوێیە", "{x} کجاست؟"),
    ("ckb", "tr", r"(.+) لە کوێیە", "{x} nerede?"),
]
_TEMPLATES = [(s, t, re.compile("^" + p + "$", re.IGNORECASE), fmt)
              for s, t, p, fmt in _TEMPLATE_PATTERNS]


def phrase_translate(text, src, tgt):
    """Return the dictionary translation of a common expression, or None.

    Covers en/ar/fa/tr <-> ckb (and cross pairs among them). Lookup is
    punctuation/case-insensitive; a few templates handle a variable part
    ("where is X", "my name is X", …).
    """
    if src == tgt:
        return None
    key = _phrase_key(text)
    if src == "gor" or tgt == "gor":
        hit = _GORANI_INDEX.get((src, tgt, key))
        if hit:
            return _capitalise(hit, tgt)
        hit = _CORE_INDEX.get((src, tgt, key))
        return _capitalise(hit, tgt) if hit else None
    if src not in _PHRASE_LANGS or tgt not in _PHRASE_LANGS:
        hit = _CORE_INDEX.get((src, tgt, key))
        return _capitalise(hit, tgt) if hit else None
    hit = _PHRASES.get((src, tgt, key)) or _CORE_INDEX.get((src, tgt, key))
    if hit:
        return _capitalise(hit, tgt)
    # Templates match case-preserved text so names keep their spelling.
    plain = re.sub(r"\s+", " ", re.sub(
        r"[؟?!.،,؛;:«»\"()\[\]…]", " ",
        normalize_sorani_chars(text))).strip()
    for s, t, pattern, fmt in _TEMPLATES:
        if s == src and t == tgt:
            m = pattern.match(plain)
            if m:
                x = next(g for g in m.groups() if g).strip()
                # A captured part that is itself a known phrase word is
                # translated too (where is the hospital -> نەخۆشخانەکە…).
                x_hit = _PHRASES.get((src, tgt, _phrase_key(x)))
                return _capitalise(fmt.format(x=x_hit or x), tgt)
    return None


def _capitalise(text, tgt):
    if tgt in ("en", "tr") and text:
        first = "İ" if tgt == "tr" and text[0] == "i" else text[0].upper()
        return first + text[1:]
    return text


# ---------------------------------------------------------------------------
# Post-editing Sorani model output for naturalness
# ---------------------------------------------------------------------------
_POST_EDIT_WORDS = {
    "سلاو": "سڵاو", "سلەو": "سڵاو", "تکایه": "تکایە", "زور": "زۆر",
    "خوش": "خۆش", "مال": "ماڵ", "بازار": "بازاڕ", "ماموستا": "مامۆستا",
    "باشەم": "باشم", "چیە": "چییە", "نیە": "نییە", "کویە": "کوێیە",
    "لەکوێ": "لە کوێ", "بۆکوێ": "بۆ کوێ", "ئەمرو": "ئەمڕۆ",
    "بچوک": "بچووک", "هەولير": "هەولێر", "نەخوشخانە": "نەخۆشخانە",
    "قوتابخانه": "قوتابخانە", "هاورێ": "هاوڕێ",
}


def post_edit_sorani(text):
    """Fix common unnatural Sorani in model output."""
    if not text:
        return text
    text = normalize_sorani_chars(text)
    for wrong, right in _POST_EDIT_WORDS.items():
        text = re.sub(
            rf"(?<![ء-يٮ-ە]){re.escape(wrong)}"
            rf"(?=(?:یە|ەکە|ەکان|ەکەم|ەکەت|م|ت|ی)?(?![ء-يٮ-ە]))",
            right, text)
    # Greeting: چۆنە -> چۆنیت only in greeting position, not "how is this".
    if text.startswith("سڵاو"):
        text = text.replace("چۆنە", "چۆنیت")
    text = re.sub(r"^چۆنە(?=[؟?!.\s]|$)", "چۆنیت", text)
    text = re.sub(r"(تۆ\s+)چۆنە", r"\1چۆنیت", text)
    text = text.replace("بەخێر بێیت", "بەخێربێیت")
    text = text.replace("بەخێر بێن", "بەخێربێن")
    text = text.replace("سوپاس بۆ تۆ", "سوپاست دەکەم")
    text = text.replace("سوپاس بۆ ئێوە", "سوپاستان دەکەم")
    # Punctuation spacing and model artefacts.
    text = re.sub(r"\s+([؟?!.،,؛:])", r"\1", text)
    text = re.sub(r"([؟?!])\1+", r"\1", text)
    text = re.sub(r"\.{3,}", "…", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"^\s*(ckb_Arab|ckb|kurdish)[:\-]\s*", "", text,
                  flags=re.IGNORECASE)
    return text.strip()

# ---------------------------------------------------------------------------
# Language detection (script + lexicon heuristics)
# ---------------------------------------------------------------------------
# Sorani-specific letters: ڕ ڵ ێ ە ۆ ڤ ; also گ چ پ ژ shared with Persian.
_SORANI_CHARS = set("ڕڵێەۆڤ")
_SORANI_WORDS = {
    "و", "لە", "بۆ", "کە", "ئەم", "ئەو", "من", "تۆ", "ئێمە", "ئێوە",
    "دەبێت", "دەکرێت", "هەیە", "نییە", "زۆر", "باشە", "سڵاو", "سوپاس",
    "کوردستان", "هەواڵ", "ئەمڕۆ", "سبەی", "دوێنێ", "چۆن", "چی", "کێ",
    "دەڵێت", "دەکات", "بوو", "دەبێ", "ناکات", "ئەگەر", "بەڵام", "یان",
}
_PERSIAN_CHARS = set("گچپژ")
_PERSIAN_WORDS = {
    "و", "در", "به", "از", "که", "این", "آن", "من", "تو", "ما", "شما",
    "است", "نیست", "می‌شود", "می‌کند", "برای", "با", "را", "سلام", "ممنون",
    "امروز", "فردا", "دیروز", "چطور", "چه", "کی", "اگر", "اما", "یا",
    "دارد", "ندارد", "بود", "شد", "خواهد", "باید", "خیلی", "خوب",
}
_URDU_CHARS = set("ٹڈڑےھں")
_PASHTO_CHARS = set("ټډړږښڼۍې")
_ARABIC_WORDS = {
    "في", "من", "إلى", "على", "أن", "ما", "لا", "هو", "هي", "كان", "يكون",
    "هذا", "هذه", "التي", "الذي", "مع", "عن", "بعد", "قبل", "عند", "لدى",
    "قال", "اليوم", "غدا", "أمس", "كيف", "ماذا", "من", "شكرا", "مرحبا",
}

_LATIN_STOPWORDS = {
    "en": "the and is are was were to of in for on with that this it as at be have has will would can could should i you he she we they my your not but".split(),
    "tr": "ve bir bu da de ne için gibi çok daha en hiç kadar sonra önce ben sen biz siz onlar nasıl neden evet hayır teşekkür merhaba bugün yarın dün".split(),
    "ku": "û ev ew ez tu em hûn ewên ji bo li ser di de ye ne ku çi çawa kengî spas silav îro sibê duh gelek baş".split(),
    "az": "və bu da də nə üçün kimi çox daha ən heç qədər sonra əvvəl mən sən biz siz onlar necə niyə bəli xeyr təşəkkür salam bu gün sabah dünən".split(),
    "de": "der die das und ist sind war waren zu von in für auf mit dass dies es als an sein haben hat wird würde kann könnte sollte ich du er sie wir ihr mein dein nicht aber".split(),
    "fr": "le la les et est sont était à de dans pour sur avec que ce il elle nous vous ils mon ton ne pas mais je tu merci bonjour aujourd'hui demain hier".split(),
    "es": "el la los las y es son era a de en para sobre con que esto él ella nosotros vosotros ellos mi tu no pero yo gracias hola hoy mañana ayer".split(),
    "it": "il lo la i gli le e è sono era a di in per su con che questo lui lei noi voi loro mio tuo non ma io grazie ciao oggi domani ieri".split(),
    "pt": "o a os as e é são era a de em para sobre com que isto ele ela nós vós eles meu teu não mas eu obrigado olá hoje amanhã ontem".split(),
    "nl": "de het een en is zijn was waren te van in voor op met dat dit het als aan hebben heeft zal zou kan kon ik jij hij zij wij mijn niet maar dank je hallo vandaag morgen gisteren".split(),
    "sv": "och det att i en jag hon han som på den med var sig för så till är men ett om hade de av icke mig du henne då sin nu har inte hans hennes där min man ej vid kunde skulle från ut när efter upp vi dem vara vad över än dig kan sina här ha mot alla under någon eller allt mycket sedan ju denna själv detta åt utan varor hur ingen mitt ni bli blev oss din dessa några deras blir mina samma vilken er sådan vår blivit dess inom mellan sådant varför varje vilka ditt vem vilket sitta sådana vart varifrån varthän tack hej idag imorgon igår".split(),
    "da": "og det at i en jeg hun han som på den med var sig for så til er men et om havde de af ikke mig du hende da sin nu har hans hendes der min man ej ved kunne skulle fra ud når efter op vi dem være hvad over end dig kan sine her have mod alle under nogen eller alt meget siden jo denne selv dette åt uden varer hvordan ingen mit ni blive blev os din disse nogle deres bliver mine samme hvilken jer sådan vores blevet dets inden mellem sådant hvorfor hver hvilke dit hvem hvilket sidde sådanne hvor tak hej i dag i morgen i går".split(),
    "no": "og det at i en jeg hun han som på den med var seg for så til er men et om hadde de av ikke meg du henne da sin nå har hans hennes der min mann ei ved kunne skulle fra ut når etter opp vi dem være hva over enn deg kan sine her ha mot alle under noen eller alt mye siden jo denne selv dette åt uten varer hvordan ingen mitt dere bli ble oss din disse noen deres blir mine samme hvilken dere slik vår blitt dets innen mellom slikt hvorfor hver hvilke ditt hvem hvilket sitte slike hvor takk hei i dag i morgen i går".split(),
    "fi": "ja se että ei kun niin kuin mutta ovat oli olen olet olemme olette ovat minä sinä hän me te he tämä tuo nämä nuo joka mikä kuka missä milloin miten miksi kyllä ei kiitos hei tänään huomenna eilen".split(),
    "pl": "i to się nie na jest są był była byli do z w dla o tym że tak jak ale po od za który która które ten ta ci ja ty on ona my wy oni mój twój dziękuję cześć dzisiaj jutro wczoraj".split(),
    "cs": "a to se ne na je jsou byl byla byli do z v pro o tom že tak jak ale po od za který která které ten ta ti já ty on ona my vy oni můj tvůj děkuji ahoj dnes zítra včera".split(),
    "id": "dan yang di ke dari ini itu adalah tidak ada akan dengan untuk pada saya kamu dia kami mereka bisa sudah juga atau jika karena tetapi terima kasih halo hari ini besok kemarin".split(),
    "ms": "dan yang di ke dari ini itu adalah tidak ada akan dengan untuk pada saya awak dia kami mereka boleh sudah juga atau jika kerana tetapi terima kasih hello hari ini esok semalam".split(),
    "vi": "và là của trong một có không người này đã được cho các với tôi bạn anh chị em chúng họ cảm ơn xin chào hôm nay ngày mai hôm qua".split(),
    "tl": "at ang ng sa na ay hindi mga ito iyon ako ikaw siya kami kayo sila para kung dahil pero salamat kumusta ngayon bukas kahapon".split(),
    "sw": "na ya kwa ni katika hii hiyo si kuna itakuwa na kwa ajili ya mimi wewe yeye sisi ninyi wao anaweza tayari pia au ikiwa kwa sababu lakini asante habari leo kesho jana".split(),
}
_LATIN_STOPWORDS = {k: set(v) for k, v in _LATIN_STOPWORDS.items()}


def _script_counts(text):
    counts = collections.Counter()
    for ch in text:
        o = ord(ch)
        if ch.isspace() or ch.isdigit() or not ch.isalpha():
            continue
        if 0x0600 <= o <= 0x06FF or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF:
            counts["arabic"] += 1
        elif 0x0400 <= o <= 0x04FF:
            counts["cyrillic"] += 1
        elif 0x0590 <= o <= 0x05FF:
            counts["hebrew"] += 1
        elif 0x0530 <= o <= 0x058F:
            counts["armenian"] += 1
        elif 0x1200 <= o <= 0x137F:
            counts["ethiopic"] += 1
        elif 0x0E00 <= o <= 0x0E7F:
            counts["thai"] += 1
        elif 0xAC00 <= o <= 0xD7AF:
            counts["hangul"] += 1
        elif 0x3040 <= o <= 0x30FF:
            counts["kana"] += 1
        elif 0x4E00 <= o <= 0x9FFF:
            counts["han"] += 1
        elif 0x0900 <= o <= 0x097F:
            counts["devanagari"] += 1
        elif 0x0980 <= o <= 0x09FF:
            counts["bengali"] += 1
        elif 0x0B80 <= o <= 0x0BFF:
            counts["tamil"] += 1
        elif 0x0C00 <= o <= 0x0C7F:
            counts["telugu"] += 1
        elif 0x0370 <= o <= 0x03FF:
            counts["greek"] += 1
        elif o < 0x0250:
            counts["latin"] += 1
        else:
            counts["other"] += 1
    return counts


def detect_language(text):
    """Return one of the 41 language codes (best-effort heuristic)."""
    counts = _script_counts(text)
    if not counts:
        return "en"
    script, _ = counts.most_common(1)[0]
    words = set(re.findall(r"[^\W\d_]+", text.lower(), flags=re.UNICODE))

    if script == "hebrew":
        return "he"
    if script == "armenian":
        return "hy"
    if script == "ethiopic":
        return "am"
    if script == "thai":
        return "th"
    if script == "hangul":
        return "ko"
    if script == "kana":
        return "ja"
    if script == "han":
        return "ja" if counts.get("kana") else "zh"
    if script == "devanagari":
        return "hi"
    if script == "bengali":
        return "bn"
    if script == "tamil":
        return "ta"
    if script == "telugu":
        return "te"
    if script == "greek":
        return "el"
    if script == "cyrillic":
        return "uk" if set(text) & set("іїєґІЇЄҐ") else "ru"
    if script == "arabic":
        # Gorani/Hawrami: exact phrase or distinctive words.
        if _phrase_key(text) in {_phrase_key(g) for g, _, _ in GORANI_ROWS}:
            return "gor"
        if words & {"وەشەنی", "چەنی", "باشەنی", "خاسەنا", "سپاس",
                    "نەمەزانوو", "ئارۆ", "هێزی", "گەرەکەنی", "گەرەکەنە"}:
            return "gor"
        chars = set(text)
        if chars & _URDU_CHARS and not (chars & _SORANI_CHARS):
            return "ur"
        if chars & _PASHTO_CHARS and not (chars & _SORANI_CHARS):
            return "ps"
        sorani = len(chars & _SORANI_CHARS) * 3 + len(words & _SORANI_WORDS)
        # Short / misspelled Sorani: wordlist and known-misspelling hits
        # (باشم، سلاو، جۆنی) count strongly, unless the word is also a
        # common Arabic/Persian word.
        sorani += 3 * len((words & SORANI_WORDS) - _PERSIAN_WORDS
                          - _ARABIC_WORDS)
        sorani += 3 * len(words & set(MISSPELLINGS))
        # Sorani uses ە/ێ/ۆ/ڕ/ڵ; Persian uses ی/ک (vs Arabic ي/ك) and گچپژ.
        persian = len(words & _PERSIAN_WORDS) + (2 if chars & set("یک") else 0)
        if chars & _PERSIAN_CHARS and not (chars & _SORANI_CHARS):
            persian += 1
        arabic = len(words & _ARABIC_WORDS) + (2 if chars & set("يك") else 0)
        best = max((sorani, "ckb"), (persian, "fa"), (arabic, "ar"))
        return best[1] if best[0] > 0 else "ar"
    # Latin script
    lowered = text.lower()
    if re.search(r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]", lowered):
        return "vi"
    scores = {code: len(words & stop) for code, stop in _LATIN_STOPWORDS.items()}
    # Diacritic hints
    if set(lowered) & set("şğ"):
        scores["tr"] = scores.get("tr", 0) + 2
        scores["az"] = scores.get("az", 0) + 1
    if "ı" in lowered:
        scores["tr"] = scores.get("tr", 0) + 2
    if "ə" in lowered:
        scores["az"] = scores.get("az", 0) + 3
    if set(lowered) & set("êîû") and set(lowered) & set("şç"):
        scores["ku"] = scores.get("ku", 0) + 2
    if set(lowered) & set("łżźń"):
        scores["pl"] = scores.get("pl", 0) + 3
    if set(lowered) & set("řěůďťň"):
        scores["cs"] = scores.get("cs", 0) + 3
    if set(lowered) & set("äöüß"):
        scores["de"] = scores.get("de", 0) + 1
        scores["fi"] = scores.get("fi", 0) + 1
    if "ñ" in lowered or "¿" in text or "¡" in text:
        scores["es"] = scores.get("es", 0) + 3
    if set(lowered) & set("ãõç"):
        scores["pt"] = scores.get("pt", 0) + 2
    if set(lowered) & set("åæø"):
        for c in ("sv", "da", "no"):
            scores[c] = scores.get(c, 0) + 1
    best_code, best_score = max(scores.items(), key=lambda kv: kv[1])
    return best_code if best_score > 0 else "en"
