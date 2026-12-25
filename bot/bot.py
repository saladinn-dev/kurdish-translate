#!/usr/bin/env python3
"""Givara Translator Bot (@givara_channel_bot) — Telegram translation bot.

People message the bot privately; it auto-detects the language and replies
with a translation. Default: Kurdish Sorani -> English, anything else ->
Kurdish Sorani. /lang lets the user pick a target language (41 languages incl. Gorani/Hawrami).

Translation engine: local offline NLLB-200 distilled 600M (CTranslate2 int8)
in ./model, with free web endpoints (Google translate_a, MyMemory) only as
fallback if the local model cannot load. No API key, no payment.

The Telegram bot token is never handled directly: dynamic_credentials
supplies a surrogate that Muse exchanges for the stored credential on
requests to api.telegram.org (same mechanism as the custom.telegram helper).

Usage:
  bot.py              run the bot (long polling, private chats only)
  bot.py --selftest   translate sample sentences and print timings
  bot.py --setup      set bot commands + descriptions via the Bot API
  bot.py --peek       print pending updates count (does not consume them)
"""

import argparse
import collections
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "model")
STATE_FILE = os.path.join(BASE_DIR, "state.json")

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import (  # noqa: E402
    dynamic_credential_entry,
    ensure_allowed_url,
    read_json_response,
)

# ---------------------------------------------------------------------------
# Shared language core (languages, detection, Sorani spelling correction,
# phrase dictionary, post-editing) — also reusable by a website.
# ---------------------------------------------------------------------------
sys.path.insert(0, BASE_DIR)
from kurdish_core import (  # noqa: E402
    LANGUAGES,
    correct_sorani,
    detect_language,
    did_you_mean_line,
    GORANI_NOT_FOUND_NOTE,
    phrase_translate,
    post_edit_sorani,
)

# ---------------------------------------------------------------------------
# Translation engines
# ---------------------------------------------------------------------------
class NLLBEngine:
    """Local offline NLLB-200 distilled 600M via CTranslate2 (int8)."""

    name = "nllb-local"

    def __init__(self, model_dir=MODEL_DIR):
        import ctranslate2
        import sentencepiece as spm

        self.sp = spm.SentencePieceProcessor(
            model_file=os.path.join(model_dir, "sentencepiece.bpe.model")
        )
        self.translator = ctranslate2.Translator(
            model_dir,
            device="cpu",
            compute_type="int8",
            inter_threads=1,
            intra_threads=max(1, (os.cpu_count() or 2) - 1),
        )
        self.lock = threading.Lock()

    def translate(self, text, src, tgt):
        src_code = LANGUAGES[src][2]
        tgt_code = LANGUAGES[tgt][2]
        pieces = self.sp.encode(text, out_type=str)
        source = [src_code] + pieces + ["</s>"]
        with self.lock:
            results = self.translator.translate_batch(
                [source],
                target_prefix=[[tgt_code]],
                beam_size=4,
                max_decoding_length=512,
            )
        out = results[0].hypotheses[0]
        if out and out[0] == tgt_code:
            out = out[1:]
        return self.sp.decode(out).strip()


