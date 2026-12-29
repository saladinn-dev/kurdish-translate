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
    normalize_quotes,
    phrase_translate,
    post_edit_sorani,
    protect_idioms,
    restore_idioms,
    strip_internal_markers,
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
        for fn in (self._google, self._mymemory_long):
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

    def _mymemory_long(self, text, src, tgt):
        # Cycle D: MyMemory rejects queries over ~500 bytes, so an
        # 800-char chunk (1600 bytes in Arabic script) always failed
        # there. Send it sentence by sentence; any failed piece
        # fails the whole chunk rather than dropping text silently.
        if len(text.encode("utf-8")) <= 450:
            return self._mymemory(text, src, tgt)
        outs = []
        for piece in split_sentences(text, max_len=180, per_sentence=True):
            value = self._mymemory(piece, src, tgt)
            if not value:
                return ""
            outs.append(value)
        return " ".join(outs)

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
        words = buf.split()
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

    for word in part.split():
        while len(word) > max_len:
            if buf:
                chunks.append(buf)
                buf = ""
            # Cycle D: a spaceless run (Chinese/Japanese/Thai)
            # used to cut at exactly max_len, mid-clause. Cut
            # after the last clause punctuation in the latter
            # part when there is one; order/content preserved.
            cut = max_len
            for i in range(max_len - 1, int(max_len * 0.6), -1):
                if word[i] in "、，,；;：:・":
                    cut = i + 1
                    break
            chunks.append(word[:cut])
            word = word[cut:]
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


def split_sentences(text, max_len=800, per_sentence=False):
    """Split long text into chunks the model can handle well.

    Order is always preserved: the pending buffer is flushed before a
    long sentence is hard-split (before cycle D the sentence before a
    long one was moved after it, scrambling long messages).

    per_sentence=True (audit 2026-12-27 22:50): one sentence per
    model chunk, never packed. A packed 4-sentence chunk made NLLB
    drop half of sentence 1 and all of sentence 4; sentence-by-
    sentence (batched in parallel) keeps 100% of the sentences."""
    text = text.strip()
    if not text:
        return []
    # Cycle D: a closing quote/bracket after the full stop
    # ('...leaving now." Then...') is still a sentence end, and
    # "!"/"؟" glued to the next sentence still splits.
    parts = [p.strip() for p in re.split(
        r"(?<=[.!؟?。！？])\s+"
        r"|(?<=[.!؟?。！？][\"'»”’)\]])\s+"
        r"|(?<=[!?؟])(?=[A-Z\u0600-\u06FF])"
        # Cycle D: CJK sentence punctuation needs no following
        # space (你好。明天见 never split, so long zh/ja text
        # hard-cut mid-sentence), and a glued ellipsis
        # (Wait...then) is a sentence end too.
        r"|(?<=[。！？；])"
        r"|(?<=\.\.\.)(?=[A-Za-z\u0600-\u06FF])", text)
        if p.strip()]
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
    if per_sentence:
        chunks = []
        for part in parts:
            if len(part) > max_len:
                chunks.extend(_hard_split(part, max_len))
            else:
                chunks.append(part)
        return chunks or [text]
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


def _cache_key_text(text, fold_arabic=False):
    """Normalize whitespace for cache keys (cycle D): repeated spaces,
    tabs and trailing blanks must not re-run the model for the same
    message. Line breaks stay: they change the reply layout.

    Cycle D: NFC vs NFD (café from two keyboards), a curly
    apostrophe (don’t vs don't) and ZWNJ vs space (می‌خواهم vs
    می خواهم) are the same message and now share a key.
    fold_arabic (chunk cache only) also folds the ي/ك keyboard
    variants and tatweel: a chunk result holds no verbatim span,
    while a whole-message hit returns the first sender's verbatim
    hashtag spelling, so the whole-message key must not fold."""
    # Cycle D: code spans are verbatim, spacing included -- collapsing
    # whitespace made `x  =  1` and `x = 1` share a cache entry and
    # returned the first one's code for the second. Exact key then;
    # a cache miss is cheaper than wrong code.
    if "`" in text:
        return "\x00code\x00" + text.strip()
    text = unicodedata.normalize("NFC", text)
    text = text.translate({0x2019: "'", 0x2018: "'",
                           0x201C: '"', 0x201D: '"',
                           0x200C: " "})
    # Cycle D: zero-width space/BOM/word-joiner/soft-hyphen and
    # tatweel are invisible decoration; the same message with or
    # without them must not re-run the model.
    text = text.translate({0x200B: None, 0xFEFF: None,
                           0x2060: None, 0x00AD: None,
                           0x0640: None})
    if fold_arabic:
        text = text.translate({0x064A: "\u06cc", 0x0643: "\u06a9",
                               0x0640: None})
    lines = [" ".join(line.split()) for line in text.strip().split("\n")]
    return "\n".join(lines).strip("\n")


def _chunk_cache_get(text, src, tgt):
    key = (_cache_key_text(text, fold_arabic=True), src, tgt)
    with _translate_cache_lock:
        hit = _chunk_cache.get(key)
        if hit is not None:
            _chunk_cache.move_to_end(key)
        return hit


def _chunk_cache_put(text, src, tgt, value):
    if not value:
        return
    key = (_cache_key_text(text, fold_arabic=True), src, tgt)
    with _translate_cache_lock:
        _chunk_cache[key] = value
        _chunk_cache.move_to_end(key)
        while len(_chunk_cache) > _CHUNK_CACHE_MAX:
            _chunk_cache.popitem(last=False)


_PROFANITY_RE = re.compile(
    r"\b(ass|fuck\w*|shit\w*|bitch\w*|bastard\w*|damn|"
    r"piss\w*|dick\w*|whore\w*)\b", re.I)
_PROFANITY_SRC_RE = re.compile(
    r"(قوڕمساغ|گەواد|حیز|قەحبە|کێر|قون)")


def translate_text(text, src, tgt):
    return _translate_cached(text, src, tgt)[0]


