"""Versioned, cue-preserving data utilities shared by preparation/validation."""
from __future__ import annotations
import csv
import hashlib
import html
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
VERSION = "vipragsent-data-v1.0"
SEED = 20261201
PRAG = ["implicit", "sarcasm", "irony", "idiom", "code_switch", "mocking"]
FIELDS = PRAG + ["polarity_intended", "emotion"]
POLARITIES = ["negative", "neutral", "positive"]
EMOTIONS = ["enjoyment", "sadness", "anger", "fear", "disgust", "surprise", "other"]

def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def file_sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def read_jsonl(p: Path):
    with p.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)

def write_json(p: Path, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")

def write_jsonl(p: Path, records):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="\n") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False, allow_nan=False) + "\n")

def write_csv(p: Path, fields, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def read_csv(p: Path):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
URL = re.compile(r"(?i)(?:https?://|www\.)[^\s<>]+")
HANDLE = re.compile(r"(?<![\w@])@[\w.]+")
PHONE = re.compile(r"(?<!\w)(?:\+?84[ .-]?|0)(?:[235789][ .-]?)(?:\d[ .-]?){7,9}\d(?!\w)")
ADDRESS = re.compile(r"(?i)\b(?:địa chỉ|đ/c|đc nhà)\s*[:：]\s*[^\n.!?]{5,100}")
CONTROLS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")

def clean_text(value):
    if value is None:
        value = ""
    text = unicodedata.normalize("NFC", html.unescape(str(value)))
    text = re.sub(r"<\s*br\s*/?\s*>", " ", text, flags=re.I)
    text = re.sub(r"</?(?:p|div|span|a)(?:\s[^>]*)?>", " ", text, flags=re.I)
    flags = []
    if CONTROLS.search(text):
        flags.append("control_removed")
    text = CONTROLS.sub("", text)
    for name, pattern, repl in [("email", EMAIL, "[EMAIL]"), ("url", URL, "[URL]"),
                                 ("handle", HANDLE, "[USER]"), ("phone", PHONE, "[PHONE]"),
                                 ("address", ADDRESS, "[ADDRESS]")]:
        if pattern.search(text):
            flags.append(name + "_masked")
            text = pattern.sub(repl, text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text or not re.sub(r"\[(?:EMAIL|URL|USER|PHONE|ADDRESS)\]|[\s.,!?;:\-]", "", text):
        flags.append("empty_or_contact_only")
    if "\ufffd" in text:
        flags.append("invalid_unicode")
    return text, sorted(set(flags))

# Explicitly limited secondary view, never silently replace the primary text.
# No mapping of English, emotion/slang intensifiers, emojis, negation removal or repeated punctuation.
LEXICON = {"ko": "không", "k0": "không", "khum": "không", "hok": "không",
           "đc": "được", "dc": "được", "mik": "mình", "mn": "mọi người"}
def conservative_lexical_view(text):
    return re.sub(r"\b(?:" + "|".join(LEXICON) + r")\b",
                  lambda m: LEXICON[m.group(0).lower()], text, flags=re.I)

def dedup_key(text):
    # Case and whitespace only: punctuation/emoji/diacritics remain semantically meaningful.
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).casefold()).strip()

def leakage_template_key(text):
    """Grouping only, not a gold-label equivalence or a replacement model input."""
    words = re.findall(r'\w+', conservative_lexical_view(dedup_key(text)))
    return ' '.join(words) if len(words) >= 3 else dedup_key(text)

def cue_signature(text):
    # Near-copy candidates with changed polarity/English/emoji cues must NOT be grouped automatically.
    lower = text.casefold()
    words = re.findall(r"\w+", lower)
    neg = tuple(w for w in words if w in {"không", "ko", "k0", "khum", "hok", "chẳng", "chả", "đừng", "chưa"})
    emoji = tuple(re.findall(r"[^\w\s.,!?;:'\"()\[\]/\\=+*<>%-]", text))
    markers = tuple(re.findall(r"[=:;][-^']?[)(\]DPp]+|[!?=)]{2,}", text))
    return neg, emoji, markers

def text_digest(text):
    return sha(text)
