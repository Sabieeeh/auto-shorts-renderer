"""
smart_parser.py — Parser tag markup & heuristik penentuan highlight offline.
═══════════════════════════════════════════════════════════════════════════
PERUBAHAN v2.3 (Smart Context):
  - Filter kata geografis umum (Indonesia, Barat, Kabupaten, Desa)
  - Prioritaskan aksi/kata bahaya (api, merayap, rumbia) ketimbang proper noun biasa
  - Cegah frasa kacau di overlay (mis. "SEBELUMNYA / RIBU SEMBILAN")
═══════════════════════════════════════════════════════════════════════════
"""

import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple

import config as cfg

_TAG_RE = re.compile(r"\[\s*([A-Z_]+)\s*(?::\s*([^\]]*))?\s*\]")
_TAG_STRIP_RE = re.compile(r"\[[^\]]*\]")
_WS_RE = re.compile(r"\s+")

# ── KAMUS KATA ──────────────────────────────────────────────────────────
_GENERIC_WORDS = {
    "zaman", "ketika", "orang", "banyak", "sangat", "bisa", "juga",
    "akan", "masih", "sudah", "telah", "satu", "para", "namun",
    "tetapi", "seperti", "jika", "kalau", "maka", "kini", "saat",
    "ini", "itu", "begitu", "demikian", "memang", "hanya",
    "mereka", "warga", "dalam", "juga", "atau", "oleh", "adalah",
    "malah", "justru", "tetap", "kembali", "lagi", "sekali",
    "sebagian", "besar", "kecil", "hari", "malam", "pagi", "siang",
    "sebelum", "sesudah", "setelah", "kemudian", "lalu", "akhirnya",
    "sekitar", "hampir", "lebih", "kurang", "antara", "melalui",
}

_DATE_WORDS = {
    "januari", "februari", "maret", "april", "mei", "juni", "juli",
    "agustus", "september", "oktober", "november", "desember",
    "senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu",
    "tahun", "bulan", "minggu", "hari", "tanggal",
}

# v2.3: Kata geografis umum yang TIDAK BOLEH jadi hook
_GENERIC_LOCATIONS = {
    "indonesia", "barat", "timur", "tengah", "utara", "selatan",
    "kabupaten", "desa", "kecamatan", "provinsi", "kota", "pulau",
    "kampung", "daerah", "wilayah", "kawasan", "lewat", "menit",
    "pukul", "dua", "ribu", "puluh", "sembilan", "belas",
}

_HOOK_VERBS = {
    "menolak", "melawan", "memilih", "bertahan", "berjuang",
    "menentang", "berhenti", "meminta", "menyerahkan", "menjaga",
    "mengusir", "menutup", "berubah", "hilang", "kehilangan",
    "mempertahankan", "meninggalkan", "mendapatkan", "menuntut",
    "memutuskan", "menetapkan", "membangun", "terbakar", "melalap",
    "memusnahkan", "menghancurkan", "memadamkan", "menyelamatkan",
    "melanda", "menimpa", "meluluhlantakkan", "meratakan",
    "merayap", "menyambar", "membesar", "menghanguskan", "mengamuk",
}

_HOOK_NOUNS = {
    "internet", "sinyal", "ponsel", "modernisasi", "tradisi",
    "adat", "dilema", "konflik", "krisis", "wabah", "kebakaran",
    "banjir", "hutan", "tanah", "budaya", "perubahan",
    "wisatawan", "turis", "pandemi", "virus", "bencana",
    "api", "rumbia", "bambu", "asap", "bara",
    "dapur", "rumah", "keluarga", "petaka", "musibah",
    "tragedi", "korban", "pengungsi",
}

_HOOK_ADJ = {
    "bebas", "terisolasi", "terpencil", "sunyi", "sepi",
    "modern", "kuno", "ketinggalan", "maju", "dilematis",
    "hilang", "lestari", "rusak", "terancam", "terbakar",
    "hangus", "musnah", "porak", "poranda", "luluh", "luluhlantak",
}