class WebFallbackEngine:
    """Free web endpoints (rate-limited; only used if local model fails)."""

    name = "web-fallback"

    def __init__(self):
        self.cache = {}
        self.cooldown_until = 0.0

    def translate(self, text, src, tgt):
        key = (text, src, tgt)
        if key in self.cache:
            return self.cache[key]
        if time.time() < self.cooldown_until:
            raise RuntimeError("web fallback cooling down after rate limit")
        errors = []
        for fn in (self._google, self._mymemory):
            try:
                result = fn(text, src, tgt)
                if result:
                    self.cache[key] = result
                    return result
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                if "429" in str(exc):
                    self.cooldown_until = time.time() + 300
        raise RuntimeError("; ".join(errors) or "web fallback failed")

    def _get_json(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _google(self, text, src, tgt):
        q = urllib.parse.urlencode(
            {"client": "gtx", "sl": LANGUAGES[src][3], "tl": LANGUAGES[tgt][3],
             "dt": "t", "q": text}
        )
        data = self._get_json(f"https://translate.googleapis.com/translate_a/single?{q}")
        return "".join(part[0] for part in data[0] if part and part[0]).strip()

    def _mymemory(self, text, src, tgt):
        q = urllib.parse.urlencode(
            {"q": text, "langpair": f"{LANGUAGES[src][3]}|{LANGUAGES[tgt][3]}"}
        )
        data = self._get_json(f"https://api.mymemory.translated.net/get?{q}")
        return (data.get("responseData") or {}).get("translatedText", "").strip()


_engine = None
_fallback = WebFallbackEngine()


def get_engine():
    global _engine
    if _engine is None:
        try:
            _engine = NLLBEngine()
            print("[engine] local NLLB model loaded", flush=True)
        except Exception as exc:  # noqa: BLE001
            print(f"[engine] local model unavailable ({exc}); web fallback only",
                  flush=True)
            _engine = False
    return _engine or None


def split_sentences(text, max_len=800):
    """Split long text into chunks the model can handle well."""
    parts = re.split(r"(?<=[.!؟?。！？\n])\s+", text.strip())
    chunks, current = [], ""
    for part in parts:
        if len(part) > max_len:  # very long sentence: hard-split on spaces
            words, buf = part.split(" "), ""
            for w in words:
                if len(buf) + len(w) + 1 > max_len and buf:
                    chunks.append(buf)
                    buf = w
                else:
                    buf = f"{buf} {w}".strip()
            if buf:
                chunks.append(buf)
            continue
        if len(current) + len(part) + 1 > max_len and current:
            chunks.append(current)
            current = part
        else:
            current = f"{current} {part}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


def translate_text(text, src, tgt):
    if src == tgt:
        return text
    # Common expressions come from the phrase dictionary, not the model.
    phrase = phrase_translate(text, src, tgt)
    if phrase:
        return phrase
    if src == "gor" or tgt == "gor":
        return GORANI_NOT_FOUND_NOTE
    engine = get_engine()
    out_chunks = []
    for chunk in split_sentences(text):
        chunk_phrase = phrase_translate(chunk, src, tgt)
        if chunk_phrase:
            out_chunks.append(chunk_phrase)
            continue
        if engine is not None:
            try:
                out_chunks.append(engine.translate(chunk, src, tgt))
                continue
            except Exception as exc:  # noqa: BLE001
                print(f"[engine] local translate failed: {exc}", flush=True)
        out_chunks.append(_fallback.translate(chunk, src, tgt))
    result = "\n".join(c for c in out_chunks if c).strip()
    if tgt == "ckb":
        result = post_edit_sorani(result)
    return result


# ---------------------------------------------------------------------------
# Telegram Bot API (surrogate credential, token never seen)
# ---------------------------------------------------------------------------
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def tg_call(method, payload=None, timeout=35):
    entry = dynamic_credential_entry("custom.telegram")
    placement = entry.get("placement")
    if not (isinstance(placement, dict) and "url_path_segment" in placement):
        raise RuntimeError(f"credential is not url_path_segment: {placement!r}")
    surrogate = str(entry["surrogate"]).strip()  # never quote: quoting -> 404
    url = f"https://api.telegram.org/bot{surrogate}/{method}"
    ensure_allowed_url(url, ["api.telegram.org"])
    data = json.dumps(payload or {}).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.build_opener(NoRedirect()).open(
            request, timeout=timeout
        ) as response:
            return read_json_response(response)
    except urllib.error.HTTPError as error:
        try:
            return json.loads(error.read().decode("utf-8"))
        except Exception:
            return {"ok": False, "error_code": error.code, "description": str(error)}


# ---------------------------------------------------------------------------
# State (per-user target language + update offset)
# ---------------------------------------------------------------------------
def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {"offset": 0, "users": {}}


def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False)
    os.replace(tmp, STATE_FILE)


