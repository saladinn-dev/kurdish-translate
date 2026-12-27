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
    # Cycle A 2026-12-26 10:43: seasons/animals/cooking/body/
    # school/transport/home/numbers/family/emotions probe.
    "بەهار گوڵەکان دەگەشێنەوە", "هاوین هەوا زۆر گەرمە", "پایز گەڵاکان زەرد دەبن",
    "زستان بەفر دەبارێت", "هەورەکان لە ئاسمانن", "هەورەبروسکە دەنگی هەیە",
    "ڕەشەبا لە شاخەکانەوە دێت", "تەرزە لە ئاسمانەوە دەکەوێت", "تەم لە بەیانیاندا هەیە",
    "ڕووبارەکە لە شاخەوە دێت", "کانییەکە ئاوەکەی ساردە", "دەشتەکە سەوزە",
    "باخەکە پڕە لە دار", "کێڵگەکە گەنمی هەیە", "زەوییەکە وشکە",
    "پشیلەکە لەسەر دیوارەکەیە", "سەگەکە دەحەپێت", "ئەسپەکە خێرا ڕادەکات",
    "مەڕەکان لە دەشتەکەن", "بزنەکە لە شاخەکەیە", "مانگاکە شیر دەدات",
    "باڵندەکان لە ئاسمان دەفڕن", "ماسی لە ئاودا دەژی", "هەنگ هەنگوین دروست دەکات",
    "پەپوولەکە جوانە", "مێشەکە بچووکە", "کۆترەکە سپییە",
    "قازەکە لە ئاوەکەدایە", "مریشکەکە هێلکە دەکات", "کەروێشکەکە خێرایە",
    "چێشتلێنەرەکە خواردن دروست دەکات", "برنجەکە لە مەنجەڵەکەدایە", "گۆشتەکە لە تاوەکەدا دەبرژێت",
    "سەوزەکان لە بازاڕ دەکڕم", "تەماتەکە سوورە", "پیازەکە تیژە",
    "خوێ لە خواردنەکەدا هەیە", "شەکرەکە شیرینە", "ڕۆنەکە گەرمە",
    "هێلکەکە دەبرژێنم", "ماستەکە ترشە", "هەنگوینەکە شیرینە",
    "قاوەکە تاڵە", "شەربەتەکە ساردە", "کێکەکە لە فڕنەکەدایە",
    "پزیشکەکە نەخۆشەکە دەپشکنێت", "دەرمانەکە لە دەرمانخانەکەیە", "برینەکەم ئازاری هەیە",
    "خوێنەکەم پشکنی", "دڵەکەم خێرا لێدەدات", "چاوەکانم ماندوون",
    "گوێم دەبیستێت", "ددانەکانم سپین", "قژم درێژە",
    "دەستەکانم ساردن", "پێیەکانم ئازاریان هەیە", "پشتم دێشێت",
    "گەدەم ئازاری هەیە", "تاگرتووم و دەلەرزم", "دەبێت پشوو بدەم",
    "قوتابییەکە وانەکەی دەخوێنێت", "مامۆستاکە لە پۆلەکەدایە", "بیرکاری وانەیەکی قورسە",
    "مێژوو دەخوێنم", "جوگرافیا خۆشە", "زمانی ئینگلیزی فێر دەبم",
    "دەفتەرەکەم لە جانتاکەمە", "قەڵەمەکەم شکاوە", "تەختەکە ڕەشە",
    "پرسیارەکان ئاسانن", "وەڵامەکانم دروستن", "هەڵەکانم ڕاست دەکەمەوە",
    "کتێبخانەکە بێدەنگە", "زانست گرنگە", "هونەر جوانە",
    "ئۆتۆمبێلەکە لە ڕێگاکەدایە", "پاسەکە دێت", "شەمەندەفەرەکە خێرایە",
    "فڕۆکەکە لە ئاسمانە", "کەشتییەکە لە دەریادایە", "پاسکیلەکەم نوێیە",
    "ماتۆڕەکە دەنگی بەرزە", "تاکسییەکە وەستاوە", "ڕێگاکە قەرەباڵغە",
    "پردەکە درێژە", "وێستگەکە نزیکە", "بلیتەکەم لە گیرفانمە",
    "جانتاکەم قورسە", "گەشتەکە خۆش بوو", "هۆتێلەکە لە ناوەندی شارە",
    "ژووری دانیشتن گەورەیە", "چێشتخانەکە پاکە", "گەرماوەکە گەرمە",
    "نوێنەکەم نەرمە", "سەرینەکە سپییە", "کورسییەکە لەسەر زەوییەکەیە",
    "مێزەکە دارە", "قەنەفەکە نەرمە", "تەلەفزیۆنەکە کراوەیە",
    "سەلاجەکە ساردە", "جلشۆرەکە کار دەکات", "باکێشەکە دەسوڕێتەوە",
    "گڵۆپەکە ڕووناکە", "پەردەکە داخراوە", "فەرشەکە سوورە",
    "یەک کتێبم هەیە", "دوو برام هەیە", "سێ خوشکم هەیە",
    "چوار ڕۆژە لێرەم", "پێنج ساڵە کار دەکەم", "شەش مانگە دەخوێنم",
    "حەوت ڕۆژ لە هەفتەیەکدایە", "هەشت کاتژمێر دەخەوم", "نۆ کەس هاتن",
    "دە کتێبم کڕی", "کاتژمێرەکە دە و نیوە", "نیوەڕۆ نان دەخۆین",
    "نیوەشەو دەخەوم", "بەیانی زوو دەڕۆم", "ئێوارە دەگەڕێمەوە",
    "داپیرەم لە گوندە", "باپیرەم پیرە", "مامم لە هەولێرە",
    "خاڵم لە سلێمانییە", "پورم مامۆستایە", "ئامۆزاکەم هاوڕێمە",
    "دراوسێکەمان باشە", "میوانەکان هاتن", "منداڵەکان یاری دەکەن",
    "گەنجەکان کار دەکەن", "پیرەکان پشوو دەدەن", "ژنەکە چێشت لێدەنێت",
    "پیاوەکە لە بازاڕە", "کوڕەکە دەخوێنێت", "کچەکە گۆرانی دەڵێت",
    "هیوادارم سەرکەوتوو بیت", "ترسم هەیە لە تاریکی", "تووڕەم لە درۆ",
    "شەرم دەکەم", "شانازی دەکەم بە وڵاتەکەم", "خەمبارم ئەمڕۆ",
    "دڵخۆشی گرنگە", "ئاشتی لە وڵاتەکەدا هەیە", "ئازادی مافی هەمووانە",
    "دادپەروەری گرنگە", "ڕاستی دەڵێم", "درۆ ناکەم",
    "متمانەم پێت هەیە", "ڕێز لە گەورەکان دەگرم", "خۆشەویستی جوانە",
    # Cycle A 2026-12-26 14:43: work/tech/sports/music/clothes/
    # money/nature/health/actions/feelings probe (30 FP fixed).
    "نووسینگەکە لە نهۆمی دووەمە", "بەڕێوەبەرەکە کۆبوونەوەی هەیە", "فەرمانبەرەکان کار دەکەن",
    "ڕاپۆرتەکە ئامادەیە", "ئیمزاکەم لەسەر بەڵگەنامەکەیە", "مۆرەکە لەسەر مێزەکەیە",
    "داواکارییەکەم پێشکەش کرد", "وەڵامی داواکارییەکە هات", "کۆمپانیاکە گەورەیە",
    "مووچەکەم ئەم مانگە هات", "کرێی ماڵەکە گرانە", "گرێبەستەکە واژۆ کرا",
    "کارمەندەکە ماندووە", "پشووی هەفتە سبەیە", "کاتی کار تەواو بوو",
    "کۆمپیوتەرەکەم خاوە", "ئینتەرنێتەکە خێرایە", "تۆڕەکە پچڕاوە",
    "شاشەکە گەورەیە", "کیبۆردەکە نوێیە", "ماوسەکە کار ناکات",
    "پرۆگرامەکە داخرا", "فایلەکەم هەڵگرت", "وێنەکە ڕوونە",
    "ڤیدیۆکە درێژە", "دەنگەکە بەرزە", "پاترییەکە تەواو بوو",
    "بارگاویکەرەکەم لە ماڵەوەیە", "هێڵەکە لاوازە", "نامەی دەنگی نارد",
    "تۆپەکە لە یاریگاکەیە", "تیپەکەمان بردییەوە", "یاریزانەکە خێرایە",
    "گۆڵەکە جوان بوو", "ڕاهێنەرەکە تووڕەیە", "مەلە دەکەم لە حەوزەکەدا",
    "ڕاکردن تەندروستە", "وەرزش گرنگە بۆ جەستە", "شاخەوانی خۆشە",
    "پاسکیل سواری دەکەم", "کێشەکەم کەم بووەوە", "ماسولکەکانم ئازاریان هەیە",
    "یارییەکە سبەی دەست پێ دەکات", "هاندەرەکان دڵخۆشن", "ناوبژیوانەکە دادپەروەرە",
    "گۆرانییەکە خۆشە", "مۆسیقاکە هێمنە", "دەفەکە دەنگی بەرزە",
    "شمشاڵەکە کۆنە", "هەڵپەڕکێ لە جەژنەکەدا هەیە", "شاعیرەکە هۆنراوە دەنووسێت",
    "چیرۆکەکە درێژە", "فیلمەکە سەرنجڕاکێشە", "شانۆکە پڕە لە خەڵک",
    "نیگارکێشەکە وێنە دەکێشێت", "ڕەنگەکان جوانن", "کتێبی شیعر دەخوێنمەوە",
    "ڕۆمانەکە بەناوبانگە", "نووسەرەکە ناسراوە", "وەرگێڕەکە زیرەکە",
    "کراسەکەم سپییە", "پانتۆڵەکە درێژە", "پێڵاوەکانم نوێن",
    "کڵاوەکە لەسەر سەرمە", "چاکەتەکە گەرمە", "دەستکێشەکانم لە گیرفانمن",
    "ملپێچەکە سوورە", "گۆرەوییەکان پاکن", "جلەکانم شۆرد",
    "قوماشەکە نەرمە", "دوگمەکە کەوت", "قایشەکەم ڕەشە",
    "عەباکە درێژە", "کۆتەکەم لە ماڵەوەیە", "تەشێرەکە بچووکە",
    "بانکەکە داخراوە", "حیسابەکەم لە بانکە", "قەرزەکەم دایەوە",
    "سودەکە کەمە", "نرخی زێڕ بەرز بووەوە", "دۆلارەکە گران بوو",
    "بازرگانەکە دەوڵەمەندە", "دوکانەکە کراوەیە", "کڕیارەکان زۆرن",
    "فرۆشیارەکە بەڕێزە", "کاڵاکە باشە", "کێشەکە دوو کیلۆیە",
    "مەترەکە درێژە", "ژمارەکە گەورەیە", "حیسابەکە دروستە",
    "دارستانەکە سەوزە", "ڕووبارەکان پڕن لە ئاو", "کێوەکە بەرزە",
    "دۆڵەکە قووڵە", "بیابانەکە وشکە", "زەریاکە گەورەیە",
    "دوورگەکە بچووکە", "کەنارەکە خۆڵە", "جوتیارەکە زەوییەکە دەکێڵێت",
    "تۆوەکە چاندرا", "بەرهەمەکە زۆرە", "مەڕدارەکە لە دەشتە",
    "ئاژەڵەکان لە گوندەکەن", "کانیاوەکە ساردە", "باخچەکە پڕە لە گوڵ",
    "ئێسکەکانم ئازاریان هەیە", "خوێنبەرەکەم بەرزە", "هەناسەم تەنگە",
    "کۆکەکەم زۆرە", "قورگم دێشێت", "لووتم گیراوە",
    "شانم ئازاری هەیە", "ئەژنۆم دێشێت", "پەنجەکانم ساردن",
    "نینۆکەکانم درێژن", "ڕوومەتم سوورە", "لێوەکانم وشکن",
    "زمانم ئازاری هەیە", "ملم دێشێت", "سنگم ئازاری هەیە",
    "بەیانی زوو هەستام", "دەست و دەموچاوم شۆرد", "جلەکانم لەبەر کرد",
    "قاوەڵتیم خوارد", "بۆ کار ڕۆیشتم", "لە ڕێگا هاوڕێکەم بینیم",
    "پێکەوە قسەمان کرد", "ئێوارە گەڕامەوە ماڵەوە", "شێوم ئامادە کرد",
    "تەلەفزیۆنم سەیر کرد", "کتێبێکم خوێندەوە", "نامەیەکم نووسی",
    "سبەی سەفەر دەکەم", "هەفتەی داهاتوو دەگەڕێمەوە", "دوێنێ میوانمان هەبوو",
    "بۆچی دڵتەنگیت؟", "کەی دەگەیتە ماڵەوە؟", "چۆن ئەم کارە دەکەیت؟",
    "کێ ئەمەی کردووە؟", "لە کوێ دەژیت؟", "چەندە نرخەکەی؟",
    "ئایا دەتوانیت یارمەتیم بدەیت؟", "دڵنیایت لە وەڵامەکەت؟", "سەرسامم بەم هەواڵە",
    "نیگەرانم بۆ داهاتوو", "ئارامم ئەمڕۆ", "بێزارم لە چاوەڕوانی",
    "دڵم پڕە لە هیوا", "چاوەکانم پڕن لە فرمێسک", "پێکەنینەکەی خۆشە",
    # Cycle A 2026-12-26 18:43: law/house/kitchen/education/weather/places/family/time/colours/negation
    "دادگاکە لە شارەکەیە", "دادوەرەکە دادپەروەرە", "پارێزەرەکەم زیرەکە",
    "یاساکە ڕوونە", "پۆلیسەکە لە شەقامەکەیە", "تاوانبارەکە گیرا",
    "بەندینخانەکە دوورە", "سزاکە قورسە", "شایەتەکە ڕاستی وت",
    "بەڵگەکە بەهێزە", "کێشەکە لە دادگایە", "مافەکانم دەپارێزم",
    "ئازادی گرنگە", "دەستوورەکە نوێیە", "هەڵبژاردنەکە سبەیە",
    "دیوارەکە بەرزە", "سەقفەکە نوێیە", "پەنجەرەکان کراوەن",
    "دەرگاکە داخراوە", "قادرمەکان درێژن", "نهۆمەکە سێیەمە",
    "حەوشەکە گەورەیە", "باخەکە سەوزە", "کۆڵانەکە تەسکە",
    "گەڕەکەکەمان ئارامە", "خانووەکە کۆنە", "شوقەکە بچووکە",
    "مەتبەخەکە پاکە", "حەمامەکە گەورەیە", "ژووری نووستن ئارامە",
    "برنجەکە کوڵاوە", "گۆشتەکە برژاوە", "شۆرباکە گەرمە",
    "نانەکە تازەیە", "پەنیرەکە سوێرە", "هەنگوینەکە شیرینە",
    "زەیتەکە لە مەتبەخە", "خوێکە کەمە", "شەکرەکە لە چایەکەدایە",
    "میوەکان تازەن", "سێوەکە سوورە", "مۆزەکە زەردە",
    "ترێکە شیرینە", "هەنارەکە گەورەیە", "لیمۆکە ترشە",
    "زانکۆکە لە هەولێرە", "قوتابییەکان دەخوێنن", "مامۆستاکە وانە دەڵێتەوە",
    "تاقیکردنەوەکە قورسە", "نمرەکەم بەرزە", "کتێبخانەکە گەورەیە",
    "پۆلەکە پڕە", "دەفتەرەکەم نوێیە", "قەڵەمەکە شینە",
    "تەختەکە ڕەشە", "وانەکە ئاسانە", "هاوپۆلەکانم باشن",
    "بڕوانامەکەم وەرگرت", "خوێندن گرنگە", "زانیاری بەسوودە",
    "هەواکە ساردە ئەمڕۆ", "بارانەکە بەهێزە", "بەفرەکە سپییە",
    "هەورەکان ڕەشن", "هەتاوەکە گەرمە", "باکە بەهێزە",
    "هەورەبروسکە دەنگی بەرزە", "تەمەکە چڕە", "بەهارەکە جوانە",
    "هاوینەکە گەرمە", "پاییزەکە ساردە", "زستانەکە درێژە",
    "ئاسمانەکە شینە", "مانگەکە ڕووناکە", "ئەستێرەکان دەدرەوشێنەوە",
    "هەولێر شارێکی گەورەیە", "سلێمانی جوانە", "دهۆک لە باکوورە",
    "کەرکووک شارێکی کۆنە", "زاخۆ لە سنوورە", "هەڵەبجە شارێکی خۆشە",
    "ڕانیە لە دەشتە", "سۆران گەورە بووە", "ئاکرێ کۆنە",
    "شەقڵاوە خۆشە", "دوکان دەریاچەی هەیە", "قەڵادزێ دوورە",
    "چەمچەماڵ گەرمە", "کەلار لە گەرمیانە", "خانەقین کۆنە",
    "باوکم لە ماڵەوەیە", "دایکم چێشت لێ دەنێت", "براکەم گەورەیە",
    "خوشکەکەم بچووکە", "مامم لە گوندە", "خاڵم لە شارە",
    "پوورم میهرەبانە", "باپیرم پیرە", "نەنکم چیرۆک دەگێڕێتەوە",
    "منداڵەکان یاری دەکەن", "کوڕەکەم قوتابییە", "کچەکەم زیرەکە",
    "هاوسەرەکەم باشە", "خێزانەکەمان گەورەیە", "خزمەکانمان زۆرن",
    "ئەمڕۆ هەینییە", "سبەی شەممەیە", "دوێنێ پێنجشەممە بوو",
    "هەفتەکە تەواو بوو", "مانگەکە نوێیە", "ساڵەکە کۆتایی هات",
    "کاتژمێرەکە هەشتە", "بەیانی زووە", "نیوەڕۆ گەرمە",
    "ئێوارە ساردە", "شەو تاریکە", "کاتی پشوو هات",
    "جەژنەکە نزیکە", "ڕۆژی لەدایکبوونم سبەیە", "مێژووەکە کۆنە",
    "ڕەنگەکە سوورە", "شینەکە جوانە", "سەوزەکە تازەیە",
    "زەردەکە ڕووناکە", "ڕەشەکە تاریکە", "سپییەکە پاکە",
    "قاوەییەکە کۆنە", "پەمەییەکە جوانە", "شێوەکە بازنەییە",
    "چوارگۆشەکە گەورەیە", "سێگۆشەکە بچووکە", "هێڵەکە ڕاستە",
    "قەبارەکە گەورەیە", "کێشەکە قورسە", "درێژییەکە زۆرە",
    "نەڕۆیشتم بۆ بازاڕ", "نەمخوارد نانەکە", "نەبینیم هاوڕێکەم",
    "نەنووسی نامەکە", "دەڕۆم بۆ ماڵەوە", "دەخوێنم کتێبەکە",
    "دەنووسم نامەیەک", "دەبینم فیلمەکە", "ڕۆیشتم بۆ قوتابخانە",
    "خواردم نانەکە", "بینیم هاوڕێکەم", "نووسیم نامەکە",
    "دەتوانم بڕۆم", "ناتوانم بێم", "دەمەوێت بچم",
    # Cycle A 2026-12-26 22:43: farming/tools/plants/birds/clothing/banking/media/body/comparatives/actions
    "جوتیارەکە گەنم دەچێنێت", "کێڵگەکە گەورەیە", "تراکتۆرەکە نوێیە",
    "ئاودێری گرنگە بۆ کشتوکاڵ", "بەرهەمەکە زۆرە ئەمساڵ", "جۆکە زەرد بووە",
    "برنج لە دەشتەکە دەچێنرێت", "باخەوانەکە دارەکان دەبڕێت", "ڕەزەکە پڕە لە ترێ",
    "زەیتوونەکە سەوزە", "هەنارەکە لە باخەکەیە", "گوێزەکە لە دارەکە کەوت",
    "پەتاتەکە لە زەوییەکەدایە", "تەماتەکە سوور بووە", "خەیارەکە تازەیە",
    "چەکووشەکە قورسە", "بزمارەکە بچووکە", "مشارەکە تیژە",
    "دەرزییەکە باریکە", "دەزووەکە درێژە", "مەقەسەکە لە مێزەکەیە",
    "کلیلەکە لە دەرگاکەیە", "قوفڵەکە کۆنە", "گوریسەکە بەهێزە",
    "تەورەکە لە دارەکەیە", "بێڵەکە لە باخەکەیە", "چەقۆکە تیژە",
    "کەوچکەکە گەورەیە", "چەنگاڵەکە لە قاپەکەیە", "مەنجەڵەکە لە ئاگرەکەیە",
    "دارەکە بەرزە", "گەڵاکان سەوزن", "گوڵەکە بۆنی خۆشە",
    "ڕەگەکە لە خاکەکەدایە", "لقەکە شکا", "تۆوەکە بچووکە",
    "چیمەنەکە سەوزە", "دەشتەکە فراوانە", "دۆڵەکە قووڵە",
    "تەپۆڵکەکە بەرزە", "کانییەکە ئاوی سازگارە", "ڕووبارەکە درێژە",
    "جۆگەکە باریکە", "بەردەکە گەورەیە", "لمەکە گەرمە",
    "هەڵۆکە لە ئاسمانە", "کۆترەکە دەفڕێت", "چۆلەکەکە بچووکە",
    "قازەکە سپییە", "مراوییەکە لە ئاوەکەیە", "مریشکەکە هێلکە دەکات",
    "کەڵەشێرەکە دەخوێنێت", "هەنگەکە هەنگوین دروست دەکات", "پەپوولەکە جوانە",
    "مێروولەکە بچووکە", "جاڵجاڵۆکەکە لە دیوارەکەیە", "مێشەکە دەفڕێت",
    "گورگەکە لە شاخەکەیە", "ڕێوییەکە زیرەکە", "کەروێشکەکە خێرایە",
    "کراسەکەم نوێیە", "پانتۆڵەکە ڕەشە", "چاکەتەکە گەرمە",
    "کڵاوەکە سوورە", "دەستکێشەکەم لە ماڵەوەیە", "گۆرەوییەکە سپییە",
    "پێڵاوەکەم کۆنە", "قایشەکە درێژە", "عەبایەکە ڕەشە",
    "جلی کوردی جوانە", "شاڵەکە نەرمە", "ملپێچەکە گەرمە",
    "دوگمەکە کەوت", "گیرفانەکە پڕە", "قوماشەکە باشە",
    "بانکەکە لە شارەکەیە", "حیسابەکەم لە بانکەکەیە", "پارەکەم لە گیرفانمە",
    "قەرزەکەم زۆرە", "مووچەکەم کەمە", "نرخەکە بەرزە",
    "بازاڕەکە پڕە ئەمڕۆ", "دوکانەکە کراوەیە", "کڕیارەکە هات",
    "فرۆشیارەکە میهرەبانە", "وەسڵەکەم وەرگرت", "دراوەکە نوێیە",
    "دینارەکە لە عێراقە", "دۆلارەکە گرانە", "زێڕەکە بەنرخە",
    "هەواڵەکە نوێیە", "ڕۆژنامەکە لە مێزەکەیە", "تەلەفزیۆنەکە گەورەیە",
    "ڕادیۆکە دەنگی بەرزە", "هەواڵنێرەکە لە شارەکەیە", "وێنەکە ڕوونە",
    "ڤیدیۆکە درێژە", "دەنگەکە ڕوونە", "ئینتەرنێتەکە خێرایە",
    "مۆبایلەکەم نوێیە", "لاپتۆپەکە قورسە", "شاشەکە گەورەیە",
    "کیبۆردەکە ڕەشە", "باترییەکە تەواو بوو", "شەحنەکە لە ژوورەکەیە",
    "سەرەم دەئێشێت", "چاوم سوورە", "گوێم دەبیستێت",
    "لووتم گیراوە", "دەمم وشکە", "زمانم سوورە",
    "ددانم دەئێشێت", "ملم ڕەقە", "شانم دەئێشێت",
    "پشتم ڕاستە", "سنگم فراوانە", "سکم پڕە",
    "دەستم دەلەرزێت", "پێم ساردە", "ئەژنۆم دەئێشێت",
    "ئەمە باشترە لەوە", "ئەوە خراپترە", "ماڵەکەمان گەورەترە",
    "شارەکە بچووکترە", "ڕێگاکە درێژترە", "کێوەکە بەرزترە",
    "ئاوەکە ساردترە", "هەواکە گەرمترە", "کتێبەکە قورسترە",
    "نرخەکە هەرزانترە", "کارەکە ئاسانترە", "پرسیارەکە قورسترە",
    "هاوڕێکەم زیرەکترە", "منداڵەکە بچووکترە", "ڕۆژەکە درێژترە",
    "بەیانی زوو هەڵسام", "دەست و دەمم شوشت", "جلەکانم لەبەر کرد",
    "چایەکم خواردەوە", "بۆ کار ڕۆیشتم", "لە کار گەڕامەوە",
    "نانم کڕی لە بازاڕ", "هاوڕێکەم بینی لە ڕێگا", "قسەمان کرد پێکەوە",
    "پێکەنینمان هات", "ماڵەوە گەیشتم ئێوارە", "شێوم خوارد لەگەڵ خێزانەکەم",
    "تەلەفزیۆنم سەیر کرد", "زوو خەوتم دوێنێ شەو", "خەونێکی خۆشم بینی",
    # Cycle A 2026-12-27 02:43: geography/fruit/appliances/professions/science/shopping/wedding/traffic/sea/office
    "پایتەختەکە گەورەیە", "سنوورەکە دوورە", "نەخشەکە لە دیوارەکەیە",
    "باکوور ساردە", "باشوور گەرمە", "ڕۆژهەڵات خۆر هەڵدێت",
    "ڕۆژئاوا خۆر ئاوا دەبێت", "بیابانەکە وشکە", "دارستانەکە چڕە",
    "دەریاچەکە قووڵە", "گردەکە بەرزە", "ئەشکەوتەکە تاریکە",
    "خاکەکە بەپیتە", "ئاووهەواکە گۆڕاوە", "کەنارەکە جوانە",
    "قەیسییەکە شیرینە", "شەفتاڵووکە گەورەیە", "گێلاسەکە سوورە",
    "کاڵەکەکە گەورەیە", "شووتییەکە شیرینە", "پرتەقاڵەکە ترشە",
    "مۆزەکە زەردە", "خورماکە شیرینە", "هەنجیرەکە نەرمە",
    "تووکە ڕەشە", "بادەمەکە گرانە", "پیازەکە تیژە",
    "سیرەکە بۆنی هەیە", "گێزەرەکە درێژە", "باینجانەکە ڕەشە",
    "سەلاجەکە پڕە", "غەسالەکە نوێیە", "تەباخەکە گەرمە",
    "فڕنەکە کراوەیە", "ئوتووکە گەرمە", "پانکەکە دەسووڕێتەوە",
    "سپلیتەکە ساردە", "سۆبەکە گەرمە", "قەنەفەکە نەرمە",
    "دۆشەکەکە نوێیە", "بەتانییەکە گەرمە", "سەرینەکە نەرمە",
    "ئاوێنەکە گەورەیە", "چراکە ڕووناکە", "گڵۆپەکە سووتا",
    "پزیشکەکە لە نەخۆشخانەکەیە", "پەرستارەکە میهرەبانە", "ئەندازیارەکە زیرەکە",
    "پارێزەرەکە لە دادگایە", "دادوەرەکە دادپەروەرە", "شۆفێرەکە ماندووە",
    "نانەواکە نان دەکات", "قەسابەکە گۆشت دەفرۆشێت", "دارتاشەکە مێز دروست دەکات",
    "ئاسنگەرەکە ئاسن دەکووتێت", "بەرگدوورەکە جل دەدوورێت", "سەرتاشەکە قژ دەبڕێت",
    "وێنەگرەکە وێنە دەگرێت", "ڕۆژنامەنووسەکە هەواڵ دەنووسێت", "گۆرانیبێژەکە دەنگی خۆشە",
    "فیزیا قورسە", "کیمیا لە تاقیگەکە دەخوێنین", "زیندەزانی وانەیەکی خۆشە",
    "بیرکاری گرنگە", "جوگرافیا لە قوتابخانە دەخوێنین", "مێژووەکە درێژە",
    "ئەدەبەکە جوانە", "گەردوونەکە گەورەیە", "هەسارەکە دوورە",
    "زەوییەکە دەسووڕێتەوە", "تاقیکردنەوەکە سبەیە", "ئامێرەکە نوێیە",
    "وزەکە گرنگە", "کارەباکە بڕا", "موگناتیسەکە ئاسن ڕادەکێشێت",
    "کیسەکە پڕە", "سەبەتەکە لە دەستمە", "تەرازووکە دروستە",
    "کیلۆیەک سێوم کڕی", "قوتووکە کراوەیە", "شوشەکە پڕە لە ئاو",
    "کارتۆنەکە قورسە", "مۆڵەکە گەورەیە", "فرۆشگاکە کراوەیە",
    "بەقاڵەکە لە گەڕەکەکەیە", "سەوزەفرۆشەکە سەوزە دەفرۆشێت", "میوەفرۆشەکە میوە دەفرۆشێت",
    "داشکانەکە گەورەیە", "نرخەکە هەرزانە", "پارەکەم دا بە فرۆشیارەکە",
    "زەماوەندەکە سبەیە", "بووکەکە جوانە", "زاواکە دڵخۆشە",
    "ئاهەنگەکە گەورەیە", "هەڵپەڕکێکە خۆشە", "دەهۆڵەکە دەنگی بەرزە",
    "زوڕناکە دەنگی خۆشە", "ئاڵتوونەکە گرانە", "ئەڵقەکە لە دەستییەتی",
    "دەستەگوڵەکە جوانە", "شیرینییەکە خۆشە", "کێکەکە گەورەیە",
    "مۆمەکە دەسووتێت", "دیارییەکەم وەرگرت", "میوانەکان هاتن",
    "ئۆتۆمبێلەکە نوێیە", "پاسەکە پڕە", "تاکسییەکە هات",
    "ماتۆڕەکە خێرایە", "پاسکیلەکە سوورە", "شەمەندەفەرەکە درێژە",
    "فڕۆکەکە لە ئاسمانە", "بەلەمەکە لە ئاوەکەیە", "تایەکە پەنچەرە",
    "بزوێنەرەکە بەهێزە", "سوکانەکە ڕەشە", "بەنزینەکە گرانە",
    "تونێلەکە درێژە", "هاتوچۆکە قەرەباڵغە", "وێستگەکە نزیکە",
    "شەپۆلەکە بەرزە", "ماسییەکە تازەیە", "ماسیگرەکە لە کەنارەکەیە",
    "تۆڕەکە گەورەیە", "قولاپەکە تیژە", "دوورگەکە بچووکە",
    "خوێکە سپییە", "مروارییەکە بەنرخە", "سەدەفەکە جوانە",
    "قرشەکە گەورەیە", "نەهەنگەکە لە دەریاکەیە", "دەلفینەکە زیرەکە",
    "کیسەڵەکە هێواشە", "قڕژاڵەکە سوورە", "ڕۆبیانەکە خۆشە",
    "نووسینگەکە لە شارەکەیە", "کۆبوونەوەکە سبەیە", "بەڕێوەبەرەکە هات",
    "فەرمانبەرەکە کار دەکات", "بەڵگەنامەکە گرنگە", "فۆڕمەکەم پڕ کردەوە",
    "واژۆکە لەسەر نامەکەیە", "چاپکەرەکە نوێیە", "فایلەکە لە کۆمپیوتەرەکەدایە",
    "ڕاپۆرتەکە تەواو بوو", "نامەکەم نارد", "کورسییەکە لە ژوورەکەیە",
    "پرۆژەکە گەورەیە", "پلانەکە ڕوونە", "بڕیارەکە دەرچوو",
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