_SUBJECT_ALIASES = {
    "kdm": (r"\bkdm\b", r"\bkang\s+dedi\s+mulyadi\b", r"\bdedi\s+mulyadi\b"),
}
_NATURE_PRODUCT_TERMS = {
    "alam", "hutan", "madu", "lebah", "pohon", "sungai", "tanaman",
    "produk", "buah", "bunga", "hewan", "satwa", "gunung", "laut",
}
_TALKING_HEAD_TERMS = {
    "wawancara", "interview", "talking head", "talking-head", "berbicara",
    "bicara ke kamera", "depan kamera", "presenter", "selfie", "memakaikan",
    "memakai atribut", "seragam",
}
_PERSON_NARRATION_TERMS = {
    "wawancara", "interview", "berbicara", "bicara", "menjelaskan",
    "mengatakan", "bercerita", "pernyataan", "tokoh",
}


def clip_match_score(narration: str, clip_label: str, clip_description: str = "") -> int:
    """Score visual relevance while strongly preferring explicitly named subjects."""
    narrative = str(narration or "").lower()
    label = re.sub(r"[_\-.]+", " ", f"{clip_label} {clip_description}").lower()
    query_words = set(re.findall(r"[a-z0-9]{3,}", narrative))
    clip_words = set(re.findall(r"[a-z0-9]{3,}", label))
    score = 3 * len(query_words & clip_words)

    for aliases in _SUBJECT_ALIASES.values():
        mentioned = any(re.search(alias, narrative, re.I) for alias in aliases)
        appears_in_clip = any(re.search(alias, label, re.I) for alias in aliases)
        if mentioned and appears_in_clip:
            score += 24
        elif mentioned:
            score -= 4
        elif appears_in_clip:
            score -= 8

    nature_or_product = any(term in query_words for term in _NATURE_PRODUCT_TERMS)
    talking_head = any(term in label for term in _TALKING_HEAD_TERMS)
    person_relevant = any(term in query_words for term in _PERSON_NARRATION_TERMS)
    topic_relevant = any(term in query_words and term in clip_words for term in _NATURE_PRODUCT_TERMS)
    if nature_or_product and talking_head and not person_relevant and not topic_relevant:
        score -= 14
    return score


def numbered_footage_number(name: str) -> Optional[int]:
    basename = str(name or "").replace("\\", "/").rsplit("/", 1)[-1]
    match = re.match(r"^(\d+)(?:[_\-\s.]|$)", basename)
    if not match:
        return None
    num = int(match.group(1))
    return num if num > 0 else None


def _truncate_words(text: str, max_chars: int) -> str:
    words = str(text or "").split()
    if not words:
        return ""
    result = words[0]
    for w in words[1:]:
        if len(result) + 1 + len(w) > max_chars:
            break
        result += " " + w
    return result



def _pick_anchor_phrase(text_after: str) -> str:
    clean = _TAG_STRIP_RE.sub(" ", str(text_after or ""))
    tokens = re.findall(r"[A-Za-zÀ-ÿ0-9]+", clean)
    if not tokens:
        return ""
    i = 0
    while i < len(tokens) and tokens[i].lower() in cfg.TAG_ANCHOR_STOPWORDS:
        i += 1
    picked = tokens[i:i + cfg.TAG_ANCHOR_MAX_WORDS]
    return " ".join(picked)


def strip_tags(raw_text: str) -> str:
    """Buang tag [..] dan '*', rapikan spasi, tetapi PERTAHANKAN batas baris.

    Setiap baris di transkrip dianggap batas kalimat (selain . ! ? ;), jadi
    newline tidak boleh diratakan menjadi spasi.
    """
    cleaned = _TAG_STRIP_RE.sub(" ", str(raw_text or ""))
    cleaned = cleaned.replace("*", "")
    lines = [_WS_RE.sub(" ", line).strip() for line in re.split(r"[\r\n]+", cleaned)]
    return "\n".join(line for line in lines if line)


def auto_sentence_boundaries(text: str) -> List[str]:
    raw = str(text or "").strip()
    if not raw:
        return []
    parts = re.split(r"(?<=[.!?;…])\s+|\n+", raw)
    return [p.strip() for p in parts if len(p.strip()) > 4]


def _norm_token(token: Any) -> str:
    return re.sub(r"[^\w]", "", str(token or "").lower())


