# وەرگێڕی کوردی — Kurdish Translate

Sorani Kurdish translator: Telegram bot + website, 41 languages/dialects
(including Gorani/Hawrami), authentic natural Kurdish with spelling
correction («مەبەستت ئەوە بوو؟»).

- **Website (public):** https://aramtayar7-dev.github.io/kurdish-translate/
  — static GitHub Pages build in `docs/index.html` (embedded phrase
  dictionary + correction + Gorani, free MyMemory fallback for other text).
  Rebuild with `python3 build_static.py`.
- **Bot:** [@givara_channel_bot](https://t.me/givara_channel_bot) — send any
  text; Kurdish is translated to English, anything else to Sorani Kurdish.
  `/lang` picks from 41 languages/dialects, including Gorani (هەورامی).
- **Website (local, full engine):** Sorani RTL, mobile-first
  (`website/index.html` + `website/server.py`, local API on port 8765).

## How it works
- Local offline NLLB-200 distilled 600M (CTranslate2 int8) — model files are
  not in this repo; download separately into `bot/model/`.
- `bot/kurdish_core.py`: Sorani spelling correction (common-error dictionary
  + weighted edit distance over a 9,514-word lexicon), 300-phrase dictionary
  (ckb/en/ar/fa/tr), 84 Gorani/Hawrami phrases (phrase layer only — NLLB has
  no Gorani), naturalness post-editing, language detection.
- `GEMINI_CHECK.md`: new word lists queued for Gemini Pro verification.
- Free, no payment card. Bot token is never stored in code.

## Run
```bash
cd bot && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh            # Telegram bot
cd ../website && ./run.sh   # http://127.0.0.1:8765/
```