def _translate_cached(text, src, tgt):
    """Return (result, complete); only complete results are cached.

    Cycle D: a partial result (some chunk kept original after a
    fallback failure) must not be cached as a full translation;
    the next identical message retries the failed chunk."""
    # Cycle D: old-Mac/Windows line endings become \n before caching
    # and block splitting; a lone \r used to reach the model raw.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if src == tgt:
        return text, True
    # Audit 2026-12-27 22:45: « » came back as ⁇ from the model.
    # Convert to " before translation; " is a verbatim span below,
    # so quotes are preserved exactly and never reach the model.
    text = normalize_quotes(text)
    key = (_cache_key_text(text), src, tgt)
    with _translate_cache_lock:
        hit = _translate_cache.get(key)
        if hit is not None:
            _translate_cache.move_to_end(key)
            return hit, True
    result, complete = _translate_text_uncached(text, src, tgt)
    # Gemini Batch 28 profanity guardrail: پسوولەکەت لا بمێنێت came
    # back as "you'd have to get your ass kicked". If the English
    # output has profanity the Sorani source never had, drop that
    # clause rather than ship it, and mark the result incomplete.
    if tgt == "en" and result and _PROFANITY_RE.search(result) \
            and not _PROFANITY_SRC_RE.search(text):
        kept = [c for c in re.split(r"(?<=[.!?])\s+", result)
                if not _PROFANITY_RE.search(c)]
        result = " ".join(kept).strip()
        complete = False
    # Audit 2026-12-27 22:50: internal ⟦KTn⟧/⟧ markers must never
    # reach the user, whatever path produced them.
    result = strip_internal_markers(result)
    # Gemini Batch 108: a source sentence ending in '.' lost its
    # final period when the whole sentence matched an idiom row
    # stored without terminal punctuation. Restore it (also ?/!).
    _src_end = text.rstrip()
    if result and _src_end and _src_end[-1] in ".!?؟" \
            and not result.rstrip().endswith((".", "!", "?", '"', "'")):
        result = result.rstrip() + (
            "?" if _src_end[-1] in "?؟" else _src_end[-1])
    if result and complete and len(text) <= 2000:
        with _translate_cache_lock:
            _translate_cache[key] = result
            _translate_cache.move_to_end(key)
            while len(_translate_cache) > _TRANSLATE_CACHE_MAX:
                _translate_cache.popitem(last=False)
    return result, complete


