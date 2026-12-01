"""
transcript_check.py — Pemeriksa transkrip & footage (peringatan dini).

Dipanggil dari main.py SEBELUM Whisper berjalan. Hanya memberi peringatan ke
Telegram; TIDAK menghentikan pipeline. Aturan mengikuti panduan Gem Gemini:
  - Shorts: 9 kalimat, 10-16 kata/kalimat, total 100-130 kata
  - angka/simbol ditulis seperti diucapkan (tanpa digit di teks yang dibaca)
  - tag overlay valid, 4-6 buah, tidak di kalimat pertama/terakhir, berjarak
  - kecepatan bicara masuk akal (deteksi transkrip != audio)
  - footage: jumlah, penamaan (mode urut vs kata kunci), klip terlalu pendek
"""

import html
import os
import re
from typing import Any, Dict, List, Optional

_TERMINAL = ".!?…;"
_VIDEO_EXT = (".mp4", ".mov")
_IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")
_WORD_RE = re.compile(r"[A-Za-zÀ-ÿ0-9]+")
_SYMBOL_RE = re.compile(r"[%&@#$€£=+/\\()\[\]{}<>_~^|]|\bRp\b", re.I)
_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")

MIN_CLIP_SEC = 2.8  # klip video lebih pendek dari ini tidak akan terpakai renderer


def _sample(items: List[str], n: int = 5) -> str:
    items = [html.escape(str(x)) for x in items]
    more = f" (+{len(items) - n} lagi)" if len(items) > n else ""
    return ", ".join(items[:n]) + more


