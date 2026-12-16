import os
import json
import time

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


# Bisa diganti tanpa ubah kode: GEMINI_MODELS="model-a,model-b"
DEFAULT_MODELS = ("gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")

REQUIRED_PROPS = {
    "HookOpener": ("headline",),
    "StatCallout": ("targetNumber", "headline"),
    "FramedMediaCard": (),
    "TimelineProgression": ("steps",),
    "DocumentHighlighter": ("highlightedText",),
    "KineticKeywordWall": ("keywords",),
    "EditorialQuote": ("quote",),
    "SplitComparison": ("topTitle", "bottomTitle"),
    "SoftProductSpotlight": ("productName",),
}

IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp")


def _clean_words(words) -> list[dict]:
    """Buang entri Whisper yang rusak (tanpa kata atau waktu)."""
    cleaned = []
    for w in words or []:
        try:
            item = {**w, "word": str(w["word"]), "start": float(w["start"]), "end": float(w["end"])}
        except (KeyError, TypeError, ValueError):
            continue
        if item["word"].strip():
            cleaned.append(item)
    return cleaned


def _split_into_sentences(whisper_words: list[dict]) -> list[dict]:
    """Kelompokkan kata Whisper menjadi kalimat utuh berdasarkan tanda baca akhir."""
    sentences, cur = [], []

    def flush():
        sentences.append({
            "start": float(cur[0]["start"]),
            "end": float(cur[-1]["end"]),
            "text": " ".join(x["word"].strip() for x in cur),
        })
        cur.clear()

    for w in whisper_words:
        cur.append(w)
        if str(w.get("word", "")).strip().endswith((".", "!", "?")):
            flush()
    if cur:
        flush()
    return sentences


def _trim_clean(text: str, max_len: int = 68) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len].rsplit(" ", 1)[0].rstrip(",.;:") + "..."


def _build_smart_modular_fallback(
    whisper_words: list[dict],
    available_brolls: list[str],
    topic_context: str,
    plan_hints: dict | None = None,
) -> list[dict]:
    """Fallback berbasis kalimat utuh tanpa duplikasi komponen khusus."""
    dur = round(float(whisper_words[-1]["end"]), 3) if whisper_words else 30.0
    hints = plan_hints or {}
    hook_lines = hints.get("hook_lines") or [topic_context.upper(), "BACA TANDA ALAM"]
    cta_text = hints.get("cta_text") or "Cek perlengkapan di keranjang kiri bawah"

    sentences = _split_into_sentences(whisper_words)
    if not sentences:
        sentences = [{"start": 0.0, "end": dur, "text": topic_context}]

    scenes, used = [], set()

    def add(i, component, s_t, e_t, sfx, volume, delay, props):
        scenes.append({
            "id": f"scene_{i+1:02d}",
            "component": component,
            "start_sec": s_t,
            "end_sec": e_t,
            "sfx": {"file": f"sfx/{sfx}.wav", "volume": volume, "delay_frames": delay},
            "props": props,
        })

    for i, sent in enumerate(sentences):
        s_t = 0.0 if i == 0 else round(sentences[i - 1]["end"], 3)
        e_t = dur if i == len(sentences) - 1 else round(sent["end"], 3)
        # broll pertama hanya untuk scene pembuka
        if not available_brolls:
            b_src = ""
        elif i == 0 or len(available_brolls) == 1:
            b_src = available_brolls[0]
        else:
            b_src = available_brolls[1 + (i - 1) % (len(available_brolls) - 1)]
        text = sent["text"]
        low = text.lower()

        if i == 0:
            add(i, "HookOpener", s_t, e_t, "hit_deep", 0.28, 1, {
                "badge": "PERINGATAN ALAM",
                "headline": hook_lines[0],
                "subheadline": hook_lines[1] if len(hook_lines) > 1 else "Kenali tanda bahaya sebelum terlambat",
                "bgVideoSrc": b_src,
            })
        elif i == len(sentences) - 1:
            add(i, "SoftProductSpotlight", s_t, e_t, "chime_soft", 0.22, 2, {
                "badge": "PERLENGKAPAN TREKKING",
                "productName": "Dry Bag & Sandal Gunung",
                "benefitLine": "Aman dari air bah & anti selip di batu basah",
                "ctaHint": cta_text,
                "bgVideoSrc": b_src,
            })
        elif "pikukuh" in low and "DocumentHighlighter" not in used:
            used.add("DocumentHighlighter")
            add(i, "DocumentHighlighter", s_t, e_t, "marker_swipe", 0.24, 4, {
                "sourceTitle": "HUKUM ADAT PIKUKUH BADUY",
                "dateLabel": "KEARIFAN LOKAL",
                "excerptBefore": "Prinsip menjaga hulu sungai: ",
                "highlightedText": "melarang penebangan hutan demi mencegah banjir bandang",
                "excerptAfter": " di wilayah adat.",
                "bgVideoSrc": b_src,
            })
        elif any(k in low for k in ("gemuruh", "peringatan", "menjauhi")) and "KineticKeywordWall" not in used:
            used.add("KineticKeywordWall")
            add(i, "KineticKeywordWall", s_t, e_t, "whoosh_clean", 0.25, 2, {
                "keywords": ["AIR KERUH", "RANTING PATAH", "SUARA GEMURUH", "SEGERA MENJAUH"],
                "subtext": "Tanda debit air pegunungan mulai naik drastis",
            })
        elif any(k in low for k in ("sandal", "anti selip", "pijakan")) and "EditorialQuote" not in used:
            used.add("EditorialQuote")
            add(i, "EditorialQuote", s_t, e_t, "marker_swipe", 0.22, 3, {
                "quote": text,
                "author": "Sabih NU",
                "role": "Pemandu Wisata Budaya Baduy",
                "bgVideoSrc": b_src,
            })
        else:
            add(i, "FramedMediaCard", s_t, e_t, "whoosh_clean", 0.18, 1, {
                "mediaSrc": b_src,
                "isVideo": not b_src.lower().endswith(IMAGE_EXT),
                "locationTag": "SUNGAI CISIMEUT • KANEKES",
                "caption": _trim_clean(text, 68),
            })

    return scenes