# Spans that must reach the user byte-for-byte, never the model
# (cycle D): fenced/inline code, URLs, emails, Telegram mentions,
# hashtags (#Erbil, #هەولێر -- the model changed their case), a
# markdown link's ](target) (its [text] still translates), and
# structured numbers a user copies exactly: phone, date, time,
# percent, currency amount, long account digits, version. Plain
# small numbers stay with the model (3 -> سێ is natural Sorani);
# the model turned +964 into "+ 964" and 14:30 into ١٤:٣٠.
_VERBATIM_RE = re.compile(
    r"```.*?```"
    # Inline code may wrap one or a few lines (cycle D); bounded
    # so two stray backticks cannot swallow a whole message.
    r"|`[^`\n]{1,120}(?:\n[^`\n]{1,120}){0,4}`"
    # Cycle D: LaTeX math copy exactly; $E = mc^2$ used to lose
    # $E to the $ENV pattern and send the rest to the model.
    # Inline $..$ must carry a math marker (\\ ^ _ { }) so two
    # prices/cashtags in one sentence are never swallowed as math.
    r"|\$\$[^$]{1,500}\$\$"
    r"|\$(?=[^$\n]*[\\^_{}])[^$\n]{1,200}\$"
    r"|\\\([^)\n]{1,200}\\\)"
    r"|\\\[[^\]\n]{1,300}\\\]"
    # Cycle D: structured identifiers copy exactly. Each used to
    # reach the model whole (card, spaced IBAN, 0x wallet, file
    # name, path, $ENV, --flag, HTML tag) or in pieces (UUID tail
    # and MAC middle eaten as numbers/times, DOI prefix cut off).
    r"|\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
    r"|\b0x[0-9a-fA-F]{8,}\b"
    # Cycle D: md5/sha1(git)/sha256/sha512 hex hashes copy
    # exactly (mixed digit+letter, so a plain long word is safe).
    r"|\b(?=[0-9a-fA-F]*\d)(?=[0-9a-fA-F]*[a-fA-F])"
    r"(?:[0-9a-fA-F]{128}|[0-9a-fA-F]{64}|[0-9a-fA-F]{40}|"
    r"[0-9a-fA-F]{32})\b"
    # Cycle D: bech32 bitcoin address copy exactly.
    r"|\bbc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{20,}\b"
    r"|\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b"
    # Cycle D: IPv6 (full, ::-compressed, zone %eth0, bracketed
    # with port, IPv4-mapped tail) copy exactly; it used to reach
    # the model raw. A digit is required so std::vector / a::b
    # prose is never protected, and a bare :: never matches.
    r"|\[(?=[0-9A-Fa-f:.]*\d)(?:"
    r"(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4}){0,6})::"
    r"(?:(?:[0-9A-Fa-f]{1,4}:){0,6}"
    r"(?:[0-9A-Fa-f]{1,4}|(?:\d{1,3}\.){3}\d{1,3}))?"
    r"|::(?:(?:[0-9A-Fa-f]{1,4}:){0,6}"
    r"(?:[0-9A-Fa-f]{1,4}|(?:\d{1,3}\.){3}\d{1,3}))"
    r"|(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}"
    r"|(?:[0-9A-Fa-f]{1,4}:){6}(?:\d{1,3}\.){3}\d{1,3}"
    r")\](?::\d{1,5})?"
    r"|(?<![\w:])(?=[0-9A-Fa-f:.]*\d)(?:"
    r"(?:[0-9A-Fa-f]{1,4}(?::[0-9A-Fa-f]{1,4}){0,6})::"
    r"(?:(?:[0-9A-Fa-f]{1,4}:){0,6}"
    r"(?:[0-9A-Fa-f]{1,4}|(?:\d{1,3}\.){3}\d{1,3}))?"
    r"|::(?:(?:[0-9A-Fa-f]{1,4}:){0,6}"
    r"(?:[0-9A-Fa-f]{1,4}|(?:\d{1,3}\.){3}\d{1,3}))"
    r"|(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}"
    r"|(?:[0-9A-Fa-f]{1,4}:){6}(?:\d{1,3}\.){3}\d{1,3}"
    r")(?:%[\w.-]+)?(?![\w:]|\.\d)"
    r"|\b10\.\d{4,9}/[^\s<>\[\]{}|\\^`\"'«»]+"
    r"|\b97[89](?:-\d+){3,4}\b"
    # Cycle D: arXiv ids (new + old archive form) and ORCID /
    # ISSN with an X check digit copy exactly; each used to split
    # (arXiv: left behind, 0000-0002 protected but -1825-009X not).
    r"|\b(?i:arxiv):\d{4}\.\d{4,5}(?:v\d+)?\b"
    r"|\b(?:(?i:arxiv):)?(?:hep-th|hep-ph|hep-ex|hep-lat|"
    r"astro-ph|cond-mat|quant-ph|gr-qc|nucl-th|nucl-ex|math|"
    r"physics|cs)/\d{7}(?:v\d+)?\b"
    r"|\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b"
    r"|\b\d{4}-\d{3}X\b"
    r"|\b[A-Z]{2}\d{2}(?: [A-Z0-9]{4}){2,7}(?: [A-Z0-9]{1,3})?\b"
    r"|\b(?:\d{4}[ -]){3}\d{4}\b"
    r"|\b\d{4}[ -]\d{6}[ -]\d{5}\b"
    r"|(?:\+\d{1,3}[ -]?)?\(\d{2,4}\)[ -]?\d{3,4}"
    r"(?:[ -]\d{4})?(?:\s?(?:x|ext\.?|extension)\s?\d{1,6})?\b"
    r"|\b(?:UTC|GMT)[+-]\d{1,2}(?::\d{2})?\b"
    # Cycle D: DMS coordinates 36°11'24"N as one span.
    r"|\b\d{1,3}°\d{1,2}'\d{1,2}(?:\.\d+)?[\"″]?\s?[NSEW]\b"
    r"|\b\d+(?:\.\d+)?°\s?[NSEW]\b"
    # Cycle D: the minus of -5°C stays inside the span.
    r"|-?\b\d+(?:\.\d+)?\s?°[CF]\b"
    # Cycle D: rgb()/rgba()/hsl() colours copy exactly.
    r"|\b(?:rgba?|hsla?)\(\s*\d{1,3}%?\s*,\s*\d{1,3}%?\s*,"
    r"\s*\d{1,3}%?(?:\s*,\s*[\d.]+%?)?\s*\)"
    # Cycle D: attached measurement units (70kg, 180cm, 5km)
    # keep their digits like km/h already did; spaced units
    # still translate naturally.
    r"|\b\d+(?:[.,]\d+)?(?:kg|mg|km|cm|mm|ml|lb|oz|ft|yd|mi|ha|"
    r"kwh|kw|mw|gb|mb|tb|kb|hz|khz|mhz|ghz)(?![\w/])"
    r"|\b\d+(?:\.\d+)?\s?(?:km/h|mph)\b"
    r"|[A-Za-z]:(?:\\[^\s<>\[\]{}|\\^`\"'«»]+)+"
    r"|(?<![\w/])/(?:[\w.-]+/)+[\w.-]+"
    r"|~/(?:[\w.-]+/)*[\w.-]+"
    # Cycle D: multi-part archives and more extensions
    # (archive.tar.gz, script.sh, config.yaml, data.db).
    r"|\b[\w-]+\.tar\.(?i:gz|bz2|xz|zst)\b"
    r"|\b[\w-]+\.(?i:pdf|docx?|xlsx?|pptx?|txt|md|csv|json|xml|"
    r"zip|rar|7z|gz|bz2|xz|zst|tar|iso|dmg|msi|deb|rpm|epub|"
    r"png|jpe?g|gif|webp|svg|ico|mp[34]|wav|flac|ogg|opus|mov|"
    r"mkv|avi|webm|apk|exe|sh|bat|py|js|ts|html?|css|ya?ml|toml|"
    r"ini|cfg|conf|env|log|sql|db|sqlite|bak|ttf|otf|woff2?)\b"
    # Cycle D: prerelease/build tail (v2.0.0-beta.1+build5).
    r"|\bv\d+(?:\.\d+){1,3}(?:-[0-9A-Za-z.-]+)?"
    r"(?:\+[0-9A-Za-z.-]+)?\b"
    # Cycle D: same without the v (1.2.3-beta.1+build.5 used to
    # leave -beta.1 for the model) and range operators glued to a
    # version (>=1.2.3, ^1.2.3, ~1.2) copy as one span. The tail
    # is required here so a 4-part IP still matches whole below.
    r"|\b\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+"
    r"(?:\+[0-9A-Za-z.-]+)?|\+[0-9A-Za-z.-]+)\b"
    r"|(?:>=|<=|>|<|=|\^|~)v?\d+\.\d+(?:\.\d+)?"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?\b"
    # Cycle D: cashtag with a class dot ($BRK.B used to split).
    r"|\$[A-Z]{1,5}(?:\.[A-Z]{1,2})?\b"
    r"|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?"
    r"|(?<![\w-])--[a-z][a-z0-9-]*(?:=[^\s]+)?"
    r"|(?<=\s)-[a-zA-Z]\b"
    r"|</?(?i:b|i|u|s|strong|em|a|p|br|div|span|code|pre|ul|ol|li|"
    r"h[1-6]|blockquote|img)(?:\s[^>\n]{0,80})?/?>"
    r"|&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]{2,10});"
    # Markdown structure (cycle D): line markers, bold/strike
    # markers and table pipes stay put; only the text between
    # them translates. A model given "# Hello" or "1. Buy milk"
    # could drop or renumber the marker.
    r"|(?m:^[ \t]*(?:#{1,6}[ \t]+|>[ \t]?|[-*+][ \t]+|"
    r"\d{1,3}[.)][ \t]+))"
    r"|\*\*|\|\||~~|__|\|"
    # Cycle D: footnote [^1] and reference-link [text][1] markers
    # stay put (the link text still translates).
    r"|\[\^[^\]\s]{1,30}\]"
    r"|\[(?=[^\]\n]{1,200}\]\[[^\]\n]{1,60}\])"
    r"|\]\[[^\]\n]{1,60}\]"
    r"|\[(?=[^\]\n]*\]\((?:https?://|www\.))"
    r"|\]\((?:https?://|www\.)[^\s<>\[\]{}|\\^`\"'«»]+"
    r"(?:\s+\"[^\"\n]*\")?\)"
    r"|<https?://[^>\s]+>"
    r"|https?://[^\s<>\[\]{}|\\^`\"'«»]+"
    r"|www\.[^\s<>\[\]{}|\\^`\"'«»]+"
    # Cycle D: bare domain with a known TLD (example.com/path,
    # t.me/name); the TLD list keeps "e.g. this" and ordinary
    # dotted words out.
    r"|(?<![\w@.])[a-z0-9-]+(?:\.[a-z0-9-]+)*\."
    r"(?i:com|net|org|io|me|co|info|biz|gov|edu|krd|iq|de|uk|"
    r"fr|nl|se|no|dk|fi|at|ch|be|es|it|pl|tr|ir|ae|sa|qa|kw|"
    r"ly|eg|jo|lb|sy|app|dev|site|online|news|tv|fm|am|gg|xyz)"
    r"(?:/[^\s<>\[\]{}|\\^`\"'«»]*)?"
    # Cycle D: order #12345, ticket ORD-2026-1234 / COVID-19,
    # flight EK215 copy exactly.
    r"|#\d{4,}\b"
    r"|\b[A-Z]{2,}(?:-\d{1,4}){1,3}\b"
    r"|\b[A-Z]{2}\d{3,4}\b"
    r"|[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
    r"|(?<![\w@])@[A-Za-z0-9_]{3,}"
    r"|(?<![\w#])#(?=\w*[^\W\d_])\w+"
    # Cycle D: local mobile (0750 123 4567) and unspaced
    # international (+9647501234567, whose + used to split off)
    # reach the user exactly, like the spaced international form.
    r"|\+\d{1,3}(?:[ -]\d{2,4}){2,4}"
    r"(?:\s?(?:x|ext\.?|extension)\s?\d{1,6})?\b"
    r"|\+\d{7,15}(?:\s?(?:x|ext\.?|extension)\s?\d{1,6})?\b"
    r"|\b0\d{3}[ -]\d{3}[ -]\d{4}"
    r"(?:\s?(?:x|ext\.?|extension)\s?\d{1,6})?\b"
    # Cycle D: dashed US number 555-123-4567 used to split as a
    # range (555-123 protected, -4567 sent to the model).
    r"|\b(?:1-)?\d{3}-\d{3}-\d{4}"
    r"(?:\s?(?:x|ext\.?|extension)\s?\d{1,6})?\b"
    # ISO datetime as one span; date/time alone still match below.
    r"|\b\d{4}-\d{1,2}-\d{1,2}[T ]\d{1,2}:\d{2}(?::\d{2})?"
    r"(?:Z|[+-]\d{2}:?\d{2})?\b"
    r"|\b\d{4}-\d{1,2}-\d{1,2}\b"
    r"|\b\d{1,2}[/.]\d{1,2}[/.]\d{2,4}\b"
    # 2:30pm / 14:30:05.123: the am/pm and fractional seconds used
    # to fall outside the span and reach the model.
    r"|\b\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?"
    r"(?:\s?[aA][mM]|\s?[pP][mM])?\b"
    r"|[$€£¥₹₽₩₺₴₸₦₱฿₫₪₡₲₵₭₮₼]\s?\d[\d,]*(?:\.\d+)?"
    # Cycle D: suffix amounts (500€, 50¢, 100₹) copy exactly too.
    r"|\b\d[\d,]*(?:\.\d+)?\s?[$€£¥₹₽₩₺¢]"
    # Grouped amounts (50,000 / 1,250.50) and precise decimals
    # (coordinates 36.1901) keep their digits; plain small numbers
    # still translate naturally.
    r"|\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b"
    r"|\b\d+(?:[.,]\d+)?\s?[%٪]"
    # Version/IP with any number of parts: 2.5.1.3 / 192.168.1.1
    # used to leave the last .3/.1 for the model. Cycle D: an
    # IP:port keeps its :8080 tail too.
    r"|\b\d+(?:\.\d+){2,}(?::\d{1,5})?\b"
    # Cycle D: digit ranges (10-20, pages 45-52, ISSN/year
    # 2049-3630), ratio 16:9 and fractions 1/2 keep their digits.
    r"|\b\d{1,4}-\d{1,4}\b"
    r"|\b\d{1,3}:\d{1,3}\b"
    r"|\b\d+/\d+\b"
    r"|\b\d+\.\d{3,}\b"
    r"|\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"
    r"|\b\d{7,}\b"
    # Audit 2026-12-27 22:45: a plain " (from « ») copies exactly;
    # the model turned « » into ⁇.
    r'|"',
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
                if span[-1] == ";" and re.fullmatch(
                        r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]{2,10});",
                        span):
                    break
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


