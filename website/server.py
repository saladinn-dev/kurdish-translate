#!/usr/bin/env python3
"""Kurdish Translate (وەرگێڕی کوردی) — web front end for @Kurdishtranslatebot.

Small stdlib-only HTTP server. Translation reuses the Telegram bot's local
NLLB-200 engine by importing ~/workspace/givara-translator-bot/bot.py
(LANGUAGES, detect_language, translate_text). No tokens or secrets here:
the bot module only touches Telegram credentials inside tg_call(), which
this server never calls.

Correction hook: if kurdish_core.py exists next to bot.py (parallel
refactor), its correction function is used; otherwise a minimal hook
based on the bot's own Sorani spelling fixes is used.

Run with the bot's venv python so ctranslate2/sentencepiece are available:
  ~/workspace/givara-translator-bot/.venv/bin/python server.py
Port: $PORT or 8765, bound to 127.0.0.1.
"""

import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BOT_DIR = os.path.expanduser("~/workspace/givara-translator-bot")
sys.path.insert(0, BOT_DIR)

import bot  # noqa: E402  (givara-translator-bot/bot.py)

LANGUAGES = bot.LANGUAGES
MAX_CHARS = 5000

# ---------------------------------------------------------------------------
# Correction hook (kurdish_core.py if present, else bot's Sorani fixes)
# ---------------------------------------------------------------------------
_kurdish_core = None
try:
    import kurdish_core as _kurdish_core  # noqa: F401
    print("[correction] kurdish_core.py found, using it", flush=True)
except Exception:
    print("[correction] no kurdish_core.py yet, using minimal hook", flush=True)


def _core_correction(text, src):
    """Ask kurdish_core for a correction; return corrected str or None."""
    if _kurdish_core is None:
        return None
    # kurdish_core.correct_sorani(text) -> Correction(text, changed, meaningful)
    correct_sorani = getattr(_kurdish_core, "correct_sorani", None)
    if callable(correct_sorani):
        try:
            result = correct_sorani(text)
        except Exception:
            result = None
        corrected = getattr(result, "text", None)
        meaningful = getattr(result, "meaningful", None)
        if isinstance(corrected, str) and corrected.strip():
            # Ignore punctuation-only differences (e.g. a dropped ؟).
            import re as _re
            if _re.findall(r"[^\W_]+", corrected) == _re.findall(r"[^\W_]+", text):
                return None
            if meaningful is False:
                return None
            return corrected.strip()
        return None
    for name in ("suggest_correction", "correct_text", "correction",
                 "fix_text"):
        fn = getattr(_kurdish_core, name, None)
        if not callable(fn):
            continue
        try:
            result = fn(text, src)
        except TypeError:
            try:
                result = fn(text)
            except Exception:
                return None
        except Exception:
            return None
        if isinstance(result, dict):
            result = (result.get("correction") or result.get("corrected")
                      or result.get("suggestion") or result.get("text"))
        elif isinstance(result, (tuple, list)) and result:
            result = result[0]
        if isinstance(result, str) and result.strip() and result.strip() != text.strip():
            return result.strip()
        return None
    return None


def suggest_correction(text, src):
    """Return a corrected version of text if it looks misspelled, else None."""
    corrected = _core_correction(text, src)
    if corrected:
        return corrected
    # Minimal hook: the bot's known Sorani spelling fixes.
    if src == "ckb":
        fixed = text
        for wrong, right in getattr(bot, "_SORANI_FIXES", {}).items():
            if wrong != right:
                fixed = fixed.replace(wrong, right)
        if fixed != text:
            return fixed
    return None


# ---------------------------------------------------------------------------
# Translation
# ---------------------------------------------------------------------------
_translate_lock = threading.Lock()  # serializes model use + first load


def translate(text, source=None, target=None):
    """Return dict for the API: translation, detected, source, target, correction?"""
    with _translate_lock:
        return _translate_locked(text, source, target)


