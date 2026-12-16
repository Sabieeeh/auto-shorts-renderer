import os
import json

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


def _build_smart_modular_fallback(
    whisper_words: list[dict],
    available_brolls: list[str],
    topic_context: str,
    plan_hints: dict | None = None,
) -> list[dict]:
    dur = round(float(whisper_words[-1]["end"]), 3) if whisper_words else 40.0
    n_brolls = max(1, len(available_brolls))
    hints = plan_hints or {}
    hook_lines = hints.get("hook_lines") or [topic_context.upper(), "BACA TANDA ALAM"]
    cta_text = hints.get("cta_text") or "Cek perlengkapan di keranjang kiri bawah"

    n_seg = min(max(3, len(available_brolls)), 9)
    seg_dur = dur / n_seg
    scenes = []

    for i in range(n_seg):
        s_t = round(i * seg_dur, 3)
        e_t = round(dur if i == n_seg - 1 else (i + 1) * seg_dur, 3)
        b_src = available_brolls[i % n_brolls] if available_brolls else ""
        is_vid = not b_src.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))

        seg_words = [w["word"] for w in whisper_words if s_t <= w["start"] < e_t]
        seg_text = " ".join(seg_words).strip()
        low = seg_text.lower()

        if i == 0:
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "HookOpener",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/hit_deep.wav", "volume": 0.28, "delay_frames": 1},
                "props": {
                    "badge": "PERINGATAN ALAM",
                    "headline": hook_lines[0] if hook_lines else topic_context.upper(),
                    "subheadline": hook_lines[1] if len(hook_lines) > 1 else "Kenali tanda bahaya sebelum terlambat",
                    "bgVideoSrc": b_src,
                },
            })
        elif i == n_seg - 1:
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "SoftProductSpotlight",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/chime_soft.wav", "volume": 0.22, "delay_frames": 2},
                "props": {
                    "badge": "PERLENGKAPAN TREKKING",
                    "productName": "Dry Bag & Sandal Gunung",
                    "benefitLine": "Aman dari air bah & anti selip di batu basah",
                    "ctaHint": cta_text,
                    "bgVideoSrc": b_src,
                },
            })
        elif any(k in low for k in ("tiga", "3", "persen", "%", "meter")):
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "StatCallout",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/hit_deep.wav", "volume": 0.22, "delay_frames": 2},
                "props": {
                    "kicker": "FAKTA LAPANGAN",
                    "targetNumber": 3,
                    "prefix": "",
                    "suffix": " WISATAWAN",
                    "headline": "Terseret arus air bah mendadak dari hulu",
                    "sourceNote": topic_context,
                    "bgVideoSrc": b_src,
                },
            })
        elif any(k in low for k in ("pikukuh", "adat", "hukum", "larang", "aturan")):
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "DocumentHighlighter",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/marker_swipe.wav", "volume": 0.24, "delay_frames": 4},
                "props": {
                    "sourceTitle": "HUKUM ADAT PIKUKUH BADUY",
                    "dateLabel": "KEARIFAN LOKAL",
                    "excerptBefore": "Prinsip menjaga hulu sungai: ",
                    "highlightedText": "melarang penebangan hutan demi mencegah banjir bandang",
                    "excerptAfter": " di wilayah adat.",
                    "bgVideoSrc": b_src,
                },
            })
        elif any(k in low for k in ("gemuruh", "peringatan", "menjauhi", "ranting")):
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "KineticKeywordWall",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/whoosh_clean.wav", "volume": 0.25, "delay_frames": 2},
                "props": {
                    "keywords": ["AIR KERUH", "RANTING PATAH", "SUARA GEMURUH", "SEGERA MENJAUH"],
                    "subtext": "Tanda debit air pegunungan mulai naik drastis",
                },
            })
        elif any(k in low for k in ("sandal", "anti selip", "pijakan", "dry bag")):
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "EditorialQuote",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/marker_swipe.wav", "volume": 0.22, "delay_frames": 3},
                "props": {
                    "quote": seg_text or "Pijakan kuat di batu basah dan perlindungan barang bawaan adalah kunci keselamatan.",
                    "author": "Sabih NU",
                    "role": "Pemandu Wisata Budaya Baduy",
                    "bgVideoSrc": b_src,
                },
            })
        else:
            scenes.append({
                "id": f"scene_{i+1:02d}",
                "component": "FramedMediaCard",
                "start_sec": s_t,
                "end_sec": e_t,
                "sfx": {"file": "sfx/whoosh_clean.wav", "volume": 0.18, "delay_frames": 1},
                "props": {
                    "mediaSrc": b_src,
                    "isVideo": is_vid,
                    "locationTag": "SUNGAI CISIMEUT • KANEKES",
                    "caption": seg_text[:72],
                },
            })

    return scenes