def _check_transcript(raw: str, vo_dur: float, plan_mode: str,
                      errors: List[str], warns: List[str], infos: List[str]) -> None:
    import config as cfg
    import smart_parser as sp

    clean = sp.strip_tags(raw)
    if not clean:
        errors.append("Transkrip kosong setelah tag dibuang.")
        return

    short = plan_mode == "SHORT"
    sents = sp.auto_sentence_boundaries(clean)
    n_sent = len(sents)
    wc = [len(_WORD_RE.findall(s)) for s in sents]
    total = sum(wc)

    # ── 1. Struktur kalimat ────────────────────────────────────────────
    if short and n_sent != 9:
        warns.append(f"Jumlah kalimat <b>{n_sent}</b>, aturan Shorts adalah 9.")
    if short:
        bad = [f"{i} ({c} kata)" for i, c in enumerate(wc, 1) if c < 8 or c > 18]
        if bad:
            warns.append(f"Panjang kalimat di luar 8-18 kata (target 10-16): {_sample(bad)}.")
        if total < 95 or total > 135:
            warns.append(f"Total <b>{total}</b> kata, target 100-130.")
    if clean and clean[-1] not in _TERMINAL + "\"'":
        warns.append("Kalimat terakhir tidak diakhiri tanda baca (. ? !).")

    dup = []
    prev = ""
    for i, s in enumerate(sents, 1):
        m = _WORD_RE.search(s)
        first = m.group(0).lower() if m else ""
        if first and first == prev:
            dup.append(str(i))
        prev = first
    if dup:
        warns.append(f"Kalimat berurutan diawali kata yang sama: nomor {_sample(dup)}.")

    # ── 2. Angka & simbol di teks yang dibaca ──────────────────────────
    digits = re.findall(r"\d[\d.,]*", clean)
    if digits:
        errors.append(
            f"Ada digit di teks yang dibaca ({_sample(digits)}). Tulis seperti diucapkan, "
            f"mis. \"empat puluh empat\". Whisper tidak bisa menyelaraskan digit."
        )
    syms = _SYMBOL_RE.findall(clean) + _EMOJI_RE.findall(clean)
    if syms:
        errors.append(f"Ada simbol/emoji di teks yang dibaca: {_sample(sorted(set(syms)))}.")

    # ── 3. Tag overlay ─────────────────────────────────────────────────
    n_ov = 0
    n_roto = 0
    idxs: List[int] = []
    for m in sp._TAG_RE.finditer(raw):
        ttype = (m.group(1) or "").strip().upper()
        args = (m.group(2) or "").strip()
        label = f"[{ttype}{': ' + args[:30] if args else ''}]"
        if ttype not in cfg.MARKUP_TAGS:
            errors.append(f"Tag <code>{html.escape(label)}</code> tidak dikenal, akan diabaikan.")
            continue
        if ttype in ("HOOK", "CTA"):
            if not args:
                errors.append(f"Tag <code>[{ttype}]</code> kosong.")
            continue

        anchor = sp._pick_anchor_phrase(raw[m.end():m.end() + 240])
        ov = sp.build_overlay_from_tag(ttype, args, anchor)
        if ov is None:
            errors.append(
                f"Tag <code>{html.escape(label)}</code> tidak menghasilkan overlay "
                f"(argumen kosong/salah format, atau tidak ada kata sesudahnya)."
            )
            continue
        if re.search(r"\d", anchor):
            errors.append(
                f"Tag <code>{html.escape(label)}</code>: kata pemicu sesudahnya berisi digit "
                f"(<i>{html.escape(anchor)}</i>), tidak akan ketemu di VO."
            )

        n_ov += 1
        n_roto += ttype == "ROTO"
        prefix = sp.strip_tags(raw[:m.start()])
        idx = len(re.findall(r"[.!?…;]", prefix))
        idxs.append(idx)
        if prefix.rstrip() and prefix.rstrip()[-1] not in _TERMINAL:
            warns.append(f"Tag <code>{html.escape(label)}</code> di tengah kalimat; taruh di awal kalimat.")
        if n_sent and (idx == 0 or idx >= n_sent - 1):
            warns.append(f"Tag <code>{html.escape(label)}</code> di kalimat {'pertama' if idx == 0 else 'terakhir'}.")

    if n_ov > 6 or (short and 0 < n_ov < 4):
        warns.append(f"Ada <b>{n_ov}</b> tag overlay, target 4-6.")
    if n_roto > 1:
        warns.append(f"Ada {n_roto} tag ROTO; render roto berat, pakai maksimal 1.")
    idxs.sort()
    close = [f"{a + 1} dan {b + 1}" for a, b in zip(idxs, idxs[1:]) if b - a < 2]
    if close:
        warns.append(f"Tag overlay terlalu rapat (kalimat {_sample(close)}); jarak kurang dari 5 dtk akan dibuang.")
    if n_ov == 0:
        infos.append("Tanpa tag overlay: overlay disusun otomatis oleh planner.")

    # ── 4. Kecepatan bicara & durasi ───────────────────────────────────
    if vo_dur and vo_dur > 0 and total:
        rate = total / vo_dur
        infos.append(f"{total} kata, VO {vo_dur:.1f} dtk ({rate:.1f} kata/dtk), mode {plan_mode}.")
        if rate < 1.8 or rate > 4.0:
            errors.append(
                f"Kecepatan bicara {rate:.1f} kata/dtk tidak wajar (normal sekitar 2-3,5). "
                f"Transkrip kemungkinan TIDAK sama dengan audio VO (ada kata hilang/lebih)."
            )
    if short and vo_dur and vo_dur > 60:
        warns.append(f"VO {vo_dur:.0f} dtk mendekati batas Shorts 75 dtk; lewat itu video berubah jadi LONG.")