class TestCycleC0043Bridge(unittest.TestCase):
    """Cycle C 2026-12-27 00:43: Kurmanji/Badini/Hawrami batch."""

    def test_latin_kurmanji_detection_and_rows(self):
        for text in ("Giran e", "Mezin e", "Biçûk e", "Dereng e",
                     "Pirtûkê bixwîne", "Tu li ku yî?", "Hewa sar e"):
            self.assertEqual(core.detect_language(text), "ku", text)
        self.assertEqual(core.phrase_translate(
            "Avê bide min", "ku", "ckb"), "ئاوم بدەرێ")
        self.assertEqual(core.phrase_translate(
            "Ez mijûl im", "ku", "ckb"), "سەرقاڵم")
        self.assertEqual(core.phrase_translate(
            "تۆ لە کوێیت؟", "ckb", "ku"), "Tu li ku yî?")

    def test_badini_detection_rows_and_no_mangling(self):
        for text in ("تو ل کیڤەیی؟", "زارۆک دلیزن", "هەوا سارە",
                     "بسەکینە", "سەرساخی", "تو زەوجی؟",
                     "پەرتووکێ بخوینە", "پەیامەکێ بهنێرە"):
            self.assertEqual(core.detect_language(text), "ku", text)
        self.assertEqual(core.phrase_translate(
            "بابێ من هات", "ku", "ckb"), "باوکم هات")
        for word in ("سارە", "سەرساخی", "بخوینە", "بسەکینە"):
            self.assertEqual(core.correct_sorani(word).text, word)

    def test_shared_forms_stay_sorani(self):
        # هەوا گەرمە/ڕۆژ باش are Sorani too; claiming them as ku
        # would stop Sorani users getting English.
        for text in ("هەوا گەرمە", "ڕۆژ باش", "مامۆستا هات"):
            self.assertEqual(core.detect_language(text), "ckb", text)

    def test_hawrami_new_rows(self):
        self.assertEqual(core.phrase_translate(
            "ئێشەو وەروە وارۆ", "gor", "ckb"), "ئەمشەو بەفر دەبارێت")
        self.assertEqual(core.phrase_translate(
            "براڵەم ئامان", "gor", "ckb"), "براکەم هات")
        self.assertEqual(core.detect_language("ئارۆ مەشوو"), "gor")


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


