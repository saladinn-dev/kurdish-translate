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
assert len(LANGUAGES) == 40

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
    if src == tgt or src not in _PHRASE_LANGS or tgt not in _PHRASE_LANGS:
        return None
    key = _phrase_key(text)
    hit = _PHRASES.get((src, tgt, key))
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
    """Return one of the 40 language codes (best-effort heuristic)."""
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