def map_sentences_to_word_ranges(
    sentences: List[str], words: List[Dict[str, Any]],
) -> List[Optional[Tuple[int, int]]]:
    """Petakan tiap kalimat ke rentang indeks kata [start, end) pada `words`.

    Kalimat dan `words` berasal dari teks yang sama, jadi pemetaan utama
    adalah pencocokan token berurutan (tidak terpengaruh koma). Jika tidak
    cocok persis (mis. kalimat pendek dibuang atau narasi diparafrase),
    dicari kemunculan 4 kata pertama ke depan dari kursor. Hasil `None`
    berarti kalimat tidak bisa ditemukan.
    """
    norms = [_norm_token(w.get("n", w.get("w", ""))) for w in words]
    ranges: List[Optional[Tuple[int, int]]] = []
    cursor = 0
    for sentence in sentences:
        tokens = [_norm_token(t) for t in str(sentence or "").split()]
        count = len(tokens)
        if count == 0:
            ranges.append(None)
            continue

        if cursor + count <= len(norms) and norms[cursor:cursor + count] == tokens:
            ranges.append((cursor, cursor + count))
            cursor += count
            continue

        head = tokens[:4]
        start: Optional[int] = None
        for i in range(cursor, len(norms) - len(head) + 1):
            if all(
                norms[i + k] == head[k]
                or (
                    norms[i + k] and head[k]
                    and SequenceMatcher(None, norms[i + k], head[k]).ratio() >= 0.82
                )
                for k in range(len(head))
            ):
                start = i
                break
        if start is None:
            ranges.append(None)
            continue
        ranges.append((start, min(len(norms), start + count)))
        cursor = start + len(head)
    return ranges


def scene_start_times(
    sentences: List[str], words: List[Dict[str, Any]], vo_dur: float,
) -> List[float]:
    """Waktu mulai tiap kalimat/adegan. Adegan pertama selalu t=0.0.

    Adegan ke-k mulai di kata pertama kalimat ke-k; kalimat yang tidak
    ditemukan diinterpolasi di antara tetangganya. Hasil monoton naik.
    """
    count = len(sentences)
    if count == 0:
        return []
    ranges = map_sentences_to_word_ranges(sentences, words)
    starts: List[Optional[float]] = [None] * count
    for i, found in enumerate(ranges):
        if found is not None and 0 <= found[0] < len(words):
            starts[i] = float(words[found[0]]["t0"])
    starts[0] = 0.0

    i = 1
    while i < count:
        if starts[i] is not None:
            i += 1
            continue
        j = i
        while j < count and starts[j] is None:
            j += 1
        left = float(starts[i - 1])
        right = float(starts[j]) if j < count else float(vo_dur)
        for k in range(i, j):
            starts[k] = left + (right - left) * (k - i + 1) / (j - i + 1)
        i = j

    result: List[float] = []
    for value in starts:
        value = min(float(value), float(vo_dur))
        result.append(max(value, result[-1]) if result else 0.0)
    return result


def _is_meaningful_word(w: str) -> bool:
    lw = w.lower()
    return (
        lw not in cfg.TAG_ANCHOR_STOPWORDS
        and lw not in _GENERIC_WORDS
        and lw not in _DATE_WORDS
        and lw not in _GENERIC_LOCATIONS
    )


def _generate_smart_hook(sents: List[str], clean_text: str) -> List[str]:
    first5 = " ".join(sents[:5]) if sents else clean_text[:400]

    # Cari impactful noun & verb DULU sebelum proper noun
    tokens = [
        w.upper() for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", first5)
        if _is_meaningful_word(w)
    ]
    uniq = list(dict.fromkeys(tokens))

    noun_choices = [w for w in uniq if w.lower() in _HOOK_NOUNS]
    verb_choices = [w for w in uniq if w.lower() in _HOOK_VERBS]
    adj_choices = [w for w in uniq if w.lower() in _HOOK_ADJ]

    # Cari proper noun yang BENAR-BENAR spesifik (bukan Indonesia/Barat/Kampung)
    proper = re.findall(
        r"(?<!^)(?<![.!?;]\s)(?<!\n)\b([A-Z][a-z]{3,})\b", first5
    )
    proper = list(dict.fromkeys(
        w.upper() for w in proper if _is_meaningful_word(w)
    ))

    # Line 1: Prioritaskan bahaya/aksi (API, KEBAKARAN) > Proper noun spesifik (CIPALER)
    if noun_choices:
        line1 = noun_choices[0]
    elif proper:
        line1 = proper[0]
    elif verb_choices:
        line1 = verb_choices[0]
    elif uniq:
        line1 = " ".join(uniq[:2])
    else:
        line1 = "DOKUMENTER"

    # Line 2: Adj + Noun atau Verb + Noun
    pool = [w for w in uniq if w != line1]
    pool_noun = [w for w in pool if w.lower() in _HOOK_NOUNS]
    pool_verb = [w for w in pool if w.lower() in _HOOK_VERBS]
    pool_adj = [w for w in pool if w.lower() in _HOOK_ADJ]

    line2_words: List[str] = []
    if pool_verb and pool_noun:
        line2_words = [pool_verb[0], pool_noun[0]]
    elif pool_adj and pool_noun:
        line2_words = [pool_adj[0], pool_noun[0]]
    elif pool_noun and len(pool_noun) >= 2:
        line2_words = pool_noun[:2]
    elif pool_noun:
        line2_words = [pool_noun[0]]
    elif pool_verb:
        line2_words = [pool_verb[0]]

    if not line2_words:
        all_tokens = re.findall(r"[A-Za-zÀ-ÿ]{4,}", clean_text)
        for w in all_tokens:
            lw, uw = w.lower(), w.upper()
            if uw == line1 or not _is_meaningful_word(w):
                continue
            if lw in _HOOK_NOUNS or lw in _HOOK_VERBS or lw in _HOOK_ADJ:
                line2_words.append(uw)
                if len(line2_words) >= 2:
                    break

    if not line2_words:
        line2_words = pool[:2] if pool else ["FAKTA LAPANGAN"]

    line2 = " ".join(line2_words[:2]) if line2_words else "FAKTA LAPANGAN"
    return [line1, line2]