def _batch_translate_chunks(texts, src, tgt):
    """Translate unique cache-missed chunks in a few model batches.

    Returns (values, complete, any_translated): values maps every
    chunk to its translation, or to the original chunk when nothing
    could translate it (complete=False then; never cached as a
    translation). Cycle D: shared by the long-message path and the
    verbatim/idiom fragment path, which used to make one model
    call per fragment -- a 60-link message cost 61 calls."""
    values = {}
    if not texts:
        return values, True, False
    any_translated = False
    engine = get_engine()
    if engine is not None:
        # Similar lengths together: CTranslate2 pads a batch to its
        # longest member, so mixed lengths waste CPU (cycle D).
        ordered = sorted(texts, key=len, reverse=True)
        for start in range(0, len(ordered), 32):  # bound batch memory
            batch = ordered[start:start + 32]
            try:
                done = engine.translate_many(batch, src, tgt)
            except Exception as exc:  # noqa: BLE001
                print(f"[engine] local translate failed: {exc}",
                      flush=True)
                break  # engine down: don't retry it per sub-batch
            for chunk_text, value in zip(batch, done):
                if value:
                    any_translated = True
                    values[chunk_text] = value
                    _chunk_cache_put(chunk_text, src, tgt, value)
    complete = True
    fallback_failures = 0
    for chunk_text in texts:
        if chunk_text in values:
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
            values[chunk_text] = value
            _chunk_cache_put(chunk_text, src, tgt, value)
        else:
            values[chunk_text] = chunk_text
            complete = False
    return values, complete, any_translated


_FRAG_EDGE_RE = re.compile(r"^([\s.؟?!،,؛:…]*)(.*?)([\s.؟?!،,؛:…]*)$",
                           re.DOTALL)


def _fragment_edges(part):
    """(lead, core, trail) of a fragment around a placeholder.

    Audit 2026-12-27 22:50: the fragment after an idiom was
    ". سبەی ..." -- stripping it for translation lost the sentence
    full stop, glued the placeholder to the next sentence
    (⟦KT1⟧Tomorrow) and leaked a stray ⟧. Edge punctuation and
    whitespace belong to the layout, not the model: keep them and
    re-attach them around the translation."""
    m = _FRAG_EDGE_RE.match(part)
    if not m or not m.group(2).strip():
        return "", part.strip(), ""
    return m.group(1), m.group(2).strip(), m.group(3)


