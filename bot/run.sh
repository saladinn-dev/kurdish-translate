#!/bin/bash
cd /home/hatch/workspace/givara-translator-bot
while true; do
  echo "[$(date -Is)] starting bot" >> bot.log
  .venv/bin/python bot.py >> bot.log 2>&1
  echo "[$(date -Is)] bot exited, restart in 10s" >> bot.log
  sleep 10
done