# ---------------------------------------------------------------------------
# Bot behaviour
# ---------------------------------------------------------------------------
WELCOME = (
    "سڵاو! 👋 من بۆتی وەرگێڕانم.\n\n"
    "هەر دەقێک بنێرە، وەردەگێڕم:\n"
    "• دەقی ئینگلیزی بنێرە ← وەڵامەکە بە کوردی سۆرانی دەبێت\n"
    "• دەقی کوردی بنێرە ← وەڵامەکە بە ئینگلیزی دەبێت\n"
    "• هەر زمانێکی تر بنێرە (عەرەبی، فارسی، تورکی...) ← بە کوردی وەڵام دەدەمەوە\n\n"
    "41 زمان و زاراوەم هەیە، لەگەڵ کوردی گۆرانی (هەورامی). بۆ هەڵبژاردنی زمانی وەرگێڕان: /lang\n"
    "بۆ یارمەتی: /help\n\n"
    "نموونە: بنووسە «Hello, how are you?»"
)

HELP = (
    "چۆن کار دەکەم؟\n\n"
    "1. دەقێک بنێرە بە هەر زمانێک، خۆم زمانەکە دەناسمەوە و وەردەگێڕم.\n"
    "2. بە شێوەی ئاسایی: کوردی ← ئینگلیزی، هەر زمانێکی تر ← کوردی سۆرانی.\n"
    "3. /lang — زمانی وەرگێڕان هەڵبژێرە (41 زمان و زاراوە).\n"
    "4. /auto — بگەڕێوە بۆ شێوەی ئاسایی.\n"
    "5. /to en دەق — دەقەکە ڕاستەوخۆ بۆ ئەو زمانە وەربگێڕە "
    "(بۆ نموونە /to ar سڵاو).\n\n"
    "تێبینی: دەقی درێژیش دەتوانیت بنێریت، بەش بەش وەردەگێڕم."
)

_rate = collections.defaultdict(list)  # user_id -> [timestamps]


def rate_limited(user_id, limit=20, window=60):
    now = time.time()
    hits = [t for t in _rate[user_id] if now - t < window]
    _rate[user_id] = hits
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


def send_text(chat_id, text, reply_markup=None):
    """Send text, chunking to Telegram's 4096-char limit."""
    chunks = []
    while len(text) > 4000:
        cut = text.rfind("\n", 0, 4000)
        if cut < 1000:
            cut = text.rfind(" ", 0, 4000)
        if cut < 1000:
            cut = 4000
        chunks.append(text[:cut])
        text = text[cut:].lstrip()
    chunks.append(text)
    for i, chunk in enumerate(chunks):
        payload = {"chat_id": chat_id, "text": chunk}
        if reply_markup and i == len(chunks) - 1:
            payload["reply_markup"] = reply_markup
        result = tg_call("sendMessage", payload)
        if not result.get("ok"):
            print(f"[tg] sendMessage failed: {result}", flush=True)


def lang_keyboard():
    rows = [[{"text": "🔄 ئاسایی (کوردی ⇄ ئینگلیزی)", "callback_data": "lang:auto"}]]
    codes = list(LANGUAGES.keys())
    for i in range(0, len(codes), 2):
        row = []
        for code in codes[i:i + 2]:
            row.append({
                "text": f"{LANGUAGES[code][0]} ({code})",
                "callback_data": f"lang:{code}",
            })
        rows.append(row)
    return {"inline_keyboard": rows}