def _join_fragment(lead, sub, trail):
    # The translation usually ends with its own sentence mark;
    # don't duplicate the fragment's trailing one, but keep its
    # separating whitespace.
    if trail.strip(" \t\n") and sub.rstrip().endswith(
            (".", "؟", "?", "!", "،", ",", "؛", ";", ":", "…")):
        trail = " " if trail[-1] in " \t" else \
            ("\n" if "\n" in trail else "")
    return lead + sub + trail


def _translate_fragments(fragments, src, tgt):
    """Translate the text fragments around verbatim/idiom spans.

    Returns [(result, complete), ...] in input order. Plain
    single-line fragments share batched model calls (cycle D);
    fragments with their own idioms/links/line breaks keep the
    full recursive pipeline. Raises RuntimeError when plain
    fragments exist but nothing at all could be translated, so
    the user gets the error reply instead of an echo."""
    results = [None] * len(fragments)
    plain = {}  # fragment index -> (chunks, resolved)
    unique = {}
    plain_any = False
    for idx, fragment in enumerate(fragments):
        if not any(c.isalpha() for c in fragment):
            results[idx] = (fragment, True)
            continue
        phrase = phrase_translate(fragment, src, tgt)
        if phrase:
            results[idx] = (phrase, True)
            plain_any = True
            continue
        if (src == "gor" or tgt == "gor" or "\n" in fragment
                or _extract_verbatim(fragment)[1]
                or protect_idioms(fragment, src, tgt)[1]):
            results[idx] = _translate_cached(fragment, src, tgt)
            continue
        chunks = split_sentences(fragment, per_sentence=True)
        resolved = [phrase_translate(c, src, tgt) for c in chunks]
        for i, r in enumerate(resolved):
            if r:
                plain_any = True
            elif not any(c.isalpha() for c in chunks[i]):
                resolved[i] = chunks[i]
            else:
                hit = _chunk_cache_get(chunks[i], src, tgt)
                if hit:
                    resolved[i] = hit
                    plain_any = True
                else:
                    unique.setdefault(chunks[i], []).append((idx, i))
        plain[idx] = (chunks, resolved)
    if unique:
        values, _complete, batch_any = _batch_translate_chunks(
            list(unique), src, tgt)
        plain_any = plain_any or batch_any
        if not plain_any:
            raise RuntimeError("no chunk could be translated")
        for chunk_text, spots in unique.items():
            for idx, i in spots:
                plain[idx][1][i] = values[chunk_text]
    for idx, (_chunks, resolved) in plain.items():
        result = " ".join(c for c in resolved if c)
        if tgt == "ckb":
            result = post_edit_sorani(result)
        # A chunk kept as its original marks the fragment partial.
        complete = all(
            resolved[i] != _chunks[i]
            or not any(c.isalpha() for c in _chunks[i])
            or phrase_translate(_chunks[i], src, tgt) == _chunks[i]
            for i in range(len(_chunks)))
        results[idx] = (result, complete)
    return results


def _latin_punct(result, tgt):
    """Arabic ، ؛ ؟ never belong in Latin-script output (audit
    2026-12-27 22:45: "my dear، thank you" in a long paragraph)."""
    if tgt in ("ckb", "gor", "ar", "fa", "ur", "ps", "he"):
        return result
    result = result.replace("،", ", ").replace("؛", "; ")
    result = result.replace("؟", "?")
    result = re.sub(r"\s+([,.!?;:])", r"\1", result)
    return re.sub(r"([,;])\s+", r"\1 ", result)



_PROPER_KEEP = {"Erbil", "Kurdistan", "Sulaymaniyah", "Kirkuk",
                "Duhok", "Halabja", "Baghdad", "Iraq", "God",
                "Telegram", "GitHub", "Gemini", "English", "Instagram",
                "Google", "Drive", "Bluetooth", "Thunderbolt", "Foley",
                "Kurdish", "Sorani", "January", "February",
                "March", "April", "May", "June", "July", "August",
                "September", "October", "November", "December",
                "Monday", "Tuesday", "Wednesday", "Thursday",
                "Friday", "Saturday", "Sunday"}


