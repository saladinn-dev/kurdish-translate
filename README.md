# وەرگێڕی کوردی — Kurdish Translate

Sorani Kurdish translator: Telegram bot + website, 40 languages, authentic
natural Kurdish with spelling correction («مەبەستت ئەوە بوو؟»).

- **Bot:** [@givara_channel_bot](https://t.me/givara_channel_bot) — send any
  text; Kurdish is translated to English, anything else to Sorani Kurdish.
  `/lang` picks from 40 languages.
- **Website:** Sorani RTL, mobile-first (`website/index.html` +
  `website/server.py`, local API on port 8765).

## How it works
- Local offline NLLB-200 distilled 600M (CTranslate2 int8) — model files are
  not in this repo; download separately into `bot/model/`.
- `bot/kurdish_core.py`: Sorani spelling correction (common-error dictionary
  + weighted edit distance over a 9,514-word lexicon), 146-phrase dictionary
  (ckb/en/ar/fa/tr), naturalness post-editing, language detection.
- Free, no payment card. Bot token is never stored in code.

## Run
```bash
cd bot && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh            # Telegram bot
cd ../website && ./run.sh   # http://127.0.0.1:8765/
```
