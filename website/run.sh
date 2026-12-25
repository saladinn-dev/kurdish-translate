#!/usr/bin/env bash
# Start Kurdish Translate website (reuses the bot's venv + NLLB model).
cd "$(dirname "$0")"
exec "$HOME/workspace/givara-translator-bot/.venv/bin/python" server.py