class CycleA20261226ZeroFalsePositives(unittest.TestCase):
    """06:43 batch: 122-sentence probe, 42 false positives -> 0."""

    def test_professions_and_everyday_sentences_unchanged(self):
        for text in (
                "ئەندازیارەکە لە ئۆفیسەکە کار دەکات.",
                "جووتیارەکە لە کێڵگەکە گەنم دەچێنێت.",
                "دادوەرەکە بڕیارەکەی دا.",
                "ڕۆژنامەنووسەکە هەواڵەکەی نووسی.",
                "وەرگێڕەکە دەقەکەی وەرگێڕا.",
                "پەیامەکەم بۆ هاوڕێکەم نارد.",
                "چارەسەرەکە کاریگەریی باشی هەبوو.",
                "فڕۆکەکە لە کاتی خۆیدا گەیشت.",
                "تاکسییەکەم بانگ کرد.",
                "هەڵەکانم ڕاست کردەوە.",
                "میوانەکان هاتن و چامان پێشکەش کردن.",
                "ڕەنگەکەی سوورێکی تۆخە.",
                "بووکەکە جلێکی سپیی لەبەر کردبوو.",
                "هەواکە ئەمڕۆ گەرمترە لە دوێنێ.",
                "ڕووبارەکە لە چیاکانەوە دێتە خوارەوە.",
                "ئەنجامەکەم لە تاقیکردنەوەدا باش بوو.",
                "هەتا نەیەیت دەست پێ ناکەین.",
                "دووبارە هەوڵ بدەرەوە."):
            corr = core.correct_sorani(text)
            self.assertEqual(corr.text, text, text)
            self.assertFalse(corr.meaningful, text)

    def test_true_typos_still_corrected(self):
        self.assertEqual(core.correct_sorani("سلەو جۆنی").text,
                         "سڵاو چۆنیت")
        self.assertTrue(core.correct_sorani("سلەو جۆنی").meaningful)
        self.assertEqual(core.correct_sorani("دەمەیت بچم").text,
                         "دەمەوێت بچم")