def _generate_smart_topic(sents: List[str], hook_lines: List[str]) -> str:
    first5 = " ".join(sents[:5]) if sents else ""

    tokens = [
        w.upper() for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", first5)
        if _is_meaningful_word(w)
    ]
    uniq = list(dict.fromkeys(tokens))
    noun_choices = [w for w in uniq if w.lower() in _HOOK_NOUNS]

    # Cari proper noun spesifik (Cipaler, Kanekes)
    proper = re.findall(
        r"(?<!^)(?<![.!?;]\s)(?<!\n)\b([A-Z][a-z]{3,})\b", first5
    )
    proper = list(dict.fromkeys(
        w.upper() for w in proper if _is_meaningful_word(w)
    ))

    if noun_choices and proper:
        return f"{noun_choices[0]} {proper[0]}"
    if noun_choices:
        return " ".join(noun_choices[:2])
    if proper:
        return proper[0]
    if hook_lines and hook_lines[0]:
        return hook_lines[0]
    return "DOKUMENTER"


def build_overlay_from_tag(tag_type: str, args_raw: str, anchor: str) -> Optional[Dict[str, Any]]:
    tag_type = (tag_type or "").strip().upper()
    if tag_type not in cfg.TAG_TO_OVERLAY_TYPE or not anchor:
        return None

    parts = [p.strip() for p in str(args_raw or "").split("|")]
    def _get(i: int, default: str = "") -> str:
        return parts[i] if i < len(parts) and parts[i] else default

    ov_type = cfg.TAG_TO_OVERLAY_TYPE[tag_type]
    ov: Dict[str, Any] = {
        "type": ov_type, "trigger": anchor,
        "_from_tag": True, "_tag_type": tag_type,
        "alasan": f"[TAG] {tag_type}",
    }

    if tag_type == "ROTO":
        l1 = _truncate_words(_get(0).upper(), 18)
        l2 = _truncate_words(_get(1).upper(), 18)
        if not l1: return None
        ov["lines"] = [l1] + ([l2] if l2 else [])
        ov["sfx"] = "swipe"

    elif tag_type == "KINETIC":
        kicker = _truncate_words(_get(0).upper(), 20)
        l1 = _truncate_words(_get(1).upper(), 24)
        l2 = _truncate_words(_get(2).upper(), 24)
        if not (l1 or l2): return None
        if kicker and kicker != l1: ov["kicker"] = kicker
        ov["lines"] = [x for x in (l1, l2) if x]
        ov["sfx"] = "thud"

    elif tag_type == "QUOTE":
        badge = _truncate_words(_get(0, "KUTIPAN").upper(), 20)
        text = _truncate_words(_get(1).upper(), 60)
        if not text: return None
        ov["badge"] = badge; ov["text"] = text; ov["sfx"] = "paper"

    elif tag_type == "CHART":
        digits = re.sub(r"\D", "", _get(0, "0"))
        num = int(digits) if digits else 0
        if num <= 0: return None
        ov["prefix"] = "Rp " if re.search(r"\brp\.?\b", args_raw, re.I) else ""
        ov["suffix"] = "%" if "%" in args_raw else ""
        ov["value"] = num; ov["label"] = _truncate_words(_get(1, "DATA").upper(), 24)
        ov["sfx"] = "ding"

    elif tag_type == "CARD":
        value = _truncate_words(_get(1).upper(), 30)
        if not value: return None
        ov["badge"] = _truncate_words(_get(0, "DATA").upper(), 20)
        ov["value"] = value; ov["label"] = _truncate_words(_get(2).upper(), 30)
        ov["sfx"] = "pop"

    elif tag_type == "DRAW":
        shape = _get(0, "circle").lower()
        if shape not in ("circle", "underline", "arrow"): shape = "circle"
        ov["shape"] = shape; ov["label"] = _truncate_words(_get(1).upper(), 24)
        ov["sfx"] = "click"

    elif tag_type == "MAP":
        loc = _truncate_words(_get(0).upper(), 26)
        if not loc: return None
        ov["label"] = loc; ov["kicker"] = "LOKASI"; ov["sfx"] = "swipe"

    return ov