def _sanitize_director_scenes(scenes: list[dict], available_brolls: list[str], total_dur: float) -> list[dict]:
    """Ganti path broll karangan model dengan file yang benar-benar ada."""
    if not scenes or not available_brolls:
        return scenes

    first = available_brolls[0]
    body = available_brolls[1:] or available_brolls

    for idx, sc in enumerate(scenes):
        props = sc["props"]
        comp = sc["component"]
        target = first if idx == 0 else body[(idx - 1) % len(body)]

        for key in ("bgVideoSrc", "mediaSrc", "topMediaSrc", "bottomMediaSrc"):
            val = props.get(key)
            if val and (val not in available_brolls or (idx > 0 and len(available_brolls) > 1 and val == first)):
                props[key] = target

        if comp == "FramedMediaCard":
            props["mediaSrc"] = props.get("mediaSrc") or target
            props["isVideo"] = not props["mediaSrc"].lower().endswith(IMAGE_EXT)
            if props.get("caption"):
                props["caption"] = _trim_clean(str(props["caption"]), 68)
        elif comp == "SplitComparison":
            props["topMediaSrc"] = props.get("topMediaSrc") or target
            props["bottomMediaSrc"] = props.get("bottomMediaSrc") or target
        elif comp != "KineticKeywordWall":
            props["bgVideoSrc"] = props.get("bgVideoSrc") or target

    return scenes


def _parse_scenes(text: str, total_dur: float) -> list[dict]:
    """Baca dan periksa JSON dari Gemini. Raise ValueError jika tidak layak dirender."""
    if not text:
        raise ValueError("respons kosong")
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        raise ValueError("respons bukan JSON")
    scenes = json.loads(text[a:b + 1]).get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("daftar scenes kosong")

    prev_end = 0.0
    for i, sc in enumerate(scenes):
        if not isinstance(sc, dict):
            raise ValueError("scene bukan objek")
        comp = sc.get("component")
        if comp == "FastCutBurst":
            comp = sc["component"] = "FramedMediaCard"
        if comp not in REQUIRED_PROPS:
            raise ValueError(f"komponen tidak dikenal: {comp}")
        props = sc.get("props")
        if not isinstance(props, dict) or any(props.get(k) in (None, "", []) for k in REQUIRED_PROPS[comp]):
            raise ValueError(f"props {comp} tidak lengkap")
        try:
            end = total_dur if i == len(scenes) - 1 else round(float(sc.get("end_sec")), 3)
        except TypeError:
            raise ValueError("end_sec tidak ada")
        if not prev_end < end <= total_dur:
            raise ValueError("urutan waktu scene tidak valid")
        sc["id"] = f"scene_{i+1:02d}"
        sc["start_sec"], sc["end_sec"] = prev_end, end
        prev_end = end
    return scenes


def _ask_gemini(api_key, system_instruction, user_prompt, available_brolls, total_dur):
    """Coba tiap model. Mengembalikan list scene, atau None jika semua gagal."""
    try:
        client = genai.Client(
            api_key=api_key,
            vertexai=False,
            http_options=types.HttpOptions(api_version="v1beta", timeout=120_000),
        )
    except Exception as e:
        print(f"[ModularDirector] Gagal membuat client ({str(e)[:200]})")
        return None

    custom = [m.strip() for m in os.environ.get("GEMINI_MODELS", "").split(",") if m.strip()]
    for model_name in custom or DEFAULT_MODELS:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        temperature=0.25,
                    ),
                )
                scenes = _parse_scenes(response.text, total_dur)
                scenes = _sanitize_director_scenes(scenes, available_brolls, total_dur)
                print(f"[ModularDirector] Sukses dengan {model_name}! Komponen: {[s['component'] for s in scenes]}")
                return scenes
            except Exception as e:
                print(f"[ModularDirector] {model_name} percobaan {attempt+1} gagal ({str(e)[:200]})")
                code = getattr(e, "code", None)
                if code in (401, 403):
                    print("[ModularDirector] Periksa GEMINI_API_KEY")
                    return None
                # hanya error sementara atau jawaban rusak yang layak diulang
                if not (code in (429, 500, 502, 503, 504) or isinstance(e, ValueError)):
                    break
                if attempt < 2:
                    time.sleep(10 * (attempt + 1))
    return None