def handle_message(msg, state):
    chat = msg.get("chat") or {}
    if chat.get("type") != "private":
        return  # private chats only; ignore channel posts and groups
    chat_id = chat["id"]
    user_id = str((msg.get("from") or {}).get("id", chat_id))
    text = (msg.get("text") or "").strip()
    if not text:
        send_text(chat_id, "تەنها دەق وەردەگرم. تکایە دەقێک بنێرە بۆ وەرگێڕان. 📝")
        return
    if rate_limited(user_id):
        send_text(chat_id, "کەمێک هێواشتر 🙏 لە خولەکێکدا زۆر نامەت نارد. "
                           "دوای کەمێک دووبارە هەوڵ بدەرەوە.")
        return

    users = state.setdefault("users", {})
    pref = users.get(user_id, {}).get("target")  # None = auto

    if text.startswith("/start"):
        send_text(chat_id, WELCOME)
        return
    if text.startswith("/help"):
        send_text(chat_id, HELP)
        return
    if text.startswith("/lang"):
        current = LANGUAGES[pref][0] if pref in LANGUAGES else "ئاسایی"
        send_text(
            chat_id,
            f"زمانی وەرگێڕانی ئێستا: {current}\nزمانێک هەڵبژێرە:",
            reply_markup=lang_keyboard(),
        )
        return
    if text.startswith("/auto"):
        users[user_id] = {}
        save_state(state)
        send_text(chat_id, "✅ گەڕایتەوە بۆ شێوەی ئاسایی: کوردی ← ئینگلیزی، "
                           "هەر زمانێکی تر ← کوردی.")
        return

    forced_target = None
    m = re.match(r"^/to\s+([a-z]{2,3})\s+(.+)$", text, flags=re.DOTALL)
    if m and m.group(1) in LANGUAGES:
        forced_target = m.group(1)
        text = m.group(2).strip()
    elif text.startswith("/"):
        send_text(chat_id, "ئەو فەرمانە ناناسم. /help بنووسە بۆ یارمەتی.")
        return

    if len(text) > 12000:
        send_text(chat_id, "دەقەکە زۆر درێژە. تکایە بە بەش بەش بینێرە "
                           "(هەر جارێک کەمتر لە 12000 پیت).")
        return

    src = detect_language(text)
    if forced_target:
        tgt = forced_target
    elif pref in LANGUAGES:
        tgt = pref
    else:
        tgt = "en" if src == "ckb" else "ckb"
    if tgt == src:  # translating into the same language: flip the default pair
        tgt = "en" if src == "ckb" else "ckb"

    # Sorani input: fix likely misspellings first; if a real correction
    # happened, tell the user what we understood ("did you mean …?").
    correction_line = ""
    if src == "ckb":
        correction = correct_sorani(text)
        text = correction.text
        if correction.meaningful:
            correction_line = did_you_mean_line(correction.text) + "\n\n"

    tg_call("sendChatAction", {"chat_id": chat_id, "action": "typing"})
    try:
        translated = translate_text(text, src, tgt)
    except Exception as exc:  # noqa: BLE001
        print(f"[translate] failed src={src} tgt={tgt}: {exc}", flush=True)
        send_text(chat_id, "ببورە، ئێستا نەتوانم وەربگێڕم. دوای کەمێک "
                           "دووبارە هەوڵ بدەرەوە. 🙏")
        return
    if not translated:
        send_text(chat_id, "ببورە، وەرگێڕانەکە بەتاڵ بوو. دەقێکی تر بنێرە.")
        return
    header = f"🌐 {LANGUAGES[src][0]} ← {LANGUAGES[tgt][0]}\n\n"
    send_text(chat_id, correction_line + header + translated)


def handle_callback(cb, state):
    data = cb.get("data") or ""
    msg = cb.get("message") or {}
    chat = msg.get("chat") or {}
    if chat.get("type") != "private":
        return
    user_id = str((cb.get("from") or {}).get("id", chat.get("id")))
    if data.startswith("lang:"):
        choice = data.split(":", 1)[1]
        users = state.setdefault("users", {})
        if choice == "auto":
            users[user_id] = {}
            note = "✅ شێوەی ئاسایی هەڵبژێردرا: کوردی ← ئینگلیزی، هەر زمانێکی تر ← کوردی."
        elif choice in LANGUAGES:
            users[user_id] = {"target": choice}
            note = (f"✅ لەمەودوا هەموو دەقێک وەردەگێڕم بۆ "
                    f"{LANGUAGES[choice][0]}. دەقێک بنێرە!")
        else:
            note = "هەڵبژاردنەکە نەناسراوە."
        save_state(state)
        tg_call("answerCallbackQuery", {"callback_query_id": cb["id"]})
        send_text(chat["id"], note)