def _english_grammar(result):
    """Gemini Batch 1 review, 3 remaining grammar points:
    1. هەرچەندە...بەڵام -> Although only, never Although...but.
    2. No extra comma before that/whether/how in integrated
       clauses ("so slow that", "gut feeling that", "don't know
       whether", "tell me how to..."). A direct question keeps
       its comma ("tell me, how are you?").
    3. A quoted/rhetorical question ends with ? not full stop
       ("can't you see the price is written on it?")."""
    # Gemini Batch 203: fragment joins doubled a function word
    # ("all all the walls are coated in grease"). Collapse only
    # words English never doubles on purpose.
    result = re.sub(r"\b(all|the|a|an|and|of)(\s+)\1\b",
                    r"\1", result, flags=re.I)
    # Gemini Batch 204: Although in one sentence, But opening
    # the next -- keep the contrast as However, never both.
    result = re.sub(
        r"\b((?:Although|Even though|Though)\b[^.!?]*[.!?])"
        r"\s+But\s+", r"\1 However, ", result)
    result = re.sub(r"\b(Although\b[^.!?]*?),\s+but\s+",
                    r"\1, ", result, flags=re.I)
    result = re.sub(r"\b(Although\b[^.!?]*?)\s+but\s+",
                    r"\1, ", result, flags=re.I)
    # Gemini Batch 19: same rule for even though...but.
    result = re.sub(r"\b((?:Even though|even though)\b[^.!?]*?),"
                    r"\s+but\s+", r"\1, ", result)
    result = re.sub(r"\b((?:Even though|even though)\b[^.!?]*?)"
                    r"\s+but\s+", r"\1, ", result)
    # Gemini Batch 38: same rule for though...yet and
    # Although/even though...yet ("though many thought he could
    # not succeed, yet by his deeds..." -> drop the yet).
    result = re.sub(
        r"\b((?:Although|Even though|Though|although|even though|"
        r"though)\b[^.!?]*?),\s+yet\s+", r"\1, ", result)
    result = re.sub(
        r"\b((?:Although|Even though|Though|although|even though|"
        r"though)\b[^.!?]*?)\s+yet\s+", r"\1, ", result)
    result = re.sub(r"\b((?:Though|though)\b[^.!?]*?),\s+but\s+",
                    r"\1, ", result)
    result = re.sub(r"\b((?:Though|though)\b[^.!?]*?)\s+but\s+",
                    r"\1, ", result)
    result = re.sub(r",\s+(that)\s+(?!is\b|was\b)",
                    r" \1 ", result, flags=re.I)
    result = re.sub(r",\s+(whether)\b", r" \1", result, flags=re.I)
    result = re.sub(
        r"\b(know|tell me|show me|explain|wonder|understand|"
        r"remember|forget|decide|check|see|ask(?:ed)?"
        r"(?: me| him| her| them)?),\s+(how)\s+"
        r"(?!are\b|is\b|was\b|were\b|do\b|does\b|did\b|"
        r"can\b|could\b|will\b|would\b)",
        r"\1 \2 ", result, flags=re.I)
    result = re.sub(
        r'"((?:Can\'t|Can|Could|Why|How|What|Where|When|Who|'
        r'Do|Does|Did|Is|Are|Was|Were)\b[^"]*?)\."',
        r'"\1?"', result)
    result = re.sub(r"\b(can't you see [^.!?]*)\.",
                    r"\1?", result, flags=re.I)
    # Gemini Batch 6: no space before a closing quote
    # ('"hello " and' -> '"hello" and'); an opening quote is
    # followed by a letter, so it keeps its preceding space.
    result = re.sub(r'\s+"(?=[\s,.!?;:]|$)', '"', result)
    # Gemini Batch 13: brand names keep their capital.
    result = re.sub(r"\binstagram\b", "Instagram", result,
                    flags=re.I)
    # Gemini Batch 14: Google Drive keeps both capitals.
    result = re.sub(r"\bgoogle drive\b", "Google Drive", result,
                    flags=re.I)
    # Gemini Batch 23: Bluetooth keeps its capital.
    result = re.sub(r"\bbluetooth\b", "Bluetooth", result,
                    flags=re.I)
    # Gemini Batch 83: Thunderbolt keeps its capital, and a
    # placeholder starting with "and" after a translated "and"
    # must not double it ("and and water was dripping").
    result = re.sub(r"\bthunderbolt\b", "Thunderbolt", result,
                    flags=re.I)
    # Gemini Batch 84: Foley keeps its capital.
    result = re.sub(r"\bfoley\b", "Foley", result,
                    flags=re.I)
    # Gemini Batch 204: limiter is not a proper noun.
    result = re.sub(r'(?<=[a-z,;] ")Limiter\b', "limiter", result)
    result = re.sub(r"(?<=[a-z,;] )Limiter\b", "limiter", result)
    result = re.sub(r"\band\s+and\b", "and", result, flags=re.I)
    # Gemini Batch 28: model duplicated a noun with "and"
    # ("heavy snow and snow", "slippery and slippery").
    result = re.sub(r"\b(\w+)\s+and\s+\1\b", r"\1", result,
                    flags=re.I)
    # Gemini Batch 28: comma before a direct quote after a speech
    # verb ("told us \"Don't..." -> 'told us, "Don't...').
    # Gemini Batch 30: same when a time/place phrase sits between
    # the speech verb and the quote ("told me on the first day
    # \"Good driving..." -> 'told me on the first day, "Good...').
    # The intervening phrase must start with a preposition or a
    # time adverb, so a quoted object ("told me the \"truth\"")
    # is never given a comma.
    result = re.sub(
        r"\b(told (?:us|me|him|her|them)"
        r"(?:\s+(?:on|in|at|during|before|after)"
        r"(?:\s+[\w'-]+){0,5}"
        r"|\s+(?:yesterday|today|tomorrow|later|earlier|then|"
        r"now|once|twice|again|finally))?)\s+\"",
        r'\1, "', result, flags=re.I)
    # Gemini Batch 40: same comma when a before/after/when
    # clause sits between the speech verb and the quote
    # ('told us to stop at the factory before we started
    # working "Mud...' -> '...working, "Clay...'). A quoted
    # object has no such clause, so it stays comma-free.
    result = re.sub(
        r"\b((?:told (?:us|me|him|her|them)|said)"
        r"(?:\s+[\w'-]+){0,8}?\s+(?:before|after|when|while)"
        r"(?:\s+[\w'-]+){0,6}?\w+ing)\s+\"",
        r'\1, "', result, flags=re.I)
    return result