def _sanitize_director_scenes(scenes: list[dict], available_brolls: list[str], total_dur: float) -> list[dict]:
    if not scenes or not available_brolls:
        return scenes

    n_brolls = len(available_brolls)
    first_broll = available_brolls[0]
    body_brolls = available_brolls[1:] if n_brolls > 1 else available_brolls

    cleaned = []
    for idx, sc in enumerate(scenes):
        sc = dict(sc)
        comp = sc.get("component", "FramedMediaCard")
        if comp == "FastCutBurst":
            comp = "FramedMediaCard"
            sc["component"] = comp

        props = dict(sc.get("props") or {})
        target_broll = first_broll if idx == 0 else body_brolls[(idx - 1) % len(body_brolls)]

        for key in ("bgVideoSrc", "mediaSrc", "topMediaSrc", "bottomMediaSrc"):
            val = props.get(key)
            if idx > 0 and n_brolls > 1 and val == first_broll:
                props[key] = target_broll

        if comp == "FramedMediaCard":
            if not props.get("mediaSrc"):
                props["mediaSrc"] = target_broll
            props["isVideo"] = not str(props["mediaSrc"]).lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
        elif comp in ("HookOpener", "StatCallout", "DocumentHighlighter", "TimelineProgression", "EditorialQuote", "SoftProductSpotlight"):
            if not props.get("bgVideoSrc"):
                props["bgVideoSrc"] = target_broll

        sc["props"] = props
        cleaned.append(sc)

    if cleaned:
        cleaned[0]["start_sec"] = 0.0
        cleaned[-1]["end_sec"] = round(float(total_dur), 3)
    return cleaned


def build_director_timeline(
    whisper_words: list[dict],
    available_brolls: list[str],
    topic_context: str = "Dokumenter Budaya Baduy & Edukasi",
    plan_hints: dict | None = None,
) -> dict:
    total_dur = round(float(whisper_words[-1]["end"]), 3) if whisper_words else 30.0
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    if not HAS_GENAI or not api_key:
        print("[ModularDirector] GEMINI_API_KEY kosong -> memakai Smart Modular Fallback 10 Komponen")
        return {
            "total_duration_sec": total_dur,
            "words": whisper_words,
            "scenes": _build_smart_modular_fallback(whisper_words, available_brolls, topic_context, plan_hints),
        }

    client = genai.Client(api_key=api_key)

    system_instruction = (
        "Kamu adalah Senior Motion Graphics & Documentary Director untuk kanal Sabih NU. "
        "Petakan transkrip word-level timestamps menjadi rangkaian adegan visual dinamis memakai 10 KOMPONEN MODULAR Remotion. "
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
        "ATURAN KETAT: Durasi tiap scene minimal 3.8 detik. Gunakan B-Roll BERURUTAN (broll_000 hanya untuk scene_01, lalu broll_001, broll_002, dst.). "
        "JANGAN PERNAH mengulang broll_000 di scene ke-2+. DILARANG menggunakan FastCutBurst. "
        "Kunci start_sec dan end_sec tepat pada batas kata whisper_words tanpa celah."
    )

    user_prompt = (
        f"Konteks Topik: {topic_context} | Total Durasi: {total_dur} detik | "
        f"Petunjuk Plan/Tag Naskah: {json.dumps(plan_hints or {}, ensure_ascii=False)} | "
        f"B-Roll tersedia (gunakan berurutan, broll_000 hanya di scene_01): {json.dumps(available_brolls, ensure_ascii=False)} | "
        f"Transkrip Whisper: {json.dumps(whisper_words, ensure_ascii=False)} | "
        f'Kembalikan JSON valid dengan kunci "total_duration_sec" ({total_dur}), "words" (array), dan "scenes" (array objek dengan id, component, start_sec, end_sec, sfx, props).'
    )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                temperature=0.25,
            ),
        )
        data = json.loads(response.text)
        scenes = _sanitize_director_scenes(data.get("scenes", []), available_brolls, total_dur)
        if not scenes:
            raise ValueError("Scenes kosong dari Gemini")
        print(f"[ModularDirector] Sukses! Gemini 2.5 Flash memilih komponen: {[s.get('component') for s in scenes]}")
    except Exception as e:
        print(f"[ModularDirector] API gagal ({str(e)[:140]}), beralih ke Smart Modular Fallback 10 Komponen")
        scenes = _build_smart_modular_fallback(whisper_words, available_brolls, topic_context, plan_hints)

    return {
        "total_duration_sec": total_dur,
        "words": whisper_words,
        "scenes": scenes,
    }