def _check_footage(proj_dir: str, n_sent: int, plan_mode: str,
                   errors: List[str], warns: List[str], infos: List[str]) -> None:
    names = [f for f in os.listdir(proj_dir)
             if f.lower().endswith(_VIDEO_EXT + _IMAGE_EXT)
             and not f.lower().startswith(("output_", "short_", "long_"))]
    if not names:
        errors.append("Tidak ada footage (mp4/mov/jpg/png/webp) di folder.")
        return

    own = [f for f in names if not f.lower().startswith("pixabay_")]
    stock = [f for f in names if f.lower().startswith("pixabay_")]
    vids = [f for f in own if f.lower().endswith(_VIDEO_EXT)]
    infos.append(f"Footage sendiri: {len(own)} ({len(vids)} video, {len(own) - len(vids)} foto)"
                 + (f"; stok Pixabay: {len(stock)}" if stock else "") + ".")

    if stock and len(own) >= 3:
        warns.append(f"Ada {len(stock)} klip stok <code>pixabay_*</code> di folder dari run sebelumnya; "
                     f"hapus dari Drive bila tidak ingin dipakai.")
    if plan_mode == "SHORT" and n_sent and len(own) < n_sent:
        warns.append(f"Footage sendiri {len(own)} lebih sedikit dari {n_sent} kalimat; klip akan banyak diulang.")

    seq = sum(1 for f in names if re.match(r"^\d{2,3}_", f))
    if seq >= max(3, int(len(names) * 0.7)):
        if os.environ.get("USE_API", "").strip().lower() in ("1", "true", "yes", "on"):
            infos.append("Nama file bernomor, tapi USE_API aktif: pencocokan pakai Claude (dari nama file).")
        else:
            infos.append("Nama file bernomor + API mati = <b>Mode Urut</b>: adegan ke-n memakai klip ke-n, "
                         "isi klip tidak dilihat. Hapus awalan nomor jika ingin cocok per kata kunci.")

    short_clips: List[str] = []
    try:
        from audio_utils import probe
        for f in vids[:40]:
            try:
                d = float(probe(os.path.join(proj_dir, f)).get("dur", 0.0) or 0.0)
            except Exception:
                continue
            if 0 < d < MIN_CLIP_SEC:
                short_clips.append(f"{f} ({d:.1f}s)")
    except Exception:
        pass
    if short_clips:
        warns.append(f"Klip lebih pendek dari {MIN_CLIP_SEC} dtk tidak akan terpakai: {_sample(short_clips, 4)}.")


def run_checks(raw_text: str, vo_dur: float, plan_mode: str,
               proj_dir: Optional[str] = None) -> Dict[str, Any]:
    errors: List[str] = []
    warns: List[str] = []
    infos: List[str] = []
    n_sent = 0
    try:
        _check_transcript(str(raw_text or ""), float(vo_dur or 0.0), plan_mode, errors, warns, infos)
        import smart_parser as sp
        n_sent = len(sp.auto_sentence_boundaries(sp.strip_tags(str(raw_text or ""))))
    except Exception as e:  # pemeriksa tidak boleh menjatuhkan pipeline
        infos.append(f"Pemeriksa transkrip gagal dijalankan: {type(e).__name__}: {str(e)[:100]}")
    if proj_dir and os.path.isdir(proj_dir):
        try:
            _check_footage(proj_dir, n_sent, plan_mode, errors, warns, infos)
        except Exception as e:
            infos.append(f"Pemeriksa footage gagal dijalankan: {type(e).__name__}: {str(e)[:100]}")
    return {"errors": errors, "warnings": warns, "info": infos}


def format_report(res: Dict[str, Any], folder_name: str = "") -> str:
    e, w, i = res["errors"], res["warnings"], res["info"]
    head = f"🔎 <b>CEK TRANSKRIP &amp; FOOTAGE</b> <code>{html.escape(folder_name)}</code>"
    if not e and not w:
        status = "✅ Lolos, tidak ada masalah ditemukan."
    elif e:
        status = f"❌ {len(e)} masalah serius, {len(w)} peringatan. Perbaiki lalu jalankan <code>/render</code> lagi sebelum menyetujui."
    else:
        status = f"⚠️ {len(w)} peringatan (tidak fatal)."
    lines = [head, status]
    if e:
        lines += ["", "<b>❌ Perlu diperbaiki</b>"] + [f"• {x}" for x in e]
    if w:
        lines += ["", "<b>⚠️ Peringatan</b>"] + [f"• {x}" for x in w]
    if i:
        lines += ["", "<b>ℹ️ Info</b>"] + [f"• {x}" for x in i]
    return "\n".join(lines)