def parse_markup_tags(raw_text: str) -> Dict[str, Any]:
    raw = str(raw_text or "")
    overlays: List[Dict[str, Any]] = []
    hook_lines: List[str] = []
    cta_text: str = ""
    tags_found_set: set = set()
    tag_count = 0

    for m in _TAG_RE.finditer(raw):
        tag_type = (m.group(1) or "").strip().upper()
        if tag_type not in cfg.MARKUP_TAGS: continue
        args_raw = (m.group(2) or "").strip()
        after_text = raw[m.end():]
        after_sentence = re.split(r"(?<=[.!?;…])\s+|[\r\n]+", after_text, maxsplit=1)[0]
        if tag_type == "MAP":
            location = args_raw.split("|", 1)[0].strip()
            clean_sentence = _TAG_STRIP_RE.sub(" ", after_sentence)
            location_pattern = rf"(?<!\w){re.escape(location)}(?!\w)"
            if location and re.search(location_pattern, clean_sentence, re.I):
                anchor = location
            else:
                anchor = _pick_anchor_phrase(after_sentence)
        else:
            anchor = _pick_anchor_phrase(after_text[:240])

        if tag_type == "HOOK":
            parts = [p.strip() for p in args_raw.split("|") if p.strip()]
            if parts: hook_lines = [p.upper() for p in parts[:3]]; tags_found_set.add("HOOK"); tag_count += 1
            continue

        if tag_type == "CTA":
            if args_raw.strip(): cta_text = args_raw.strip().upper(); tags_found_set.add("CTA"); tag_count += 1
            continue

        ov = build_overlay_from_tag(tag_type, args_raw, anchor)
        if ov:
            overlays.append(ov); tags_found_set.add(tag_type); tag_count += 1

    return {
        "has_markup": len(overlays) > 0 or bool(hook_lines) or bool(cta_text),
        "hook_lines": hook_lines, "cta_text": cta_text,
        "overlays": overlays, "tags_found": sorted(tags_found_set), "tag_count": tag_count,
    }