class CycleB20261226IdiomPolisher2(unittest.TestCase):
    """07:43 batch: Arabic definite forms, mangled placeholders,
    reduplication false positives, more English inflections."""

    def test_more_inflected_english_idioms(self):
        for text, needle in (
                ("She bit the bullet", "بە ئازارەکەدا چوو"),
                ("He killed two birds with one stone", "دوو ئامانجی"),
                ("The ball is in his court", "نۆرەی ئەوە"),
                ("The ball is in their court", "نۆرەی ئەوانە"),
                ("It rained cats and dogs", "بەخوڕ باری"),
                ("It costs me an arm and a leg", "زۆر گرانە"),
                ("He breaks the ice easily", "دەشکێنێت")):
            _, placeholders = core.protect_idioms(text, "en", "ckb")
            self.assertEqual(len(placeholders), 1, text)
            self.assertIn(needle, list(placeholders.values())[0], text)

    def test_arabic_definite_forms(self):
        cases = {
            "الانفراجة السياسية حدثت اليوم": ["شکانی بنبەستە سیاسییەکە"],
            "والانفراجة السياسية قريبة": ["و شکانی بنبەستە سیاسییەکە"],
            "للانفراجة السياسية أمل": ["بۆ شکانی بنبەستە سیاسییەکە"],
            "مجلس أمن اجتمع": ["ئەنجومەنی ئاسایش"],
            "حقوق إنسان مهمة": ["مافەکانی مرۆڤ"],
            # Explicit longer term (11:43 batch), not ال-swallowing.
            "حقوق الإنسانية مهمة": ["مافەکانی مرۆڤ"],
        }
        for text, expected in cases.items():
            _, placeholders = core.protect_idioms(text, "ar", "ckb")
            self.assertEqual(list(placeholders.values()), expected, text)

    def test_restore_mangled_placeholders(self):
        _, placeholders = core.protect_idioms(
            "a piece of cake", "en", "ckb")
        for mangled in ("ئەمە ⟦KT 0⟧", "ئەمە [KT0]", "ئەمە (KT0)",
                        "ئەمە KT0", "ئەمە ⟦KT٠⟧"):
            restored = core.restore_idioms(mangled, placeholders)
            self.assertEqual(restored, "ئەمە زۆر ئاسانە", mangled)
        # Model-duplicated placeholder restores once; a user-typed
        # unknown token is left exactly as written.
        self.assertEqual(
            core.restore_idioms("⟦KT0⟧ ⟦KT0⟧", placeholders),
            "زۆر ئاسانە")
        self.assertEqual(
            core.restore_idioms("⟦KT9⟧ ⟦KT0⟧", placeholders),
            "⟦KT9⟧ زۆر ئاسانە")

    def test_polisher_keeps_reduplication(self):
        for text in ("هێواش هێواش بڕۆ", "هەنگاو هەنگاو نزیک بووەوە",
                     "گەورە گەورە بوون", "ئارام ئارام قسە بکە",
                     "مانگ و مانگ دەڕوات", "هەفتە و هەفتە دێت",
                     "نرخەکە 1,000 دینارە", "کاتژمێر 12:30 دەچم"):
            self.assertEqual(core.post_edit_sorani(text), text, text)
        # Real model duplication still collapses.
        self.assertEqual(
            core.post_edit_sorani("حکومەت حکومەت دەکات"),
            "حکومەت دەکات")

    def test_polisher_latin_punctuation_and_suffixes(self):
        self.assertEqual(core.post_edit_sorani("سڵاو,چۆنیت؟"),
                         "سڵاو، چۆنیت؟")
        self.assertEqual(core.post_edit_sorani("باشم;سوپاس"),
                         "باشم؛ سوپاس")
        self.assertEqual(core.post_edit_sorani("چۆنیت?باشم"),
                         "چۆنیت؟ باشم")
        self.assertEqual(core.post_edit_sorani("ئەمە خوشە"),
                         "ئەمە خۆشە")
        self.assertEqual(core.post_edit_sorani("ماموستاکە هات"),
                         "مامۆستاکە هات")
        self.assertEqual(core.post_edit_sorani("خوشەویستی گەورەیە"),
                         "خوشەویستی گەورەیە")


