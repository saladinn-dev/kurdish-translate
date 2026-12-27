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
import shutil
import sys
import threading
import time
import unicodedata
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
    protect_idioms,
    restore_idioms,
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

    # A digit-dense 800-char chunk tokenises to 518 tokens, over the
    # 512 decode cap: the tail was silently truncated (cycle D).
    _MAX_SOURCE_TOKENS = 420

    def _encode_pieces(self, text):
        """Token lists for text, split until each fits the cap."""
        tokens = self.sp.encode(text, out_type=str)
        if len(tokens) <= self._MAX_SOURCE_TOKENS or len(text) < 2:
            return [tokens]
        mid = len(text) // 2
        left = text.rfind(" ", 0, mid + 1)
        right = text.find(" ", mid)
        if left > 0 and (right < 0 or mid - left <= right - mid):
            head, tail = text[:left], text[left + 1:]
        elif right > 0:
            head, tail = text[:right], text[right + 1:]
        else:  # one long token run (digits/URL): hard split
            head, tail = text[:mid], text[mid:]
        return self._encode_pieces(head) + self._encode_pieces(tail)

    def translate_many(self, texts, src, tgt):
        """Translate several chunks in ONE CTranslate2 batch (cycle D)."""
        if not texts:
            return []
        src_code = LANGUAGES[src][2]
        tgt_code = LANGUAGES[tgt][2]
        pieces = [self._encode_pieces(t) for t in texts]
        sources = [
            [src_code] + piece + ["</s>"]
            for text_pieces in pieces for piece in text_pieces
        ]
        with self.lock:
            results = self.translator.translate_batch(
                sources,
                target_prefix=[[tgt_code]] * len(sources),
                beam_size=4,
                max_decoding_length=512,
            )
        decoded = []
        for result in results:
            out = result.hypotheses[0]
            if out and out[0] == tgt_code:
                out = out[1:]
            decoded.append(self.sp.decode(out).strip())
        outs, pos = [], 0
        for text_pieces in pieces:
            outs.append(" ".join(
                decoded[pos:pos + len(text_pieces)]).strip())
            pos += len(text_pieces)
        return outs

    def translate(self, text, src, tgt):
        return self.translate_many([text], src, tgt)[0]