def _polish_english(result):
    """Gemini Batch 1: fragment joins leaked Kurdish commas,
    mid-sentence capitals and stray punctuation ("my dear،
    thank you", "the bot It was..."). Normalise Latin output:
    ،؛؟ -> ,;?, no space before punctuation, one space after,
    capitalise sentence starts, lower-case a capitalised common
    word after a comma/semicolon (proper nouns and I keep theirs).
    Only called on paths with no verbatim span, so URLs/code are
    never rewritten."""
    result = _latin_punct(result, "en")
    result = re.sub(r"\s+([,.!?;:])", r"\1", result)
    result = re.sub(r"([,;:])(?=[A-Za-z])", r"\1 ", result)
    result = re.sub(r"([.!?])(?=[A-Z])", r"\1 ", result)
    result = re.sub(r"([.!?])\1+", r"\1", result)
    # Quote spacing (Gemini Batch 3): the old blanket rules ate
    # every space around quotes ('He said "hi" and' ->
    # 'He said"Hi"And'). Walk quotes with parity instead:
    # opening quote keeps a space before it, none after, and
    # capitalises the quoted sentence; closing quote has no
    # space before it and keeps one after before a word.
    chars = list(result)
    out, opening = [], True
    for i, ch in enumerate(chars):
        if ch != '"':
            out.append(ch)
            continue
        if opening:
            while out and out[-1] == " ":
                out.pop()
            if out and (out[-1].isalnum() or out[-1] in ",;:"):
                out.append(" ")
            out.append('"')
            j = i + 1
            while j < len(chars) and chars[j] == " ":
                chars[j] = ""
                j += 1
            # Capitalise only a quoted sentence, not a quoted
            # word mid-sentence ('it is "fine" now').
            prev = out[-2] if len(out) > 1 else ""
            before = "".join(out).rstrip(' "').rsplit(" ", 1)[-1]
            if (not prev or prev in ".!?,;:"
                    or before.lower() in ("said", "asked", "told",
                                          "replied", "shouted",
                                          "whispered", "wrote")) \
                    and j < len(chars) and chars[j].islower():
                chars[j] = chars[j].upper()
        else:
            while out and out[-1] == " ":
                out.pop()
            out.append('"')
            j = i + 1
            if j < len(chars) and chars[j].isalnum():
                out.append(" ")
        opening = not opening
    result = "".join(out)

    def _lower(m):
        word = m.group(2)
        if word in _PROPER_KEEP or word == "I" or word.isupper():
            return m.group(0)
        return m.group(1) + word[0].lower() + word[1:]
    result = re.sub(r"([,;] )([A-Z][a-z]+)", _lower, result)
    # Gemini Batch 4: capitalised common words mid-sentence
    # ("the bot Is slow And The system") and unclosed quotes.
    def _lower_mid(m):
        word = m.group(1)
        if word in _PROPER_KEEP or word == "I" or word.isupper():
            return word
        return word[0].lower() + word[1:]
    result = re.sub(r"(?<=[a-z] )([A-Z][a-z]+)(?=\s|$|[,.!?;:])",
                    _lower_mid, result)
    if result.count('"') % 2 == 1:
        result = result.rstrip() + '"'

    # Opening-quote capitalisation is done in the parity pass
    # above; a closing quote must not capitalise the next word.
    result = re.sub(r'(^|[.!?]\s+)([a-z])',
                    lambda m: m.group(1) + m.group(2).upper(), result)
    result = _english_grammar(result)
    return re.sub(r"[ \t]{2,}", " ", result).strip()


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
    # A quoted phrase («باشە» -> "باشە") must keep its quotes, so it
    # goes through the verbatim path below instead of this shortcut.
    phrase = phrase_translate(text, src, tgt)
    if phrase and '"' in text and '"' not in phrase:
        # Batch 203: «کێرەی گەرم» inside a sentence whose meaning
        # already says "a chaotic mess" -- the quotes are emphasis,
        # not a quoted utterance, so the phrase still wins. Only
        # when every quoted span's own translation (or the span
        # itself, for English tech terms) appears in the meaning,
        # and the text is more than just the quoted span («باشە»
        # alone keeps its quotes via the verbatim path).
        spans = re.findall(r'"([^"]*)"', text)
        outside = re.sub(r'"[^"]*"', " ", text)
        # A long quoted span is an utterance, not emphasis: its
        # quotes must survive (Batch 1 text 5), so only short
        # spans (tech term / idiom, <=4 words) qualify.
        if not any(c.isalpha() for c in outside) or not all(
                len(s.split()) <= 4 and
                ((phrase_translate(s, src, tgt) or s).lower()
                 in phrase.lower()
                 # Hourly 14:43: quoted «بۆت» in a tech sentence
                 # is the bot, not "for you"; a lock saying
                 # "bot" already carries the quoted span.
                 or (s.strip() in ("بۆت", "بۆتەکە")
                     and "bot" in phrase.lower()))
                for s in spans):
            phrase = None
    if phrase:
        if tgt == "en":
            phrase = _english_grammar(phrase)
        return phrase, True
    # Links/code/mentions: translate only the text around them and
    # restore them exactly, after polishing (cycle D).
    protected_text, verbatim = _extract_verbatim(text)
    # Gemini Batch 222: a standalone clock (١١:١٥) is verbatim
    # too, and it used to block this sentence-split path, so the
    # whole multi-sentence text fragmented around quotes/time
    # and the model mangled it ("One per hour. ١١:١٥
    # Refurbished"). Quotes + clock/date spans still split by
    # sentence; each sentence keeps its own verbatim handling.
    # Batch 223: percent (٩٢٪) and two-part dates (١٠/٠٥,
    # ٢٠٢٦/١٢) blocked it the same way -- same class, allowed.
    # Batch 224: temperature (٤°C) blocked it the same way.
    if verbatim and "\n" not in text and all(
            v == '"' or re.fullmatch(
                r"\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?"
                r"(?:\s?[aApP][mM])?"
                r"|\d{4}-\d{1,2}-\d{1,2}"
                r"(?:[T ]\d{1,2}:\d{2}(?::\d{2})?"
                r"(?:Z|[+-]\d{2}:?\d{2})?)?"
                r"|\d{1,2}[/.]\d{1,2}[/.]\d{2,4}"
                r"|\d{1,4}[/.]\d{1,2}(?:[/.]\d{1,4})?"
                r"|٪?\d+(?:[.,]\d+)?٪|٪\d+(?:[.,]\d+)?"
                r"|[+-]?\d+(?:[.,]\d+)?\s?°[CF]?"
                r"|[A-Za-z]{2,}\d+[A-Za-z0-9]*", v)
            for v in verbatim.values()):
        sentences = split_sentences(text, per_sentence=True)
        if len(sentences) > 1:
            out, complete = [], True
            for sentence in sentences:
                sub, sub_complete = _translate_cached(sentence, src, tgt)
                complete = complete and sub_complete
                if sub:
                    sub = sub.strip()
                    end = sentence.rstrip()[-1:]
                    if end in ".؟?!" and not sub.endswith(
                            (".", "?", "!")):
                        sub += "?" if end in "؟?" else end
                    out.append(sub)
            result = " ".join(out)
            if tgt == "en":
                result = _polish_english(result)
            elif tgt == "ckb":
                result = post_edit_sorani(result)
            return result, complete
    if verbatim:
        parts = re.split(
            "(" + "|".join(re.escape(k) for k in verbatim) + ")",
            protected_text)
        # Cycle D: fragments share batched model calls instead of
        # one call per fragment between links/mentions.
        frag_idx = [i for i, part in enumerate(parts)
                    if part not in verbatim
                    and part.strip(" ؟?!.،,؛:\n\t")]
        translated = _translate_fragments(
            [_fragment_edges(parts[i])[1] for i in frag_idx],
            src, tgt)
        by_idx = dict(zip(frag_idx, translated))
        out_parts, complete = [], True
        for i, part in enumerate(parts):
            if part in verbatim:
                out_parts.append(verbatim[part])
            elif i not in by_idx:
                out_parts.append(part)
            else:
                # Keep the part's own edge punctuation/whitespace
                # (sentence marks and breaks around a span).
                lead, _core, trail = _fragment_edges(part)
                sub, sub_complete = by_idx[i]
                complete = complete and sub_complete
                out_parts.append(_join_fragment(lead, sub, trail))
        result = "".join(out_parts).strip()
        if tgt == "en":
            # Only punctuation/case around the restored spans;
            # _polish_english must not rewrite a URL/code span,
            # so apply it per fragment above, not here. Here just
            # drop a stray full stop before a quote and the
            # Kurdish comma (Gemini Batch 1, text 5).
            result = result.replace("،", ",")
            result = re.sub(r'\.\s*"', ' "', result)
            # "…errors" and he thanked me: a conjunction after a
            # closing quote continues the sentence, lower-case.
            result = re.sub(r'" (And|But|So) ',
                            lambda m: '" ' + m.group(1).lower()
                            + " ", result)
            result = re.sub(r'\b(told me|said) "',
                            r'\1, "', result)
            result = re.sub(r'([,;] )([A-Z][a-z]+)',
                            lambda m: m.group(0)
                            if m.group(2) in _PROPER_KEEP
                            or m.group(2) == "I"
                            else m.group(1) + m.group(2)[0].lower()
                            + m.group(2)[1:], result)
            result = _english_grammar(result)
        return result, complete
    if src == "gor" or tgt == "gor":
        return GORANI_NOT_FOUND_NOTE, True
    # Gemini Batch 1: a multi-sentence fragment with idioms used to
    # go through protect_idioms whole, and the model mangled the
    # text around the placeholders sentence by sentence anyway.
    # Translate sentence by sentence (each gets phrase/segment/
    # idiom handling) and join: no sentence is lost or merged.
    if "\n" not in text:
        sentences = split_sentences(text, per_sentence=True)
        if len(sentences) > 1:
            out, complete = [], True
            for sentence in sentences:
                sub, sub_complete = _translate_cached(
                    sentence, src, tgt)
                complete = complete and sub_complete
                if sub:
                    sub = sub.strip()
                    end = sentence.rstrip()[-1:]
                    if end in ".؟?!" and not sub.endswith(
                            (".", "?", "!")):
                        sub += "?" if end in "؟?" else end
                    out.append(sub)
            result = " ".join(out)
            if tgt == "en":
                result = _polish_english(result)
            elif tgt == "ckb":
                result = post_edit_sorani(result)
            return result, complete
    # Cycle B pre-processing: idioms/proverbs become protected
    # placeholders; only the text around them reaches the model, then
    # the real meaning is restored (never word-for-word).
    protected, placeholders = protect_idioms(text, src, tgt)
    if placeholders:
        parts = re.split(
            "(" + "|".join(re.escape(k) for k in placeholders) + ")",
            protected)
        # Cycle D: fragments share batched model calls; each part's
        # own leading/trailing whitespace is kept (line and
        # paragraph breaks around an idiom used to collapse).
        frag_idx = [i for i, part in enumerate(parts)
                    if part not in placeholders
                    and part.strip(" ؟?!.،,؛:\n\t")]
        translated = _translate_fragments(
            [_fragment_edges(parts[i])[1] for i in frag_idx],
            src, tgt)
        by_idx = dict(zip(frag_idx, translated))
        out_parts = []
        complete = True
        for i, part in enumerate(parts):
            if i not in by_idx:
                out_parts.append(part)
            else:
                lead, _core, trail = _fragment_edges(part)
                sub, sub_complete = by_idx[i]
                complete = complete and sub_complete
                out_parts.append(_join_fragment(lead, sub, trail))
        result = restore_idioms("".join(out_parts), placeholders)
        result = re.sub(r"\s+([؟?!.،,؛:])", r"\1", result).strip()
        result = _polish_english(result) if tgt == "en" \
            else _latin_punct(result, tgt)
        if tgt == "ckb":
            result = post_edit_sorani(result)
        return result, complete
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
        chunks = split_sentences(block, per_sentence=True)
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
    if unique:
        # Batched model calls + capped web fallback, shared with
        # the fragment path (cycle D). A chunk nothing could
        # translate keeps its original and marks the result
        # partial, so it is never cached as a full translation.
        values, complete_chunks, batch_any = _batch_translate_chunks(
            list(unique), src, tgt)
        any_translated = any_translated or batch_any
        partial = not complete_chunks
        for chunk_text, spots in unique.items():
            for li, i in spots:
                layout[li][2][i] = values[chunk_text]
    if unique and not any_translated:
        raise RuntimeError("no chunk could be translated")
    out_blocks = [
        item[1] if item[0] == "break"
        else " ".join(c for c in item[2] if c)
        for item in layout
    ]
    result = "".join(out_blocks).strip()
    result = _polish_english(result) if tgt == "en" \
        else _latin_punct(result, tgt)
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
                or "\U0001f3fb" <= nxt <= "\U0001f3ff"
                # Cycle D: subdivision tag flags (England 🏴󠁧󠁢...)
                # and Hangul jungseong/jongseong jamo belong to
                # the grapheme before the cut.
                or "\U000e0020" <= nxt <= "\U000e007f"
                or "\u1160" <= nxt <= "\u11ff"
                or "\ud7b0" <= nxt <= "\ud7ff"):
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
    # Cycle D: reserve room to close/reopen a fenced code block
    # per chunk (below) without passing the limit.
    fence_reserve = 16 if "```" in text and limit > 64 else 0
    limit -= fence_reserve
    # Prefer a natural break, but not so early that chunks get tiny.
    min_cut = min(1000, max(1, limit // 4))
    chunks = []
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    while _utf16_len(text) > limit:
        head = _utf16_prefix(text, limit)
        cut, cut_sep = -1, ""
        for sep in ("\n\n", "\n", " ", "\t", "\u00a0"):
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
            # After a space/tab separator, extra separators are not
            # indentation: a chunk must not start with 1000 spaces.
            text = (rest.lstrip("\n") if "\n" in cut_sep
                    else rest.lstrip(" \t\u00a0"))
        if piece.strip():  # Telegram rejects whitespace-only messages
            chunks.append(piece.strip("\n").rstrip(" \t\u00a0"))
    if text.strip():
        chunks.append(text.strip("\n").rstrip(" \t\u00a0"))
    if fence_reserve:
        # A cut inside a fenced block left one chunk with an
        # unclosed fence and the next with a dangling closer.
        # Close each such chunk and reopen (with its language
        # tag) at the top of the next; content is unchanged.
        fixed, open_fence = [], None
        for i, chunk in enumerate(chunks):
            if open_fence is not None:
                chunk = open_fence + "\n" + chunk
            state = open_fence
            for line in chunk.split("\n"):
                if line.lstrip().startswith("```"):
                    if state is None:
                        tag = line.lstrip()[3:].strip().split()
                        tag = tag[0][:12] if tag else ""
                        state = "```" + tag
                    else:
                        state = None
            if state is not None and i < len(chunks) - 1:
                chunk += "\n```"
            open_fence = state
            fixed.append(chunk)
        chunks = fixed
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
    cmd = re.match(
        r"^/(start|help|lang|auto)(?:@givara_channel_bot)?(?:\s|$)",
        text, flags=re.IGNORECASE)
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
    m = re.match(
        r"^/to(?:@givara_channel_bot)?\s+([A-Za-z]{2,3})(?:\s+(.+))?$",
        text, flags=re.DOTALL | re.IGNORECASE)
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