class CycleC20261226HawramiKurmanji2(unittest.TestCase):
    """08:43 batch: Gorani clauses, dialect protection, Kurmanji/
    Badini detection + bridge rows."""

    def test_gorani_combined_clauses(self):
        self.assertEqual(
            core.phrase_translate("سڵام، وەشەنی؟", "gor", "ckb"),
            "سڵاو، چۆنیت")
        self.assertEqual(
            core.phrase_translate("سڵاو، چۆنیت؟", "ckb", "gor"),
            "سڵام، وەشەنی")
        # One unknown clause: honest None, no half-dictionary mix.
        self.assertIsNone(
            core.phrase_translate("سڵام، دەقێکی نەناسراو", "gor", "ckb"))

    def test_dialect_text_not_corrected_or_misdetected(self):
        for text, lang in (("تو ژ کیڤە یی؟", "ku"),
                           ("ناڤێ تە چییە؟", "ku"),
                           ("شەڤ باش", "ku"),
                           ("ئەڤە چەندە؟", "ku"),
                           ("تاتەم ئامان", "gor"),
                           ("نامێم گیڤارەن", "gor"),
                           ("ئیسە وەخت چەندەن؟", "gor"),
                           ("سڵام، وەشەنی؟", "gor")):
            self.assertEqual(core.detect_language(text), lang, text)
            corr = core.correct_sorani(text)
            self.assertEqual(corr.text, text, text)
            self.assertFalse(corr.meaningful, text)
        # Sorani lookalikes / markers stay Sorani.
        self.assertEqual(core.detect_language("یانەی هەولێر بردییەوە"),
                         "ckb")
        self.assertEqual(core.detect_language("زۆر سپاس دەکەم"), "ckb")
        self.assertEqual(core.detect_language("سڵاو چۆنیت؟"), "ckb")

    def test_kurmanji_detection_and_bridge(self):
        cases = {"Hêdî biaxive": "بە هێواشی قسە بکە",
                 "Ev çiqas e?": "ئەمە چەندە؟",
                 "Şev baş": "شەوت شاد",
                 "Roja te xweş be": "ڕۆژت خۆش بێت",
                 "Saet çend e?": "کاتژمێر چەندە؟",
                 "Tu li ku dijî?": "لە کوێ دەژیت؟",
                 "Ez Kurd im": "من کوردم",
                 "Ez fêm nakim": "تێناگەم",
                 "Spas ji bo alîkariyê": "سوپاس بۆ یارمەتییەکەت",
                 "Bibore, ez fêm nakim": "ببوورە، تێناگەم",
                 "Ez ji Hewlêrê me": "من خەڵکی Hewlêrêم"}
        for text, expected in cases.items():
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(core.phrase_translate(text, "ku", "ckb"),
                             expected, text)
        self.assertEqual(
            core.phrase_translate("where is the hospital", "en", "ku"),
            "Nexweşxane li ku ye?")
        self.assertEqual(
            core.phrase_translate("ناوت چییە؟", "ckb", "ku"),
            "Navê te çi ye?")

    def test_badini_bridge_rows(self):
        cases = {"ناڤێ تە چییە؟": "ناوت چییە؟",
                 "تو ژ کیڤە یی؟": "خەڵکی کوێیت؟",
                 "ئەز کوردەم": "من کوردم",
                 "ببورە، ئەز تێناگەهم": "ببوورە، تێناگەم",
                 "ئەز باشم، سوپاس": "باشم، سوپاس",
                 "شەڤ باش": "شەوت شاد",
                 "ئەڤە چەندە؟": "ئەمە چەندە؟"}
        for text, expected in cases.items():
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(core.phrase_translate(text, "ku", "ckb"),
                             expected, text)