class WebFallbackEngine:
    """Free web endpoints (rate-limited; only used if local model fails)."""

    name = "web-fallback"

    def __init__(self):
        self.cache = {}
        self.cooldown_until = 0.0

    def translate(self, text, src, tgt):
        # Cycle D: whitespace-normalized key, true LRU (a hit counts
        # as use, so hot entries are not evicted first).
        key = (_cache_key_text(text), src, tgt)
        if key in self.cache:
            value = self.cache.pop(key)
            self.cache[key] = value
            return value
        if time.time() < self.cooldown_until:
            raise RuntimeError("web fallback cooling down after rate limit")
        errors = []
        for fn in (self._google, self._mymemory):
            try:
                result = fn(text, src, tgt)
                if result:
                    self.cache[key] = result
                    while len(self.cache) > 256:  # bounded (cycle D)
                        self.cache.pop(next(iter(self.cache)))
                    return result
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))
                if "429" in str(exc):
                    self.cooldown_until = time.time() + 300
        raise RuntimeError("; ".join(errors) or "web fallback failed")

    def _get_json(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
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
        # Cycle D: on quota/oversize MyMemory puts an English error
        # sentence in translatedText with a non-200 responseStatus;
        # that must never be shown or cached as a translation.
        if str(data.get("responseStatus")) != "200":
            return ""
        result = (data.get("responseData") or {}).get(
            "translatedText", "").strip()
        if result.upper().startswith(("QUERY LENGTH", "INVALID",
                                       "NO QUERY")):
            return ""
        return result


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


def _hard_split(part, max_len):
    """Split an over-long sentence on spaces; a single token longer
    than max_len (long URL etc.) is cut so the model never silently
    truncates an oversized chunk (cycle D).

    Cycle D: when the buffer overflows, break at the last clause
    punctuation (comma/semicolon/colon) in its latter part instead
    of mid-item -- a long comma list used to chunk as
    "...from the market, item | number 24...", splitting an item
    across two model calls. Words and order are always preserved."""
    chunks, buf = [], ""

    def flush():
        nonlocal buf
        words = buf.split(" ")
        pos, best = 0, -1
        for i, w in enumerate(words[:-1]):
            pos += len(w) + (1 if i else 0)
            if w.endswith((",", ";", ":", "،", "؛", "—")) \
                    and pos >= max_len * 0.6:
                best = i
        if best >= 0:
            chunks.append(" ".join(words[:best + 1]))
            buf = " ".join(words[best + 1:])
        else:
            chunks.append(buf)
            buf = ""

    for word in part.split(" "):
        while len(word) > max_len:
            if buf:
                chunks.append(buf)
                buf = ""
            chunks.append(word[:max_len])
            word = word[max_len:]
        while buf and len(buf) + len(word) + 1 > max_len:
            flush()
        buf = f"{buf} {word}" if buf else word
    if buf:
        chunks.append(buf)
    return chunks


_ABBREV_END_RE = re.compile(
    r"(?:\b(?:dr|mr|mrs|ms|prof|sr|jr|st|vs|etc|fig|no|approx|dept|"
    r"est|inc|ltd|co|e\.g|i\.e|a\.m|p\.m|u\.s|u\.k|u\.n)\."
    r"|\b[A-Za-z]\.|\b[\u0600-\u06FF]\.)$",
    re.IGNORECASE)


def split_sentences(text, max_len=800):
    """Split long text into chunks the model can handle well.

    Order is always preserved: the pending buffer is flushed before a
    long sentence is hard-split (before cycle D the sentence before a
    long one was moved after it, scrambling long messages)."""
    text = text.strip()
    if not text:
        return []
    parts = [p.strip() for p in
             re.split(r"(?<=[.!؟?。！？])\s+", text) if p.strip()]
    # Cycle D: "Dr. Smith" / "The U.S. Army" / "د. ئازاد" are not
    # sentence ends. Re-merge so a packed chunk never ends with the
    # abbreviation and starts the next chunk with the name.
    merged = []
    for part in parts:
        if merged and _ABBREV_END_RE.search(merged[-1]):
            merged[-1] += " " + part
        else:
            merged.append(part)
    parts = merged
    chunks, current = [], ""
    for part in parts:
        if len(part) > max_len:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_hard_split(part, max_len))
        elif current and len(current) + len(part) + 1 > max_len:
            chunks.append(current)
            current = part
        else:
            current = f"{current} {part}".strip()
    if current:
        chunks.append(current)
    return chunks or [text]


# Cycle D: bounded LRU cache so a repeated message never re-runs the
# CPU model. Only successful, non-empty results are stored.
_translate_cache = collections.OrderedDict()
_translate_cache_lock = threading.Lock()
_TRANSLATE_CACHE_MAX = 512
# Per-chunk cache: a sentence/line seen before (same long message or an
# earlier one) never re-runs the model. Kept separate from the whole-
# message cache so a plain model result for a chunk can never shadow
# the idiom/phrase handling translate_text() would apply to it alone.
_chunk_cache = collections.OrderedDict()
_CHUNK_CACHE_MAX = 1024


def _cache_key_text(text):
    """Normalize whitespace for cache keys (cycle D): repeated spaces,
    tabs and trailing blanks must not re-run the model for the same
    message. Line breaks stay: they change the reply layout."""
    lines = [" ".join(line.split()) for line in text.strip().split("\n")]
    return "\n".join(lines).strip("\n")


def _chunk_cache_get(text, src, tgt):
    key = (_cache_key_text(text), src, tgt)
    with _translate_cache_lock:
        hit = _chunk_cache.get(key)
        if hit is not None:
            _chunk_cache.move_to_end(key)
        return hit