def _build_auto_overlay_for_sentence(sent: str, words_s: List[str], nums: List[str], is_babak: bool, ov_count: int) -> Dict[str, Any]:
    trig = " ".join(re.sub(r"[^a-zA-Z0-9\s]", "", sent.lower()).split()[:4]) or "fakta utama"
    key_phrase = " ".join(w.upper() for w in words_s[:3]) or "FAKTA LAPANGAN"

    if is_babak:
        parts_b = [p.strip() for p in re.split(r"[:.\-–]", sent, maxsplit=1)]
        b_title = _truncate_words(parts_b[0].upper(), 28)
        b_sub = _truncate_words((parts_b[1] if len(parts_b) > 1 and parts_b[1] else key_phrase).upper(), 42)
        return {
            "type": "roto_typo" if ov_count % 2 == 0 else "marker_quote",
            "trigger": trig, "kicker": b_title, "badge": b_title,
            "text": b_sub, "lines": [b_title, _truncate_words(b_sub, 22)],
            "alasan": "Penanda babak dokumenter",
        }

    if nums and not re.search(r"\b(pukul|jam|november|oktober|desember|januari|februari|maret|april|mei|juni|juli|agustus|september|202\d|201\d)\b", sent, re.I):
        raw_n = int(re.sub(r"\D", "", nums[0])) if re.sub(r"\D", "", nums[0]) else 0
        if 1 <= raw_n <= 999_999_999:
            lbl = _truncate_words(" ".join(w.upper() for w in words_s[:2]) or "DATA FAKTA", 24)
            return {
                "type": "stat_counter", "trigger": trig,
                "prefix": "Rp " if re.search(r"\brp\.?\b", sent, re.I) else "",
                "value": raw_n, "suffix": "%" if "%" in sent else "",
                "label": lbl, "alasan": "Statistik atau angka konkret",
            }

    cycle = ["roto_typo", "kinetic_typo", "marker_quote", "camera_beat"]
    chosen = cycle[ov_count % len(cycle)]
    line1 = _truncate_words(" ".join(w.upper() for w in words_s[:2]) or "SOROTAN", 18)
    line2 = _truncate_words(" ".join(w.upper() for w in words_s[2:4]) or key_phrase, 18)

    if chosen == "roto_typo":
        return {"type": "roto_typo", "trigger": trig, "lines": [line1, line2], "alasan": "Sorotan subjek"}
    if chosen == "camera_beat":
        return {"type": "camera_beat", "trigger": trig, "label": _truncate_words(key_phrase, 26), "alasan": "Momen observasi"}
    if chosen == "marker_quote":
        return {
            "type": "marker_quote", "trigger": trig,
            "badge": "FAKTA LAPANGAN", "text": _truncate_words(" ".join(sent.split()[:7]), 46).upper(),
            "alasan": "Kutipan fakta penting",
        }
    return {
        "type": "kinetic_typo", "trigger": trig,
        "kicker": _truncate_words(line1 if line1 != line2 else "SOROTAN", 20),
        "lines": [line1, line2], "alasan": "Penekanan poin",
    }