def run_bot():
    me = tg_call("getMe")
    if not me.get("ok"):
        print(f"[tg] getMe failed: {me}", flush=True)
        return 1
    print(f"[bot] @{me['result'].get('username')} starting", flush=True)
    get_engine()  # load model up front so first reply is fast
    state = load_state()
    while True:
        try:
            result = tg_call(
                "getUpdates",
                {
                    "offset": state.get("offset", 0),
                    "timeout": 25,
                    "allowed_updates": ["message", "callback_query"],
                },
                timeout=40,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[tg] getUpdates error: {exc}; retry in 5s", flush=True)
            time.sleep(5)
            continue
        if not result.get("ok"):
            print(f"[tg] getUpdates not ok: {result}; retry in 5s", flush=True)
            time.sleep(5)
            continue
        for update in result.get("result", []):
            state["offset"] = update["update_id"] + 1
            try:
                if "message" in update:
                    handle_message(update["message"], state)
                elif "callback_query" in update:
                    handle_callback(update["callback_query"], state)
            except Exception as exc:  # noqa: BLE001
                print(f"[bot] update handling failed: {exc}", flush=True)
            save_state(state)


def setup_bot_profile():
    commands = [
        {"command": "start", "description": "دەستپێکردن و ڕوونکردنەوە"},
        {"command": "lang", "description": "هەڵبژاردنی زمانی وەرگێڕان (41 زمان و زاراوە)"},
        {"command": "auto", "description": "گەڕانەوە بۆ شێوەی ئاسایی"},
        {"command": "help", "description": "یارمەتی و نموونە"},
    ]
    print("setMyCommands:", tg_call("setMyCommands", {"commands": commands}))
    print("setMyDescription:", tg_call("setMyDescription", {
        "description": (
            "بۆتی وەرگێڕان بە کوردی سۆرانی، گۆرانی (هەورامی) و زمانەکانی تر. دەقێک بنێرە، "
            "وەردەگێڕم: ئینگلیزی ← کوردی، کوردی ← ئینگلیزی، و هەر زمانێکی "
            "تر ← کوردی. بۆ هەڵبژاردنی زمان /lang بنووسە."
        )
    }))
    print("setMyShortDescription:", tg_call("setMyShortDescription", {
        "short_description": "بۆتی وەرگێڕان: کوردی سۆرانی، گۆرانی و 41 زمان و زاراوە 🌐"
    }))


SELFTEST_CASES = [
    ("Hello, how are you today?", "en", "ckb"),
    ("سڵاو، چۆنیت؟ ئەمڕۆ ڕۆژێکی خۆشە.", "ckb", "en"),
    ("مرحبا، كيف حالك اليوم؟", "ar", "ckb"),
    ("سلام، امروز چطوری؟", "fa", "ckb"),
    ("Merhaba, bugün nasılsın?", "tr", "ckb"),
    ("The government announced a new plan to improve schools and hospitals "
     "across the country.", "en", "ckb"),
    ("حکومەتی هەرێمی کوردستان پلانێکی نوێی ڕاگەیاند بۆ باشترکردنی "
     "قوتابخانە و نەخۆشخانەکان.", "ckb", "en"),
]


def selftest():
    start = time.time()
    engine = get_engine()
    print(f"engine={engine.name if engine else 'web-fallback'} "
          f"load={time.time() - start:.1f}s")
    for text, src, tgt in SELFTEST_CASES:
        detected = detect_language(text)
        t0 = time.time()
        try:
            out = translate_text(text, src, tgt)
        except Exception as exc:  # noqa: BLE001
            out = f"ERROR: {exc}"
        print(f"[{src}->{tgt} detected={detected} {time.time() - t0:.2f}s] "
              f"{text}\n  => {out}")


def peek():
    result = tg_call("getUpdates", {"timeout": 0, "limit": 10,
                                    "allowed_updates": ["message",
                                                        "callback_query"]})
    updates = result.get("result", []) if result.get("ok") else []
    print(f"pending updates: {len(updates)}")
    for u in updates:
        msg = u.get("message") or {}
        chat = msg.get("chat") or {}
        print(f"  id={u['update_id']} chat_type={chat.get('type')} "
              f"text={(msg.get('text') or '')[:60]!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Givara Translator Bot")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--setup", action="store_true")
    parser.add_argument("--peek", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        selftest()
    elif args.setup:
        setup_bot_profile()
    elif args.peek:
        peek()
    else:
        raise SystemExit(run_bot())