def build_director_timeline(
    whisper_words: list[dict],
    available_brolls: list[str],
    topic_context: str = "Dokumenter Budaya Baduy & Edukasi",
    plan_hints: dict | None = None,
) -> dict:
    whisper_words = _clean_words(whisper_words)
    available_brolls = [str(b) for b in (available_brolls or [])]
    total_dur = round(whisper_words[-1]["end"], 3) if whisper_words else 30.0
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    system_instruction = (
        "Kamu adalah Senior Motion Graphics & Documentary Director untuk kanal Sabih NU. "
        "Petakan transkrip word-level timestamps menjadi rangkaian adegan visual dinamis memakai KOMPONEN MODULAR Remotion. "
        "JANGAN hanya memakai FramedMediaCard saja—variasikan minimal 5-6 jenis komponen berbeda sesuai isi kalimat! "
        "Komponen tersedia dan struktur props wajibnya: "
        "1. HookOpener (wajib untuk scene_01, 3.8-4.8 detik pertama): {badge, headline, subheadline, bgVideoSrc}. "
        "2. StatCallout (saat narasi menyebut angka/jumlah/statistik): {kicker, targetNumber, prefix, suffix, headline, sourceNote, bgVideoSrc}. "
        "3. FramedMediaCard (saat bercerita/memandu di lapangan dengan footage): {mediaSrc, isVideo, locationTag, caption}. "
        "4. TimelineProgression (saat menjelaskan urutan tanda alam/tahapan): {header, steps: [{label, title, detail}], bgVideoSrc}. "
        "5. DocumentHighlighter (saat mengutip hukum adat pikukuh, aturan, atau klarifikasi): {sourceTitle, dateLabel, excerptBefore, highlightedText, excerptAfter, bgVideoSrc}. "
        "6. KineticKeywordWall (pada momen klimaks/peringatan tegas 3-5 detik): {keywords: [3-4 frasa kapital], subtext}. "
        "7. EditorialQuote (saat menyampaikan petuah/tips kunci keselamatan): {quote, author, role, bgVideoSrc}. "
        "8. SplitComparison (saat membandingkan dua kondisi aman vs bahaya): {topLabel, topTitle, topMediaSrc, bottomLabel, bottomTitle, bottomMediaSrc}. "
        "9. SoftProductSpotlight (wajib untuk segmen terakhir saat CTA produk/keranjang): {badge, productName, benefitLine, ctaHint, bgVideoSrc}. "
        "ATURAN KETAT: Durasi tiap scene minimal 3.8 detik dan selaras dengan batas kalimat (tanda titik). "
        "Gunakan B-Roll BERURUTAN (broll_000 hanya untuk scene_01, lalu broll_001, broll_002, dst.). "
        "JANGAN PERNAH mengulang broll_000 di scene ke-2+ dan jangan menduplikasi komponen yang sama berturut-turut. "
        "DILARANG menggunakan FastCutBurst. Kunci start_sec dan end_sec tepat pada batas kata whisper_words tanpa celah."
    )

    user_prompt = (
        f"Konteks Topik: {topic_context} | Total Durasi: {total_dur} detik | "
        f"Petunjuk Plan/Tag Naskah: {json.dumps(plan_hints or {}, ensure_ascii=False)} | "
        f"B-Roll tersedia: {json.dumps(available_brolls, ensure_ascii=False)} | "
        f"Transkrip Whisper: {json.dumps(whisper_words, ensure_ascii=False)} | "
        'Kembalikan JSON valid dengan kunci "scenes" (array objek dengan id, component, start_sec, end_sec, sfx, props).'
    )

    scenes = None
    if HAS_GENAI and api_key and whisper_words:
        scenes = _ask_gemini(api_key, system_instruction, user_prompt, available_brolls, total_dur)
    else:
        print("[ModularDirector] Gemini dilewati (library, GEMINI_API_KEY, atau transkrip kosong)")

    source = "gemini"
    if not scenes:
        print("[ModularDirector] Beralih ke Smart Modular Fallback (BUKAN buatan Gemini)")
        scenes = _build_smart_modular_fallback(whisper_words, available_brolls, topic_context, plan_hints)
        source = "fallback"

    return {
        "total_duration_sec": total_dur,
        "words": whisper_words,
        "scenes": scenes,
        "source": source,
    }