class CycleB20261226IdiomPolisher3(unittest.TestCase):
    """11:43 batch: common idioms, Arabic longer terms, glued/repeated
    placeholders, digit-comma and city-name polisher fixes."""

    def test_common_english_idioms(self):
        for text, needle in (
                ("He hit the nail on the head", "خاڵە گرنگەکە"),
                ("You're pulling my leg", "گاڵتەم پێ دەکەیت"),
                ("We are back to square one", "خاڵی دەستپێک"),
                ("She is on cloud nine", "دڵخۆشیدایە"),
                ("There's an elephant in the room", "کەس باسی ناکات"),
                ("They cut corners on safety", "حسابی کوالێتی"),
                ("He is in hot water", "تووشی کێشە"),
                ("We missed the boat", "لەدەست دا"),
                ("Don't burn your bridges", "مەبڕە"),
                ("We see eye to eye", "هەمان بۆچوونن"),
                ("It is a drop in the ocean", "زۆر کەمە"),
                ("Let sleeping dogs lie", "مەجووڵێنە"),
                ("Go the extra mile", "زیاتر هەوڵ"),
                ("I can't wrap my head around it", "ناتوانم لێی تێبگەم"),
                ("A blessing in disguise", "بەختێکی شاراوە")):
            _, placeholders = core.protect_idioms(text, "en", "ckb")
            self.assertEqual(len(placeholders), 1, text)
            self.assertIn(needle, list(placeholders.values())[0], text)
        # Literal injury is not the "break a leg" idiom.
        _, placeholders = core.protect_idioms(
            "He broke a leg yesterday", "en", "ckb")
        self.assertEqual(placeholders, {})

    def test_arabic_longer_fixed_terms(self):
        _, placeholders = core.protect_idioms(
            "مجلس الأمن الدولي اجتمع", "ar", "ckb")
        self.assertEqual(list(placeholders.values()),
                         ["ئەنجومەنی ئاسایشی نێودەوڵەتی"])
        _, placeholders = core.protect_idioms(
            "حقوق الإنسانية مهمة", "ar", "ckb")
        self.assertEqual(list(placeholders.values()),
                         ["مافەکانی مرۆڤ"])

    def test_restore_glued_and_repeated_placeholders(self):
        placeholders = {"⟦KT0⟧": "نهێنییەکە ئاشکرا بکە",
                        "⟦KT1⟧": "زۆر ئاسانە"}
        self.assertEqual(
            core.restore_idioms("⟦KT0⟧ و ⟦KT0⟧", placeholders),
            "نهێنییەکە ئاشکرا بکە")
        self.assertEqual(
            core.restore_idioms("⟦KT0⟧⟦KT1⟧", placeholders),
            "نهێنییەکە ئاشکرا بکە زۆر ئاسانە")
        self.assertEqual(
            core.restore_idioms("KT0KT1", placeholders),
            "نهێنییەکە ئاشکرا بکە زۆر ئاسانە")
        # Unknown glued ids stay exactly as written.
        self.assertEqual(
            core.restore_idioms("KT8KT9", placeholders), "KT8KT9")

    def test_polisher_digits_cities_and_duplication(self):
        # Arabic-Indic digit groups keep their comma.
        self.assertEqual(core.post_edit_sorani("ئەمە ١,٠٠٠ دینارە"),
                         "ئەمە ١,٠٠٠ دینارە")
        self.assertEqual(core.post_edit_sorani("نرخەکە 1,000 دینارە"),
                         "نرخەکە 1,000 دینارە")
        # City names the model spells without ێ/ۆ/ڵ.
        self.assertEqual(
            core.post_edit_sorani("هەولير و کەرکوک و دهوک و سلیمانی"),
            "هەولێر و کەرکووک و دهۆک و سلێمانی")
        # Repeated two-word phrase collapses; emphasis stays.
        self.assertEqual(
            core.post_edit_sorani("ئەم کارە ئەم کارە باشە"),
            "ئەم کارە باشە")
        self.assertEqual(core.post_edit_sorani("ئەمە زۆر زۆر باشە"),
                         "ئەمە زۆر زۆر باشە")
        self.assertEqual(
            core.post_edit_sorani("سڵاو چۆنیت"), "سڵاو چۆنیت")
        self.assertEqual(
            core.post_edit_sorani("ئەمە باشە\n\n\nبەڵام"),
            "ئەمە باشە\n\nبەڵام")


class CycleC20261226KurmanjiBadini3(unittest.TestCase):
    """12:43 batch: everyday Kurmanji/Badini bridge + detection,
    dialect corrector protection, verified Hawrami combo."""

    def test_kurmanji_everyday_bridge(self):
        cases = {"Tu hevalê min î": "تۆ هاوڕێی منیت",
                 "Em heval in": "ئێمە هاوڕێین",
                 "Ez dixwazim herim malê": "دەمەوێت بچمەوە ماڵەوە",
                 "Ez niha têm": "ئێستا دێم",
                 "Ev çi ye?": "ئەمە چییە؟",
                 "Ez nizanim": "نازانم",
                 "Tu rast dibêjî": "ڕاست دەڵێیت",
                 "Her tişt baş e": "هەموو شتێک باشە",
                 "Em diçin dibistanê": "دەچینە قوتابخانە",
                 "Av sar e": "ئاوەکە ساردە",
                 "Çay şêrîn e": "چاکە شیرینە",
                 "Serê min diêşe": "سەرم دەئێشێت",
                 "Ez nexweş im": "نەخۆشم",
                 "Alîkarî bike": "یارمەتیم بدە",
                 "Raweste": "بوەستە",
                 "Pîroz be": "پیرۆزە",
                 "Hêdî hêdî": "هێواش هێواش"}
        for text, expected in cases.items():
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(core.phrase_translate(text, "ku", "ckb"),
                             expected, text)

    def test_badini_everyday_bridge_and_protection(self):
        cases = {"ئەز ژ تە حەز دکەم": "خۆشم دەوێیت",
                 "تو هەڤالێ منی": "تۆ هاوڕێی منیت",
                 "ئەز دخوازم بچم مال": "دەمەوێت بچمەوە ماڵەوە",
                 "تو کەنگی دێیی؟": "کەی دێیت؟",
                 "ئەز نزانم": "نازانم",
                 "تو راست دبێژی": "ڕاست دەڵێیت",
                 "ئەم دچین قوتابخانێ": "دەچینە قوتابخانە",
                 "ئاڤ سارە": "ئاوەکە ساردە",
                 "سەرێ من دئێشیت": "سەرم دەئێشێت",
                 "وەرە ڤێرێ": "وەرە ئێرە"}
        for text, expected in cases.items():
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(core.phrase_translate(text, "ku", "ckb"),
                             expected, text)
            corr = core.correct_sorani(text)
            self.assertEqual(corr.text, text, text)
            self.assertFalse(corr.meaningful, text)
        # پیرۆز بیت is ambiguous (Sorani typo of پیرۆز بێت too):
        # row exists for ku, but detection does not claim it.
        self.assertEqual(core.phrase_translate(
            "پیرۆز بیت", "ku", "ckb"), "پیرۆزە")
        # Sorani lookalikes stay Sorani.
        for text in ("من تۆم خۆش دەوێت", "سەرم دەئێشێت", "پیرۆزە",
                     "ئاوەکە ساردە", "هێواش هێواش"):
            self.assertEqual(core.detect_language(text), "ckb", text)

    def test_reverse_and_hawrami_combo(self):
        self.assertEqual(core.phrase_translate(
            "من تۆم خۆش دەوێت", "ckb", "ku"), "Ez ji te hez dikim")
        self.assertEqual(core.phrase_translate(
            "پیرۆزە", "ckb", "ku"), "Pîroz be")
        self.assertEqual(core.phrase_translate(
            "Congratulations", "en", "ku"), "Pîroz be")
        self.assertEqual(core.phrase_translate(
            "Help me", "en", "ku"), "Alîkarî bike")
        self.assertEqual(core.phrase_translate(
            "ئارۆ وەشا", "gor", "ckb"), "ئەمڕۆ خۆشە")
        self.assertEqual(core.detect_language("ئارۆ وەشا"), "gor")
        corr = core.correct_sorani("ئارۆ وەشا")
        self.assertEqual(corr.text, "ئارۆ وەشا")
        self.assertFalse(corr.meaningful)