def _chunk_cache_put(text, src, tgt, value):
    if not value:
        return
    key = (_cache_key_text(text), src, tgt)
    with _translate_cache_lock:
        _chunk_cache[key] = value
        _chunk_cache.move_to_end(key)
        while len(_chunk_cache) > _CHUNK_CACHE_MAX:
            _chunk_cache.popitem(last=False)


def translate_text(text, src, tgt):
    return _translate_cached(text, src, tgt)[0]


def _translate_cached(text, src, tgt):
    """Return (result, complete); only complete results are cached.

    Cycle D: a partial result (some chunk kept original after a
    fallback failure) must not be cached as a full translation;
    the next identical message retries the failed chunk."""
    if src == tgt:
        return text, True
    key = (_cache_key_text(text), src, tgt)
    with _translate_cache_lock:
        hit = _translate_cache.get(key)
        if hit is not None:
            _translate_cache.move_to_end(key)
            return hit, True
    result, complete = _translate_text_uncached(text, src, tgt)
    if result and complete and len(text) <= 2000:
        with _translate_cache_lock:
            _translate_cache[key] = result
            _translate_cache.move_to_end(key)
            while len(_translate_cache) > _TRANSLATE_CACHE_MAX:
                _translate_cache.popitem(last=False)
    return result, complete


# Spans that must reach the user byte-for-byte, never the model
# (cycle D): fenced/inline code, URLs, emails, Telegram mentions,
# hashtags (#Erbil, #هەولێر -- the model changed their case).
_VERBATIM_RE = re.compile(
    r"```.*?```"
    r"|`[^`\n]+`"
    r"|https?://[^\s<>\[\]{}|\\^`\"'«»]+"
    r"|www\.[^\s<>\[\]{}|\\^`\"'«»]+"
    r"|[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
    r"|(?<![\w@])@[A-Za-z0-9_]{3,}"
    r"|(?<![\w#])#(?=\w*[^\W\d_])\w+",
    re.DOTALL)


def _extract_verbatim(text):
    """Replace verbatim spans with ⟦KTn⟧ placeholders.

    Returns (protected_text, {placeholder: original_span}). Sentence
    punctuation glued to a link (…/news?id=42.) stays outside it."""
    placeholders = {}
    taken = [int(n) for n in
             re.findall(r"⟦\s*KT(\d+)\s*⟧", text, re.IGNORECASE)]
    counter = [max(taken) + 1 if taken else 0]

    def _sub(m):
        span, suffix = m.group(0), ""
        if not span.startswith("`"):
            while span and span[-1] in ".,!?؟،؛:;…":
                suffix = span[-1] + suffix
                span = span[:-1]
            while span.endswith(")") and \
                    span.count(")") > span.count("("):
                suffix = ")" + suffix
                span = span[:-1]
        token = f"⟦KT{counter[0]}⟧"
        counter[0] += 1
        placeholders[token] = span
        return token + suffix

    return _VERBATIM_RE.sub(_sub, text), placeholders


