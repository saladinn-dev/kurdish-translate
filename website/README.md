# وەرگێڕی کوردی — Kurdish Translate

Website front end for the Telegram translator bot
[@givara_channel_bot](https://t.me/givara_channel_bot). Same branding, same
40 languages, same local NLLB-200 engine as the bot
(`~/workspace/givara-translator-bot/`).

## Files
- `index.html` — Sorani RTL (dir=rtl, lang=ckb), mobile-first, Vazirmatn.
- `server.py` — stdlib-only Python HTTP server. Imports `bot.py` from the
  bot folder for `LANGUAGES`, `detect_language`, `translate_text` (local
  NLLB int8 model). If `kurdish_core.py` exists next to `bot.py`, its
  correction function is used; otherwise a minimal Sorani-spelling hook.
- `run.sh` — starts the server with the bot's venv python.

## Run / restart
```bash
cd ~/workspace/kurdish-translate
./run.sh            # http://127.0.0.1:8765/  (PORT env to change)
```
Restart: stop the running process (Ctrl+C, or `pkill -f kurdish-translate/server.py`)
and run `./run.sh` again.

## API
- `GET /` — the page
- `GET /api/languages` — the 40 languages (code, Sorani name, English name)
- `GET /api/health` — engine status
- `POST /api/translate` — `{"text": "...", "source": "auto|en|...", "target": "ckb"}`
  → `{"translation", "detected", "detected_name", "source", "target", "correction"?}`
  Source/target optional: defaults match the bot (Sorani→English,
  anything else→Sorani). `correction` appears when the input looks
  misspelled (e.g. «سلاو جۆنئ» → «سڵاو چۆنیت»).

Free only, no tokens/secrets in this folder.