def extract_highlights_offline(text: str) -> Dict[str, Any]:
    clean = strip_tags(text)
    sents = auto_sentence_boundaries(clean) or [clean or "Dokumentasi lapangan"]

    total_words = sum(len(s.split()) for s in sents) or 1
    est_dur = total_words / 2.6
    max_ov_cap = min(cfg.OVERLAY_MAX - 2, max(4, int(est_dur / 32.0))) if cfg.IS_LONG else min(cfg.OVERLAY_MAX - 2, 5)
    min_sent_gap = max(3, len(sents) // max(max_ov_cap, 1))
    safe_start = min(3, max(1, len(sents) // 12))
    safe_end = max(safe_start + 1, len(sents) - min(3, max(1, len(sents) // 12)))

    scenes, facts, kws = [], [], []
    last_ov_idx = -min_sent_gap
    ov_count = 0

    for idx, s in enumerate(sents, 1):
        words_s = [w for w in re.findall(r"[a-zA-ZÀ-ÿ]{4,}", s) if w.lower() not in cfg.TAG_ANCHOR_STOPWORDS]
        kws.append(" ".join(words_s[:3]).lower() or "dokumentasi lapangan")

        nums = re.findall(r"\b\d{1,3}(?:[.,]\d{3})*\b", s)
        is_babak = bool(re.match(r"^(?:babak|bagian)\s+(?:\d+|[ivx]+)\b", s.strip(), re.I))
        has_entity = bool(re.search(r"\b(baduy|pikukuh|kanekes|kebakaran|mitigasi|leuit|lumbung|rumbia|jaro|puun|adat|larangan|bantuan|hutan|desa|warga|pemerintah|tanah|ekonomi|budaya|api)\b", s, re.I))

        skor = 5 if (is_babak or nums or "?" in s) else (4 if (has_entity and len(words_s) >= 3) else 2)
        if nums or is_babak: facts.append(s[:110])

        ov = None
        if skor >= 4 and (safe_start < idx <= safe_end or len(sents) <= 5) and (idx - last_ov_idx) >= min_sent_gap and ov_count < max_ov_cap:
            ov = _build_auto_overlay_for_sentence(s, words_s, nums, is_babak, ov_count)
            last_ov_idx = idx; ov_count += 1

        scenes.append({"narasi": s, "visual_literal": f"Rekaman nyata: {kws[-1]}", "keyword_cari": kws[-1], "skor_penting": skor, "overlay": ov})

    if not any(sc["overlay"] for sc in scenes) and scenes:
        target_i = min(len(scenes) - 1, max(0, len(scenes) // 3))
        scenes[target_i]["skor_penting"] = 5
        scenes[target_i]["overlay"] = _build_auto_overlay_for_sentence(scenes[target_i]["narasi"], [w for w in re.findall(r"[a-zA-ZÀ-ÿ]{4,}", scenes[target_i]["narasi"]) if w.lower() not in cfg.TAG_ANCHOR_STOPWORDS], [], False, 0)

    hook = _generate_smart_hook(sents, clean)
    topic = _generate_smart_topic(sents, hook)
    cta = next((s for s in reversed(sents) if "?" in s), "Bagaimana pendapat Anda tentang hal ini?")

    return {
        "theme": cfg.DEFAULT_THEME, "topic": topic, "hook_lines": hook,
        "fakta_konkret": facts[:4] or sents[:3], "cta_pertanyaan": cta,
        "keywords": list(dict.fromkeys(kws))[:8], "scenes": scenes,
    }


def merge_with_tags(auto_plan: Dict[str, Any], parsed_tags: Dict[str, Any]) -> Dict[str, Any]:
    if not parsed_tags.get("has_markup"):
        result = dict(auto_plan); result.setdefault("overlays", _overlays_from_scenes(auto_plan))
        result["plan_source"] = "auto"; result["markup_tags_found"] = []
        return result

    merged = dict(auto_plan)
    if parsed_tags.get("hook_lines"): merged["hook_lines"] = list(parsed_tags["hook_lines"])
    if parsed_tags.get("cta_text"): merged["cta_pertanyaan"] = parsed_tags["cta_text"]

    # Dedupe per (trigger, jenis tag): tag berdampingan seperti
    # "[KINETIC: ..] [MAP: ..]" memakai anchor yang sama dan keduanya harus lolos.
    seen_triggers: set = set()
    seen_keys: set = set()
    tag_ovs: List[Dict[str, Any]] = []
    for ov in parsed_tags.get("overlays", []):
        trig = (ov.get("trigger") or "").strip().lower()
        key = (trig, str(ov.get("_tag_type") or ov.get("type") or ""))
        if not trig or key in seen_keys: continue
        seen_keys.add(key)
        seen_triggers.add(trig)
        ov_copy = dict(ov); ov_copy["_fixed"] = True; tag_ovs.append(ov_copy)

    auto_ovs = _overlays_from_scenes(merged)
    kept_auto = [ov for ov in auto_ovs if (ov.get("trigger") or "").strip().lower() not in seen_triggers]

    merged["overlays"] = tag_ovs + kept_auto
    merged["plan_source"] = "markup" if tag_ovs else "auto"
    merged["markup_tags_found"] = list(parsed_tags.get("tags_found", []))
    return merged


def _overlays_from_scenes(plan: Dict[str, Any]) -> List[Dict[str, Any]]:
    if plan.get("overlays"): return list(plan["overlays"])
    return [sc["overlay"] for sc in plan.get("scenes", []) if isinstance(sc.get("overlay"), dict) and sc["overlay"].get("type")]


def sync_overlays_for_plan(
    overlays: List[Dict[str, Any]],
    words: List[Dict[str, Any]],
    vo_dur: float,
    min_gap: Optional[float] = None,
    has_hook: bool = True,
    has_cta: bool = True,
    dropped_overlays: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    min_duration = 3.8
    gap = cfg.OVERLAY_MIN_GAP if min_gap is None else float(min_gap)
    frame_gap = 6 / cfg.FPS
    if dropped_overlays is not None:
        dropped_overlays.clear()

    def normalize(word: str) -> str:
        return re.sub(r"[^\w]", "", str(word).lower())

    sentence_ranges: Dict[Any, Tuple[int, int]] = {}
    sentence_order: List[Any] = []
    for index, word in enumerate(words):
        sentence = word.get("s", word.get("u", 0))
        if sentence not in sentence_ranges:
            sentence_order.append(sentence)
            sentence_ranges[sentence] = (index, index + 1)
        else:
            sentence_ranges[sentence] = (sentence_ranges[sentence][0], index + 1)

    def drop(overlay: Dict[str, Any], reason: str) -> None:
        if dropped_overlays is not None:
            dropped_overlays.append({**overlay, "drop_reason": reason})

    scheduled: List[Dict[str, Any]] = []
    for overlay in overlays:
        trigger = [normalize(token) for token in str(overlay.get("trigger") or "").split()]
        trigger = [token for token in trigger if token]
        if not trigger:
            drop(overlay, "empty_trigger")
            continue

        match_index: Optional[int] = None
        for i in range(len(words) - len(trigger) + 1):
            if all(
                SequenceMatcher(
                    None,
                    normalize(words[i + offset].get("n", words[i + offset].get("w", ""))),
                    token,
                ).ratio() >= 0.82
                or normalize(words[i + offset].get("n", words[i + offset].get("w", ""))) == token
                for offset, token in enumerate(trigger)
            ):
                match_index = i
                break
        if match_index is None:
            drop(overlay, "trigger_not_found")
            continue

        match = words[match_index]
        sentence = match.get("s", match.get("u", 0))
        next_sentence_start: Optional[float] = None
        if sentence in sentence_ranges:
            first, stop = sentence_ranges[sentence]
            sentence_start = float(words[first]["t0"])
            sentence_end = float(words[stop - 1]["t1"])
            sentence_position = sentence_order.index(sentence)
            if sentence_position + 1 < len(sentence_order):
                next_first, _ = sentence_ranges[sentence_order[sentence_position + 1]]
                next_sentence_start = float(words[next_first]["t0"])
        else:
            sentence_start = float(match["t0"])
            sentence_end = float(match.get("t1", sentence_start))

        is_fixed = bool(overlay.get("_fixed"))
        if has_hook and sentence_start < 3.2 and not is_fixed:
            drop(overlay, "inside_hook")
            continue
        if has_cta and vo_dur > 8.0 and sentence_start > vo_dur - 3.2:
            drop(overlay, "inside_cta")
            continue

        item = dict(overlay)
        item["t0"] = max(sentence_start, 3.2) if has_hook and is_fixed else sentence_start
        item["_sentence_end"] = sentence_end
        item["_next_sentence_start"] = next_sentence_start
        item["_sync_dur"] = max(min_duration, sentence_end - item["t0"] - 0.2)
        scheduled.append(item)

    scheduled.sort(key=lambda item: item["t0"])
    fixed = [item for item in scheduled if item.get("_fixed")]
    automatic = [item for item in scheduled if not item.get("_fixed")]

    def clashes(first: Dict[str, Any], second: Dict[str, Any]) -> bool:
        first_end = first["t0"] + first["_sync_dur"]
        second_end = second["t0"] + second["_sync_dur"]
        required_gap = frame_gap if first.get("_fixed") and second.get("_fixed") else gap
        return first["t0"] < second_end + required_gap and second["t0"] < first_end + required_gap

    kept: List[Dict[str, Any]] = []
    for item in fixed:
        for existing in kept:
            if clashes(item, existing):
                item["t0"] = max(
                    item["t0"],
                    existing["t0"] + existing["_sync_dur"] + frame_gap,
                )
        item["_sync_dur"] = max(
            min_duration,
            item["_sentence_end"] - item["t0"] - 0.2,
        )
        if item["t0"] + item["_sync_dur"] > vo_dur:
            drop(item, "insufficient_voice_duration")
            continue
        kept.append(item)

    for item in automatic:
        if not any(clashes(item, existing) for existing in kept):
            kept.append(item)
        else:
            drop(item, "overlaps_existing_overlay")

    kept.sort(key=lambda item: item["t0"])
    result: List[Dict[str, Any]] = []
    for index, item in enumerate(kept):
        sentence_start = item["t0"]
        overlay_end = max(sentence_start + min_duration, item["_sentence_end"] - 0.2)
        end_limit = vo_dur
        if item["_next_sentence_start"] is not None:
            end_limit = min(end_limit, item["_next_sentence_start"] - 0.15)
        if index + 1 < len(kept):
            end_limit = min(end_limit, kept[index + 1]["t0"] - 0.15)
        if has_cta and vo_dur > 8.0:
            end_limit = min(end_limit, vo_dur - 3.2)

        if item.get("_fixed"):
            overlay_end = sentence_start + item["_sync_dur"]
        else:
            overlay_end = min(overlay_end, end_limit)
        has_cta_boundary = has_cta and vo_dur > 8.0 and sentence_start < vo_dur - 3.2
        has_next_boundary = (
            item["_next_sentence_start"] is not None
            or index + 1 < len(kept)
            or has_cta_boundary
        )
        if has_next_boundary and overlay_end < sentence_start + min_duration:
            drop(item, "below_minimum_duration")
            continue
        item["t1"] = overlay_end
        item.pop("_sentence_end")
        item.pop("_next_sentence_start")
        item.pop("_sync_dur")
        for entry in item.get("items", []):
            if "abs" in entry:
                entry["_t"] = max(0.0, entry["abs"] - item["t0"])
        result.append(item)

    return result