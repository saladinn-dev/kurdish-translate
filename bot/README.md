# بۆتی وەرگێڕان — Givara Translator Bot (@Kurdishtranslatebot)

## بە کوردی

بۆتێکی وەرگێڕانی Telegramە. خەڵک ڕاستەوخۆ نامەی بۆ دەنێرن و وەڵامەکە
وەرگێڕانەکەیە:

- دەقی ئینگلیزی بنێرە ← وەڵامەکە بە **کوردی سۆرانی** دەبێت
- دەقی کوردی بنێرە ← وەڵامەکە بە **ئینگلیزی** دەبێت
- هەر زمانێکی تر (عەرەبی، فارسی، تورکی...) ← بە کوردی وەڵام دەداتەوە

40 زمانی هەیە. فەرمانەکان:

- `/start` — دەستپێکردن و ڕوونکردنەوە
- `/lang` — هەڵبژاردنی زمانی وەرگێڕان بە دوگمە (40 زمان)
- `/auto` — گەڕانەوە بۆ شێوەی ئاسایی
- `/to ar سڵاو` — وەرگێڕانی ڕاستەوخۆ بۆ زمانێکی دیاریکراو
- `/help` — یارمەتی

وەرگێڕانەکە لەسەر ئامێرەکە خۆی دەکرێت بە مۆدێلی **NLLB-200** (بێ ئینتەرنێت،
بێ پارە، بێ کلیلی API). تەنها نامەی تایبەت (private) وەردەگرێت؛ پۆستی کەناڵ
و گرووپ پشتگوێ دەخات.

### چۆن کار پێ بکەم؟

```bash
cd ~/workspace/givara-translator-bot
.venv/bin/python bot.py            # کارپێکردنی بۆتەکە
.venv/bin/python bot.py --selftest # تاقیکردنەوەی وەرگێڕان
.venv/bin/python bot.py --setup    # دانانی فەرمان و وەسفی بۆتەکە
```

بۆ کارکردنی بەردەوام (24/7) فایلی `givara-translator-bot.service` هەیە
(ڕەشنووسە، هێشتا چالاک نەکراوە).

---

## English

Telegram translation bot for **@Kurdishtranslatebot**. Users DM it text; it
auto-detects the language and replies with the translation. Default:
Kurdish Sorani → English, anything else → Kurdish Sorani. `/lang` opens an
inline keyboard to pick a target language among 40 languages; `/auto`
resets; `/to <code> <text>` forces a target; `/start` and `/help` explain
usage in Sorani.

### Architecture

- `bot.py` — single-file bot, stdlib + `ctranslate2` + `sentencepiece`
  (venv in `.venv/`).
- **Engine:** local offline **NLLB-200 distilled 600M**, CTranslate2 int8
  (`model/`, ~630 MB, from
  `JustFrederik/nllb-200-distilled-600M-ct2-int8` on Hugging Face; original
  model by Meta AI, CC-BY-NC 4.0 — non-commercial use). Supports Sorani
  (`ckb_Arab`) and all 40 languages below. Free web endpoints (Google
  `translate_a`, MyMemory) are only a fallback if the local model cannot
  load; they are rate-limited from this IP (HTTP 429 seen).
- **Token:** never handled directly. The bot calls the Bot API through
  Muse's `dynamic_credentials` surrogate for the `custom.telegram`
  connector, same as the channel-admin helper.
- **Polling:** long-polling `getUpdates` (25 s), private chats only —
  channel posts and group messages are ignored, so the bot's channel-admin
  role is unaffected. Update offset + per-user target language persist in
  `state.json`.
- **Safety/limits:** 20 messages/minute/user, 12 000-char input cap,
  sentence chunking for translation, 4 096-char output chunking, Sorani
  error messages, typing indicator.
- **Detection:** script + lexicon heuristics (Sorani-specific letters
  ڕ ڵ ێ ە ۆ ڤ and Sorani word list vs Persian/Arabic/Urdu/Pashto; Latin
  stopword scoring + diacritic hints). 15/15 on the built-in sanity set.

### Measured performance (this VM)

- Model load: ~7 s. Peak RSS: ~735 MB.
- Translation: ~0.6 s short sentence, ~1.7 s long sentence (4 vCPU).
- Samples: `Hello, how are you today?` → `سڵاو، ئەمڕۆ چۆنە؟`;
  `سڵاو، چۆنیت؟ ئەمڕۆ ڕۆژێکی خۆشە.` → `Hello, how are you? Today is a nice day.`

### 40 languages

`ckb` Sorani Kurdish, `en` English, `ar` Arabic, `fa` Persian, `tr`
Turkish, `ku` Kurmanji Kurdish, `ur` Urdu, `ps` Pashto, `az` Azerbaijani,
`ru` Russian, `de` German, `fr` French, `es` Spanish, `it` Italian, `pt`
Portuguese, `nl` Dutch, `sv` Swedish, `da` Danish, `no` Norwegian, `fi`
Finnish, `pl` Polish, `uk` Ukrainian, `cs` Czech, `el` Greek, `he` Hebrew,
`hi` Hindi, `bn` Bengali, `ta` Tamil, `te` Telugu, `zh` Chinese, `ja`
Japanese, `ko` Korean, `id` Indonesian, `ms` Malay, `th` Thai, `vi`
Vietnamese, `tl` Tagalog, `sw` Swahili, `am` Amharic, `hy` Armenian.
(NLLB code mapping is in `LANGUAGES` in `bot.py`.)

### Running 24/7

`givara-translator-bot.service` is a systemd unit **draft** (not enabled).
On this VM: copy to `/etc/systemd/system/`, `systemctl daemon-reload`,
`systemctl enable --now givara-translator-bot`. Caveat: the bot depends on
Muse's credential surrogate, so it only works while this Muse VM and its
connector are alive; if the VM is replaced, the service and model must be
restored from this workspace folder. Memory: ~735 MB RSS — the VM has
7.8 GiB total and was tight (~0.9 GiB available) when tested, so watch for
memory pressure if other heavy work runs alongside.