class CycleB20261226IdiomPolisher4(unittest.TestCase):
    def test_curly_apostrophe_keeps_negation(self):
        # can’t with a phone apostrophe must match the whole idiom,
        # not just "wrap my head around it" (meaning reversed).
        protected, placeholders = core.protect_idioms(
            "I can’t wrap my head around it", "en", "ckb")
        self.assertEqual(
            core.restore_idioms(protected, placeholders),
            "I ناتوانم لێی تێبگەم")
        self.assertEqual(core.phrase_translate(
            "It’s not rocket science", "en", "ckb"),
            "ئەوەندە قورس نییە")

    def test_more_common_idioms(self):
        cases = {
            "in a nutshell": "بە کورتی",
            "out of the blue": "لەناکاو و بەبێ چاوەڕوانی",
            "hang in there": "خۆت ڕابگرە، واز مەهێنە",
            "call it a day": "بۆ ئەمڕۆ بەسە، کارەکە دەوەستێنین",
            "when pigs fly": "هەرگیز ڕوونادات",
            "up to you": "بڕیارەکە لە دەستی تۆدایە",
            "السلام عليكم": "سڵاو لە ئێوە",
            "إن شاء الله": "ئەگەر خوا بیەوێت",
            "خسته نباشید": "ماندوو نەبیت",
            "kolay gelsin": "کارەکەت ئاسان بێت",
            "geçmiş olsun": "خوا شیفات بدات",
        }
        for text, expected in cases.items():
            src = core.detect_language(text)
            self.assertEqual(
                core.phrase_translate(text, src, "ckb"), expected, text)
        protected, placeholders = core.protect_idioms(
            "He got out of hand yesterday", "en", "ckb")
        self.assertIn("لە کۆنترۆڵ دەرچوو",
                      core.restore_idioms(protected, placeholders))
        # A whole message that is a known idiom detects as its
        # language (in a nutshell was Italian, kolay gelsin English).
        self.assertEqual(core.detect_language("in a nutshell"), "en")
        self.assertEqual(core.detect_language("kolay gelsin"), "tr")
        self.assertEqual(core.detect_language("سوپاس"), "ckb")
        # Arabic ك proclitic no longer blocks the longest match.
        protected, placeholders = core.protect_idioms(
            "كمجلس الأمن", "ar", "ckb")
        self.assertEqual(core.restore_idioms(protected, placeholders),
                         "وەک ئەنجومەنی ئاسایش")

    def test_polisher_punctuation_bugs(self):
        self.assertEqual(core.post_edit_sorani("باشە،، زۆر باشە"),
                         "باشە، زۆر باشە")
        self.assertEqual(core.post_edit_sorani("وتی:سڵاو"), "وتی: سڵاو")
        self.assertEqual(core.post_edit_sorani("کاتژمێر ١٢:٣٠ یە"),
                         "کاتژمێر ١٢:٣٠ یە")
        self.assertEqual(core.post_edit_sorani("سڵاو , چۆنیت ?"),
                         "سڵاو، چۆنیت؟")
        self.assertEqual(core.post_edit_sorani("« سڵاو »"), "«سڵاو»")
        self.assertEqual(core.post_edit_sorani("( سڵاو )"), "(سڵاو)")
        self.assertEqual(
            core.post_edit_sorani("ئەم کارە گەورەیە ئەم کارە گەورەیە"),
            "ئەم کارە گەورەیە")
        self.assertEqual(core.post_edit_sorani("بەخێر بێیتەوە"),
                         "بەخێربێیتەوە")

    def test_polisher_suffix_chains_and_residue(self):
        self.assertEqual(core.post_edit_sorani("ماموستایان هاتن"),
                         "مامۆستایان هاتن")
        self.assertEqual(core.post_edit_sorani("ماموستاکانمان هاتن"),
                         "مامۆستاکانمان هاتن")
        self.assertEqual(core.post_edit_sorani("لە هەولیردا دەژیم"),
                         "لە هەولێردا دەژیم")
        self.assertEqual(core.post_edit_sorani("لە هەولێردا دەژیم"),
                         "لە هەولێردا دەژیم")
        self.assertEqual(core.post_edit_sorani("بچوکترە"), "بچووکترە")
        # خوش inside خوشەویستی is not the standalone word خوش.
        self.assertEqual(core.post_edit_sorani("خوشەویستی گەورەیە"),
                         "خوشەویستی گەورەیە")
        self.assertEqual(core.post_edit_sorani("أنا باشم"), "من باشم")
        self.assertEqual(core.post_edit_sorani("لكن ئەو نەهات"),
                         "بەڵام ئەو نەهات")
        self.assertEqual(core.post_edit_sorani("جداً باشە"), "زۆر باشە")
        self.assertEqual(core.post_edit_sorani("شكرا لك"), "سوپاست دەکەم")
        self.assertEqual(core.post_edit_sorani("می‌خواهم بچم"),
                         "دەمەوێت بچم")

class TestCycleC1643(unittest.TestCase):
    def test_kurmanji_everyday_bridge(self):
        cases = [
            ("Karê te çi ye?", "کارەکەت چییە؟"),
            ("Ez mamoste me", "من مامۆستام"),
            ("Ev bi çendê ye?", "ئەمە بە چەندە؟"),
            ("Erzan e", "هەرزانە"),
            ("Derî veke", "دەرگاکە بکەرەوە"),
            ("Elektrîk tune ye", "کارەبا نییە"),
            ("Baran dibare", "باران دەبارێت"),
            ("Roj baş", "ڕۆژ باش"),
            ("Serkeftin", "سەرکەوتوو بیت"),
            ("Destên te sax bin", "دەستت خۆش بێت"),
        ]
        for text, expected in cases:
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(
                core.phrase_translate(text, "ku", "ckb"), expected, text)

    def test_badini_not_mangled_as_sorani(self):
        cases = [
            ("کارێ تە چییە؟", "کارەکەت چییە؟"),
            ("ئەرزانە", "هەرزانە"),
            ("سەعەت چەندە؟", "کاتژمێر چەندە؟"),
            ("هێدی باخڤە", "بە هێواشی قسە بکە"),
            ("کارەب نینە", "کارەبا نییە"),
            ("باران دباریت", "باران دەبارێت"),
            ("سەرکەفتن", "سەرکەوتوو بیت"),
            ("خودێ تە بپارێزیت", "خوا بتپارێزێت"),
            ("دەستێن تە ساخ بن", "دەستت خۆش بێت"),
            ("ئەز برسیمە", "من برسیمە"),
        ]
        for text, expected in cases:
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(
                core.phrase_translate(text, "ku", "ckb"), expected, text)

    def test_hawrami_and_reverse(self):
        self.assertEqual(core.detect_language("ئیسە وەخت چەندەن؟"), "gor")
        self.assertEqual(
            core.phrase_translate("ئیسە وەخت چەندەن؟", "gor", "ckb"),
            "ئێستا کات چەندە؟")
        self.assertEqual(
            core.phrase_translate("تاتەم ئامان", "gor", "ckb"),
            "باوکم هات")
        self.assertEqual(
            core.phrase_translate("کارەبا نییە", "ckb", "ku"),
            "Elektrîk tune ye")
        self.assertEqual(
            core.phrase_translate("ڕۆژ باش", "ckb", "ku"), "Roj baş")
        # Correct Sorani stays Sorani and unchanged.
        self.assertEqual(core.detect_language("من برسییمە"), "ckb")
        self.assertEqual(core.correct_sorani("من برسییمە").text,
                         "من برسییمە")
        self.assertEqual(core.detect_language("باران دەبارێت"), "ckb")

    def test_cycleB_1943_idioms_and_polisher(self):
        cases = [
            ("in the same boat", "en", "لە هەمان دۆخی سەختداین"),
            ("long story short", "en", "بە کورتی"),
            ("dead end", "en", "بنبەست"),
            ("easier said than done", "en",
             "وتنەکەی ئاسانە بەڵام کردنی سەختە"),
            ("ما شاء الله", "ar", "ماشاڵڵا"),
            ("رمضان كريم", "ar", "ڕەمەزانتان پیرۆز بێت"),
            ("الله أكبر", "ar", "خوا گەورەترینە"),
            ("خدا حافظ", "fa", "خواحافیز"),
            ("دلم برات تنگ شده", "fa", "بیرت دەکەم"),
            ("hayırlı olsun", "tr", "پیرۆز بێت و بە خێر بێت"),
            ("çok şükür", "tr", "زۆر سوپاس بۆ خوا"),
        ]
        for text, src, expected in cases:
            self.assertEqual(
                core.phrase_translate(text, src, "ckb"), expected, text)
        # Inflected forms protect inside a sentence, longest first.
        protected, ph = core.protect_idioms(
            "They tied the knot yesterday", "en", "ckb")
        self.assertEqual(list(ph.values()), ["هاوسەرگیری کرد"])
        protected, ph = core.protect_idioms(
            "She is feeling blue today", "en", "ckb")
        self.assertEqual(list(ph.values()), ["دڵتەنگە و خەمبارە"])
        # Glued placeholders with inner spaces do not glue meanings.
        self.assertEqual(
            core.restore_idioms("⟦KT 0⟧⟦KT 1⟧",
                                {"⟦KT0⟧": "یەک", "⟦KT1⟧": "دوو"}),
            "یەک دوو")
        # Emphatic reduplication and punctuation artefacts.
        self.assertEqual(core.post_edit_sorani("تکایە تکایە وەرە"),
                         "تکایە تکایە وەرە")
        self.assertEqual(core.post_edit_sorani("ئێستا ئێستا دێم"),
                         "ئێستا ئێستا دێم")
        self.assertEqual(core.post_edit_sorani("ئەمە زۆر باشە.."),
                         "ئەمە زۆر باشە.")
        self.assertEqual(core.post_edit_sorani("ئەمە زۆر باشە... بەڵێ"),
                         "ئەمە زۆر باشە… بەڵێ")