def _translate_text_uncached(text, src, tgt):
    """Return (result, complete). complete=False when some chunk
    could not be translated and the original was kept (cycle D)."""
    if src == tgt:
        return text, True
    # Emoji/numbers/phone/date only: nothing to translate, and the
    # model hallucinates on such input. Pass it through (cycle D).
    if not any(c.isalpha() for c in text):
        return text, True
    # Common expressions come from the phrase dictionary, not the model.
    phrase = phrase_translate(text, src, tgt)
    if phrase:
        return phrase, True
    # Links/code/mentions: translate only the text around them and
    # restore them exactly, after polishing (cycle D).
    protected_text, verbatim = _extract_verbatim(text)
    if verbatim:
        parts = re.split(
            "(" + "|".join(re.escape(k) for k in verbatim) + ")",
            protected_text)
        out_parts, complete = [], True
        for part in parts:
            if part in verbatim:
                out_parts.append(verbatim[part])
            elif not part.strip(" ؟?!.،,؛:\n\t"):
                out_parts.append(part)
            else:
                lead = part[:len(part) - len(part.lstrip())]
                trail = part[len(part.rstrip()):]
                sub, sub_complete = _translate_cached(
                    part.strip(), src, tgt)
                complete = complete and sub_complete
                out_parts.append(lead + sub + trail)
        return "".join(out_parts).strip(), complete
    if src == "gor" or tgt == "gor":
        return GORANI_NOT_FOUND_NOTE, True
    # Cycle B pre-processing: idioms/proverbs become protected
    # placeholders; only the text around them reaches the model, then
    # the real meaning is restored (never word-for-word).
    protected, placeholders = protect_idioms(text, src, tgt)
    if placeholders:
        parts = re.split(
            "(" + "|".join(re.escape(k) for k in placeholders) + ")",
            protected)
        out_parts = []
        complete = True
        for part in parts:
            if part in placeholders or not part.strip(" ؟?!.،,؛:\n\t"):
                out_parts.append(part)
            else:
                # Cycle D: keep the part's own leading/trailing
                # whitespace (line and paragraph breaks around an
                # idiom used to collapse into a single space).
                lead = part[:len(part) - len(part.lstrip())]
                trail = part[len(part.rstrip()):]
                sub, sub_complete = _translate_cached(
                    part.strip(), src, tgt)
                complete = complete and sub_complete
                out_parts.append(lead + sub + trail)
        result = restore_idioms("".join(out_parts), placeholders)
        result = re.sub(r"\s+([؟?!.،,؛:])", r"\1", result).strip()
        if tgt == "ckb":
            result = post_edit_sorani(result)
        return result, complete
    engine = get_engine()
    # Cycle D: keep the user's line/paragraph breaks. Sentence chunks
    # join with a space, blocks rejoin with their original break
    # (blank line stays blank). Pending chunks from ALL blocks are
    # collected first and translated in a few large model batches --
    # a 40-line message used to make 40 single-chunk model calls.
    blocks = re.split(r"(\n[ \t]*\n|\n)", text.strip())
    layout = []  # ("break", str) | ("chunks", chunks, resolved)
    unique = {}  # chunk text -> [(layout idx, chunk idx)]
    any_translated = False
    partial = False
    for block in blocks:
        if block.startswith("\n"):
            layout.append(("break",
                           "\n\n" if block.count("\n") > 1 else "\n"))
            continue
        block = block.strip()
        if not block:
            continue
        chunks = split_sentences(block)
        resolved = [phrase_translate(c, src, tgt) for c in chunks]
        li = len(layout)
        for i, r in enumerate(resolved):
            if r:
                any_translated = True
            elif not any(c.isalpha() for c in chunks[i]):
                # Cycle D: a lone "!!!"/"12345"/emoji line inside a
                # long message used to cost a model call (and could
                # come back mangled). Nothing to translate: keep it.
                resolved[i] = chunks[i]
            else:
                hit = _chunk_cache_get(chunks[i], src, tgt)
                if hit:
                    resolved[i] = hit
                    any_translated = True
                else:
                    unique.setdefault(chunks[i], []).append((li, i))
        layout.append(("chunks", chunks, resolved))
    if unique and engine is not None:
        # Similar lengths together: CTranslate2 pads a batch to its
        # longest member, so mixed lengths waste CPU (cycle D).
        # Results map back by chunk text, order is unaffected.
        texts = sorted(unique, key=len, reverse=True)
        for start in range(0, len(texts), 32):  # bound batch memory
            batch = texts[start:start + 32]
            try:
                done = engine.translate_many(batch, src, tgt)
            except Exception as exc:  # noqa: BLE001
                print(f"[engine] local translate failed: {exc}",
                      flush=True)
                break  # engine down: don't retry it per sub-batch
            for chunk_text, value in zip(batch, done):
                if value:
                    any_translated = True
                    _chunk_cache_put(chunk_text, src, tgt, value)
                    for li, i in unique[chunk_text]:
                        layout[li][2][i] = value
    fallback_failures = 0
    for chunk_text, spots in unique.items():
        li0, i0 = spots[0]
        if layout[li0][2][i0]:
            continue
        # Cycle D: when the network/quota is down, every chunk used
        # to retry both web endpoints (up to 40s each). Two failures
        # in a row in one message: keep originals for the rest.
        if fallback_failures >= 2:
            value = ""
        else:
            try:
                value = _fallback.translate(chunk_text, src, tgt)
                fallback_failures = 0
            except Exception as exc:  # noqa: BLE001 - cooldown/network
                print(f"[fallback] failed: {exc}", flush=True)
                fallback_failures += 1
                value = ""
        if value:
            any_translated = True
            _chunk_cache_put(chunk_text, src, tgt, value)
        else:
            # Keep the original chunk rather than losing the whole
            # message; never cache it as if it were a translation,
            # and mark the whole result partial (cycle D).
            value = chunk_text
            partial = True
        for li, i in spots:
            layout[li][2][i] = value
    if unique and not any_translated:
        raise RuntimeError("no chunk could be translated")
    out_blocks = [
        item[1] if item[0] == "break"
        else " ".join(c for c in item[2] if c)
        for item in layout
    ]
    result = "".join(out_blocks).strip()
    if tgt == "ckb":
        result = post_edit_sorani(result)
    return result, not partial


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
    # Cycle D: fall back to the .bak copy. A corrupt state file used
    # to reset the offset to 0, replaying old updates as new replies.
    for path in (STATE_FILE, STATE_FILE + ".bak"):
        try:
            with open(path, encoding="utf-8") as fh:
                state = json.load(fh)
            if isinstance(state, dict):
                return state
        except Exception:
            continue
    return {"offset": 0, "users": {}}


