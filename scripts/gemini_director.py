import os
import json

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


def build_director_timeline(
    whisper_words: list[dict],
    available_brolls: list[str],
    topic_context: str = "Dokumenter Budaya Baduy & Edukasi",
) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not HAS_GENAI or not api_key:
        raise RuntimeError("GEMINI_API_KEY belum tersedia di environment.")

    client = genai.Client(api_key=api_key)

    system_instruction = """
    Kamu adalah Senior Documentary Video Director untuk kanal Sabih NU.
    Petakan transkrip word-level timestamps menjadi rangkaian adegan visual (scenes) untuk Remotion.

    10 KOMPONEN VISUAL YANG TERSEDIA:
    1. "HookOpener": Wajib untuk 3.8–4.5 detik pertama (badge, headline, subheadline, bgVideoSrc).
    2. "StatCallout": Saat narasi menyebut angka/statistik/jumlah (kicker, targetNumber, prefix, suffix, headline, sourceNote, bgVideoSrc).
    3. "DocumentHighlighter": Saat mengutip aturan adat, pasal, atau klarifikasi berita (sourceTitle, dateLabel, excerptBefore, highlightedText, excerptAfter, bgVideoSrc).
    4. "TimelineProgression": Saat menjelaskan urutan tahapan/kronologi (header, steps:[{label, title, detail}], bgVideoSrc).
    5. "EditorialQuote": Saat mengutip petuah tokoh atau kesimpulan filosofis (quote, author, role, bgVideoSrc).
    6. "FastCutBurst": Saat menjelaskan suasana/perjalanan dengan potongan B-roll cepat 0.5s (klipList, intervalSec, overlayTag).
    7. "FramedMediaCard": Untuk menampilkan foto statis atau klip 16:9 dalam bingkai 2.5D (mediaSrc, isVideo, locationTag, caption).
    8. "SplitComparison": Saat membandingkan dua kondisi kontras (topLabel, topTitle, topMediaSrc, bottomLabel, bottomTitle, bottomMediaSrc).
    9. "KineticKeywordWall": Pada momen klimaks/kalimat penekan singkat (keywords:[2-4 frasa kapital], subtext).
    10. "SoftProductSpotlight": Di segmen akhir untuk soft-selling produk/tur (badge, productName, benefitLine, ctaHint, productImageSrc, bgVideoSrc).

    ATURAN KETAT:
    - Durasi setiap scene minimal 3.8 detik agar nyaman dibaca mata.
    - Kunci start_sec dan end_sec tepat pada batas waktu kata di whisper_words.
    - Jangan pernah membuat widget peta.
    - Gunakan bahasa Indonesia natural dan tajam.
    - Pilih sfx.file dari: "sfx/hit_deep.wav", "sfx/whoosh_clean.wav", "sfx/marker_swipe.wav", atau "sfx/chime_soft.wav".
    """

    user_prompt = f"""
    Konteks: {topic_context}
    B-Roll tersedia: {json.dumps(available_brolls, ensure_ascii=False)}
    Transkrip Whisper: {json.dumps(whisper_words, ensure_ascii=False)}

    Kembalikan JSON valid dengan format:
    {{
      "total_duration_sec": <float>,
      "words": {json.dumps(whisper_words, ensure_ascii=False)},
      "scenes": [
        {{
          "id": "scene_01",
          "component": "<Salah satu dari 10 komponen>",
          "start_sec": <float>,
          "end_sec": <float>,
          "sfx": {{"file": "sfx/hit_deep.wav", "volume": 0.25, "delay_frames": 2}},
          "props": {{}}
        }}
      ]
    }}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=0.25,
        ),
    )
    return json.loads(response.text)


if __name__ == "__main__":
    sample_words = [
        {"word": "Banyak", "start": 0.10, "end": 0.45},
        {"word": "yang", "start": 0.45, "end": 0.65},
        {"word": "belum", "start": 0.65, "end": 0.95},
        {"word": "tahu,", "start": 0.95, "end": 1.35},
        {"word": "di", "start": 1.40, "end": 1.55},
        {"word": "Baduy", "start": 1.55, "end": 1.95},
        {"word": "Dalam", "start": 1.95, "end": 2.35},
        {"word": "hanya", "start": 2.40, "end": 2.70},
        {"word": "ada", "start": 2.70, "end": 2.90},
        {"word": "tiga", "start": 2.90, "end": 3.30},
        {"word": "kampung", "start": 3.30, "end": 3.85},
        {"word": "yang", "start": 3.90, "end": 4.10},
        {"word": "menjaga", "start": 4.10, "end": 4.60},
        {"word": "aturan", "start": 4.60, "end": 5.05},
        {"word": "adat", "start": 5.05, "end": 5.45},
        {"word": "tanpa", "start": 5.45, "end": 5.85},
        {"word": "teknologi", "start": 5.85, "end": 6.45},
        {"word": "modern", "start": 6.45, "end": 7.05},
        {"word": "sama", "start": 7.05, "end": 7.45},
        {"word": "sekali.", "start": 7.45, "end": 8.00},
    ]

    try:
        timeline = build_director_timeline(sample_words, [])
        print("Sukses generate timeline via Gemini 2.5 Flash!")
    except Exception as e:
        print(f"Menggunakan sample timeline awal ({e})")
        timeline = {
            "total_duration_sec": 8.0,
            "words": sample_words,
            "scenes": [
                {
                    "id": "scene_01",
                    "component": "HookOpener",
                    "start_sec": 0.0,
                    "end_sec": 3.85,
                    "sfx": {"file": "sfx/hit_deep.wav", "volume": 0.28, "delay_frames": 1},
                    "props": {
                        "badge": "DOKUMENTER BUDAYA",
                        "headline": "Hanya Ada Tiga Kampung Baduy Dalam",
                        "subheadline": "Menjaga zona sakral tanpa teknologi modern",
                    },
                },
                {
                    "id": "scene_02",
                    "component": "DocumentHighlighter",
                    "start_sec": 3.85,
                    "end_sec": 8.0,
                    "sfx": {"file": "sfx/marker_swipe.wav", "volume": 0.25, "delay_frames": 10},
                    "props": {
                        "sourceTitle": "PIKUKUH ADAT KANAEKES",
                        "dateLabel": "ATURAN LELUHUR",
                        "excerptBefore": "Prinsip hidup masyarakat adat: ",
                        "highlightedText": "gunung teu meunang dilebur, lebak teu meunang diruksak",
                        "excerptAfter": " demi keseimbangan alam.",
                    },
                },
            ],
        }

    with open("public/timeline.json", "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=2, ensure_ascii=False)
    print("Tersimpan di public/timeline.json")