class TestCycleC2043(unittest.TestCase):
    def test_kurmanji_family_food_health(self):
        cases = [
            ("Ez diçim malê", "دەچمە ماڵەوە"),
            ("Bavê min li malê ye", "باوکم لە ماڵەوەیە"),
            ("Dayika min nexweş e", "دایکم نەخۆشە"),
            ("Ez nan dixwim", "من نان دەخۆم"),
            ("Nan heye?", "نان هەیە؟"),
            ("Dermanê min tune ye", "دەرمانم نییە"),
            ("Rêya bazarê li ku ye?", "ڕێگای بازاڕ لە کوێیە؟"),
            ("Bajar dûr e?", "شارەکە دوورە؟"),
            ("Li vir bisekine", "لێرە بوەستە"),
            ("Dema min tune ye", "کاتم نییە"),
            ("Em dest pê bikin", "با دەست پێ بکەین"),
        ]
        for text, expected in cases:
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(
                core.phrase_translate(text, "ku", "ckb"), expected, text)

    def test_badini_not_mangled_as_sorani(self):
        cases = [
            ("بابێ من ل مالێیە", "باوکم لە ماڵەوەیە"),
            ("دایکا من نەخۆشە", "دایکم نەخۆشە"),
            ("خویشکا من چوو", "خوشکەکەم چوو"),
            ("زارۆک ل کیڤەنە؟", "منداڵەکان لە کوێن؟"),
            ("ڕێکا بازاڕێ ل کیڤەیە؟", "ڕێگای بازاڕ لە کوێیە؟"),
            ("باژاڕ دویرە؟", "شارەکە دوورە؟"),
            ("ئەز حەز ژ تە دکەم", "خۆشم دەوێیت"),
            ("تو باشی؟", "تۆ باشیت؟"),
            ("کارێ من خلاس بوو", "کارەکەم تەواو بوو"),
        ]
        for text, expected in cases:
            self.assertEqual(core.detect_language(text), "ku", text)
            self.assertEqual(
                core.phrase_translate(text, "ku", "ckb"), expected, text)

    def test_hawrami_and_reverse(self):
        self.assertEqual(core.detect_language("ئەدام ئامان"), "gor")
        self.assertEqual(
            core.phrase_translate("ئەدام ئامان", "gor", "ckb"),
            "دایکم هات")
        self.assertEqual(core.detect_language("ئێشەو هەوا سەردەن"), "gor")
        self.assertEqual(
            core.phrase_translate("فرە گەرمەن", "gor", "ckb"),
            "زۆر گەرمە")
        self.assertEqual(
            core.phrase_translate("دایکم هات", "ckb", "gor"),
            "ئەدام ئامان")
        self.assertEqual(
            core.phrase_translate("من لە ماڵەوەم", "ckb", "ku"),
            "Ez li malê me")
        self.assertEqual(
            core.phrase_translate("I am ill", "en", "ku"),
            "Ez nexweş im")
        # Correct Sorani stays Sorani and unchanged.
        self.assertEqual(core.detect_language("نان هەیە؟"), "ckb")
        self.assertEqual(core.detect_language("باوکم لە ماڵەوەیە"), "ckb")
        self.assertEqual(
            core.correct_sorani("باوکم لە ماڵەوەیە").text,
            "باوکم لە ماڵەوەیە")


class CycleB20261226IdiomPolisher5(unittest.TestCase):
    """23:43 cycle B: ckb->en blessings, ar embedded fixed phrases,
    en possessive variants, polisher stray punctuation, restore glue."""

    def test_ckb_en_blessings_embedded(self):
        _, ph = core.protect_idioms(
            "سڵاو، دەستت خۆش بێت بۆ یارمەتییەکەت", "ckb", "en")
        self.assertIn("well done", ph.values())
        _, ph = core.protect_idioms("ئەمڕۆ دڵم تەنگ بووە بۆت زۆر",
                                    "ckb", "en")
        self.assertIn("I miss you", ph.values())
        self.assertEqual(core.phrase_translate("چاوت ڕوون", "ckb", "en"),
                         "Congratulations, what good news")
        self.assertEqual(core.phrase_translate("گرنگ نییە", "ckb", "en"),
                         "It doesn't matter")

    def test_ar_embedded_fixed(self):
        for text, meaning in [
                ("بالسلامة يا صديقي", "بە سەلامەتی"),
                ("لله الحمد", "سوپاس بۆ خوا"),
                ("بالهناء والشفاء يا أخي", "نۆشت بێت، بە تەندروستی")]:
            _, ph = core.protect_idioms(text, "ar", "ckb")
            self.assertIn(meaning, ph.values(), text)

    def test_en_possessive_variants(self):
        for text, meaning in [
                ("He lost his cool", "تووڕە بوو"),
                ("Keep your cool", "ئارام بە"),
                ("I changed my mind", "بڕیارەکەم گۆڕی"),
                ("Make up your mind", "بڕیار بدە"),
                ("It slipped my mind", "لەبیرم چوو"),
                ("Cross your fingers", "بە هیوای سەرکەوتن"),
                ("Hold your horses", "چاوەڕێ بکە، پەلە مەکە"),
                ("Don't hold your breath", "زۆر چاوەڕێ مەکە")]:
            _, ph = core.protect_idioms(text, "en", "ckb")
            self.assertIn(meaning, ph.values(), text)
        # Literal injury stays literal: no idiom row may claim it.
        _, ph = core.protect_idioms("She broke her leg", "en", "ckb")
        self.assertEqual(ph, {})

    def test_polisher_stray_punctuation(self):
        self.assertEqual(core.post_edit_sorani("،باشە"), "باشە")
        self.assertEqual(core.post_edit_sorani(".باشە"), "باشە")
        self.assertEqual(core.post_edit_sorani("باشە،"), "باشە")
        self.assertEqual(core.post_edit_sorani("باشە..باشە"), "باشە. باشە")
        # Numbers / times untouched.
        self.assertEqual(core.post_edit_sorani("کاتژمێر ١٢:٣٠ یە"),
                         "کاتژمێر ١٢:٣٠ یە")

    def test_restore_glued_placeholder(self):
        ph = {"⟦KT0⟧": "دەستت خۆش"}
        self.assertEqual(core.restore_idioms("⟦KT0⟧بێت", ph),
                         "دەستت خۆش بێت")
        self.assertEqual(core.restore_idioms("بێت⟦KT0⟧", ph),
                         "بێت دەستت خۆش")
        self.assertEqual(core.restore_idioms("⟦KT0⟧.", ph), "دەستت خۆش.")

    def test_cycleB_0343_idioms(self):
        for text, meaning in [
                ("so far so good", "تا ئێستا هەموو شتێک باشە"),
                ("I am all ears", "بە تەواوی گوێ دەگرم"),
                ("keep your chin up", "سەرت بەرز ڕابگرە و بێهیوا مەبە"),
                ("It is raining cats and dogs",
                 "بارانێکی بەخوڕ دەبارێت")]:
            _, ph = core.protect_idioms(text, "en", "ckb")
            self.assertIn(meaning, ph.values(), text)
        # Embedded ar/tr/fa phrases survive inside a sentence.
        _, ph = core.protect_idioms("قال صباح الخير للجميع", "ar", "ckb")
        self.assertIn("بەیانی باش", ph.values())
        _, ph = core.protect_idioms("iyi geceler arkadaşım", "tr", "ckb")
        self.assertIn("شەوباش", ph.values())
        # Sorani proverb -> English.
        _, ph = core.protect_idioms("کات زێڕە", "ckb", "en")
        self.assertIn("Time is gold", ph.values())

    def test_polisher_tab(self):
        self.assertEqual(core.post_edit_sorani("سڵاو\tچۆنیت"),
                         "سڵاو چۆنیت")
        # Newlines (paragraphs) stay.
        self.assertEqual(core.post_edit_sorani("سڵاو\nچۆنیت"),
                         "سڵاو\nچۆنیت")