def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False)
    try:
        if os.path.exists(STATE_FILE):
            shutil.copyfile(STATE_FILE, STATE_FILE + ".bak")
    except Exception:
        pass  # backup is best-effort; the replace below still runs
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
    "41 زمان و زاراوەم هەیە، لەگەڵ کوردی گۆرانی (هەورامی). لینک و کۆد وەک خۆیان دەمێننەوە.\n"
    "بۆ هەڵبژاردنی زمانی وەرگێڕان: /lang\n"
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
_rate_notice = {}  # user_id -> last rate-limit warning time (cycle D)


def rate_limited(user_id, limit=20, window=60):
    now = time.time()
    if len(_rate) > 1000:  # cycle D: don't keep one-off users forever
        for uid in [u for u, ts in _rate.items()
                    if not ts or now - ts[-1] >= window]:
            del _rate[uid]
    hits = [t for t in _rate[user_id] if now - t < window]
    _rate[user_id] = hits
    if len(hits) >= limit:
        return True
    hits.append(now)
    return False


def _utf16_len(text):
    """Telegram counts message length in UTF-16 units: most emoji
    count 2, not 1 (cycle D)."""
    return sum(2 if ord(c) > 0xFFFF else 1 for c in text)


def _utf16_prefix(text, limit):
    """Longest prefix of text within limit UTF-16 units."""
    units = 0
    for i, c in enumerate(text):
        units += 2 if ord(c) > 0xFFFF else 1
        if units > limit:
            return text[:i]
    return text


def _grapheme_safe_prefix(text, limit):
    """UTF-16 prefix that does not slice a grapheme in half (cycle D).

    A hard cut used to split ZWJ emoji (👨‍👩‍👧‍👦), flags, skin tones
    and combining marks across two Telegram messages, rendering
    broken halves. Back off a few chars so the whole grapheme
    starts the next chunk instead."""
    head = _utf16_prefix(text, limit)
    if len(head) == len(text):
        return head
    while head:
        nxt = text[len(head)]
        if (nxt == "\u200d" or head.endswith("\u200d")
                or unicodedata.combining(nxt)
                or unicodedata.category(nxt) in ("Mn", "Me")
                or "\ufe0e" <= nxt <= "\ufe0f" or nxt == "\u20e3"
                or "\U0001f3fb" <= nxt <= "\U0001f3ff"):
            head = head[:-1]
            continue
        # Regional indicators pair up into flags: an odd trailing
        # run means the cut fell between the two halves of a flag.
        run = 0
        for c in reversed(head):
            if "\U0001f1e6" <= c <= "\U0001f1ff":
                run += 1
            else:
                break
        if run % 2 == 1:
            head = head[:-1]
            continue
        break
    return head or _utf16_prefix(text, limit)