def _translate_locked(text, source=None, target=None):
    detected = bot.detect_language(text)
    src = source if source in LANGUAGES else detected
    if target in LANGUAGES:
        tgt = target
    else:  # bot default: Sorani -> English, anything else -> Sorani
        tgt = "en" if src == "ckb" else "ckb"
    if tgt == src:
        tgt = "en" if src == "ckb" else "ckb"

    correction = suggest_correction(text, src) if src == "ckb" else None
    to_translate = correction or text
    result = None
    # Common-expression dictionary from kurdish_core overrides the model.
    phrase_fn = getattr(_kurdish_core, "phrase_translate", None) \
        if _kurdish_core is not None else None
    if callable(phrase_fn):
        try:
            phrase = phrase_fn(to_translate, src, tgt)
            if isinstance(phrase, str) and phrase.strip():
                result = phrase.strip()
        except Exception:
            result = None
    if result is None:
        result = bot.translate_text(to_translate, src, tgt)
    if tgt == "ckb" and _kurdish_core is not None:
        post_edit = getattr(_kurdish_core, "post_edit_sorani", None)
        if callable(post_edit):
            try:
                edited = post_edit(result)
                if isinstance(edited, str) and edited.strip():
                    result = edited.strip()
            except Exception:
                pass

    payload = {
        "translation": result,
        "detected": detected,
        "detected_name": LANGUAGES[detected][0],
        "source": src,
        "source_name": LANGUAGES[src][0],
        "target": tgt,
        "target_name": LANGUAGES[tgt][0],
    }
    if correction:
        payload["correction"] = correction
    return payload


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "KurdishTranslate/1.0"

    def log_message(self, fmt, *args):
        print(f"[http] {self.address_string()} {fmt % args}", flush=True)

    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            try:
                with open(os.path.join(BASE_DIR, "index.html"), "rb") as fh:
                    self._send(200, fh.read(), "text/html; charset=utf-8")
            except OSError:
                self._send_json(500, {"error": "index.html نەدۆزرایەوە"})
        elif path == "/api/languages":
            self._send_json(200, {
                "languages": [
                    {"code": code, "name": names[0], "english": names[1]}
                    for code, names in LANGUAGES.items()
                ]
            })
        elif path == "/api/health":
            engine = bot._engine
            self._send_json(200, {
                "ok": True,
                "engine": getattr(engine, "name", None) if engine else "loading-or-fallback",
                "languages": len(LANGUAGES),
                "kurdish_core": _kurdish_core is not None,
            })
        elif path in ("/logo.jpg", "/favicon.ico"):
            try:
                with open(os.path.join(BASE_DIR, "logo.jpg"), "rb") as fh:
                    self._send(200, fh.read(), "image/jpeg")
            except OSError:
                self._send(204, b"", "image/x-icon")
        else:
            self._send_json(404, {"error": "نەدۆزرایەوە"})

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/translate":
            self._send_json(404, {"error": "نەدۆزرایەوە"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > 200_000:
            self._send_json(400, {"error": "داواکارییەکە دروست نییە"})
            return
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._send_json(400, {"error": "داواکارییەکە دروست نییە"})
            return

        text = (body.get("text") or "").strip()
        source = body.get("source") or None
        target = body.get("target") or None
        if source == "auto":
            source = None
        if not text:
            self._send_json(400, {"error": "تکایە دەقێک بنووسە بۆ وەرگێڕان"})
            return
        if len(text) > MAX_CHARS:
            self._send_json(400, {
                "error": f"دەقەکە زۆر درێژە؛ زۆرترین {MAX_CHARS} پیت دەبێت"
            })
            return
        if source is not None and source not in LANGUAGES:
            self._send_json(400, {"error": "زمانی سەرچاوە نەناسراوە"})
            return
        if target is not None and target not in LANGUAGES:
            self._send_json(400, {"error": "زمانی ئامانج نەناسراوە"})
            return
        try:
            self._send_json(200, translate(text, source, target))
        except Exception as exc:  # noqa: BLE001
            print(f"[translate] failed: {exc}", flush=True)
            self._send_json(502, {
                "error": "ببورە، ئێستا نەتوانم وەربگێڕم. دوای کەمێک دووبارە هەوڵ بدەرەوە."
            })


def main():
    port = int(os.environ.get("PORT", "8765"))
    # Warm the local NLLB model in the background so the first request is fast.
    def _warm():
        with _translate_lock:
            bot.get_engine()
    threading.Thread(target=_warm, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"[server] Kurdish Translate on http://127.0.0.1:{port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