def split_telegram(text, limit=4000):
    """Split into chunks within Telegram's 4096 UTF-16-unit cap
    (limit is in UTF-16 units), preferring paragraph, then line,
    then space breaks; never an empty chunk, always forward
    progress (cycle D)."""
    if not text or not text.strip():
        return []
    # Prefer a natural break, but not so early that chunks get tiny.
    min_cut = min(1000, max(1, limit // 4))
    chunks = []
    text = text.strip()
    while _utf16_len(text) > limit:
        head = _utf16_prefix(text, limit)
        cut, cut_sep = -1, ""
        for sep in ("\n\n", "\n", " "):
            idx = head.rfind(sep)
            if idx >= 0 and _utf16_len(head[:idx]) >= min_cut:
                cut, cut_sep = idx, sep
                break
        if cut < 0:
            piece = _grapheme_safe_prefix(text, limit)
            text = text[len(piece):]
        else:
            piece, rest = text[:cut], text[cut + len(cut_sep):]
            # Cycle D: drop only the separator (and extra blank
            # lines), not the next line's indentation -- a split
            # code block lost the indent of its first line per chunk.
            text = rest.lstrip("\n") if "\n" in cut_sep else rest
        if piece.strip():  # Telegram rejects whitespace-only messages
            chunks.append(piece.strip("\n"))
    if text.strip():
        chunks.append(text.strip("\n"))
    return chunks


def send_text(chat_id, text, reply_markup=None):
    """Send text, chunking to Telegram's 4096-char limit."""
    chunks = split_telegram(text)
    for i, chunk in enumerate(chunks):
        payload = {"chat_id": chat_id, "text": chunk}
        if reply_markup and i == len(chunks) - 1:
            payload["reply_markup"] = reply_markup
        result = {}
        for attempt in range(3):
            try:
                result = tg_call("sendMessage", payload, timeout=15)
            except Exception as exc:  # noqa: BLE001 - network blip
                result = {"ok": False, "error_code": 0,
                          "description": str(exc)}
            if result.get("ok"):
                break
            code = result.get("error_code") or 0
            if attempt < 2 and (code == 429 or code >= 500 or code == 0):
                if code == 429:
                    # Cycle D: honour Telegram's retry_after (the old
                    # 10s cap retried early and failed anyway); a
                    # very long flood wait is not worth blocking
                    # every other user for.
                    retry_after = (result.get("parameters") or {}).get(
                        "retry_after", 2)
                    if retry_after > 30:
                        break
                    wait = retry_after
                else:
                    wait = 2 * (attempt + 1)
                time.sleep(wait)
                continue
            break
        if not result.get("ok"):
            print(f"[tg] sendMessage failed: {result}", flush=True)
            # Cycle D: stop here. Sending later chunks after a hole
            # gives the user a translation with a silent gap.
            return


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
    # Cycle D: a photo/document caption is text the user wants
    # translated, not a "text only" rejection.
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if not text:
        send_text(chat_id, "تەنها دەق وەردەگرم. تکایە دەقێک بنێرە بۆ وەرگێڕان. 📝")
        return
    if rate_limited(user_id):
        # Cycle D: warn at most once a minute; replying to every
        # limited message amplifies the spam it is limiting.
        now = time.time()
        if now - _rate_notice.get(user_id, 0) >= 60:
            _rate_notice[user_id] = now
            if len(_rate_notice) > 1000:
                for uid in [u for u, ts in _rate_notice.items()
                            if now - ts >= 60]:
                    del _rate_notice[uid]
            send_text(chat_id, "کەمێک هێواشتر 🙏 لە خولەکێکدا زۆر نامەت نارد. "
                               "دوای کەمێک دووبارە هەوڵ بدەرەوە.")
        return

    users = state.setdefault("users", {})
    pref = users.get(user_id, {}).get("target")  # None = auto

    # Cycle D: exact commands only. startswith accepted /startxyz
    # and /lang@other_bot; a payload (/start abc) still counts.
    cmd = re.match(r"^/(start|help|lang|auto)(?:@\w+)?(?:\s|$)", text)
    command = cmd.group(1) if cmd else None
    if command == "start":
        send_text(chat_id, WELCOME)
        return
    if command == "help":
        send_text(chat_id, HELP)
        return
    if command == "lang":
        current = LANGUAGES[pref][0] if pref in LANGUAGES else "ئاسایی"
        send_text(
            chat_id,
            f"زمانی وەرگێڕانی ئێستا: {current}\nزمانێک هەڵبژێرە:",
            reply_markup=lang_keyboard(),
        )
        return
    if command == "auto":
        users[user_id] = {}
        save_state(state)
        send_text(chat_id, "✅ گەڕایتەوە بۆ شێوەی ئاسایی: کوردی ← ئینگلیزی، "
                           "هەر زمانێکی تر ← کوردی.")
        return

    forced_target = None
    m = re.match(r"^/to\s+([A-Za-z]{2,3})(?:\s+(.+))?$", text,
                 flags=re.DOTALL)
    if m:
        code = m.group(1).lower()  # /to EN works too (cycle D)
        if code in LANGUAGES and m.group(2):
            forced_target = code
            text = m.group(2).strip()
        else:
            send_text(chat_id, "بەکارهێنان: /to en دەقەکە\n"
                               "بۆ نموونە: /to ar سڵاو\n"
                               "بۆ بینینی هەموو زمانەکان: /lang")
            return
    elif text.startswith("/"):
        send_text(chat_id, "ئەو فەرمانە ناناسم. /help بنووسە بۆ یارمەتی.")
        return

    # A lone link, code block, emoji or number needs no translation
    # and no (wrong) language header: echo it as sent (cycle D).
    _protected, _verbatim = _extract_verbatim(text)
    if not any(c.isalpha() for c in text) or (
            _verbatim and not re.sub(
                r"⟦KT\d+⟧", "", _protected).strip(" ؟?!.،,؛:\n\t")):
        send_text(chat_id, text)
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

    # Typing expires after ~5s in Telegram; refresh it while work
    # runs so the bot never looks dead. Cycle D: start it BEFORE the
    # Sorani correction too -- correcting a long message can take
    # seconds, and the user saw nothing during that wait.
    stop_typing = threading.Event()

    def _keep_typing():
        while not stop_typing.is_set():
            try:
                tg_call("sendChatAction",
                        {"chat_id": chat_id, "action": "typing"},
                        timeout=5)
            except Exception:  # noqa: BLE001 - cosmetic only
                pass
            stop_typing.wait(4)

    typing_thread = threading.Thread(target=_keep_typing, daemon=True)
    typing_thread.start()
    # Sorani input: fix likely misspellings first; if a real correction
    # happened, tell the user what we understood ("did you mean …?").
    correction_line = ""
    if src == "ckb":
        try:
            correction = correct_sorani(text)
            text = correction.text
            if correction.meaningful:
                correction_line = did_you_mean_line(correction.text) + "\n\n"
        except Exception as exc:  # noqa: BLE001 - keep original text
            print(f"[correct] failed: {exc}", flush=True)
    try:
        translated = translate_text(text, src, tgt)
    except Exception as exc:  # noqa: BLE001
        print(f"[translate] failed src={src} tgt={tgt}: {exc}", flush=True)
        send_text(chat_id, "ببورە، ئێستا نەتوانم وەربگێڕم. دوای کەمێک "
                           "دووبارە هەوڵ بدەرەوە. 🙏")
        return
    finally:
        stop_typing.set()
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
    if rate_limited(user_id):
        # Cycle D: keyboard taps were unlimited -- each one saved
        # state and sent a reply. Answer the tap (stops the spinner)
        # but do no work.
        try:
            tg_call("answerCallbackQuery",
                    {"callback_query_id": cb["id"]}, timeout=5)
        except Exception:  # noqa: BLE001 - cosmetic only
            pass
        return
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
