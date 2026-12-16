import os
import json

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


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
) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not HAS_GENAI or not api_key:
        raise RuntimeError("GEMINI_API_KEY belum tersedia di environment.")

    client = genai.Client(api_key=api_key)
    total_dur = round(float(whisper_words[-1]["end"]), 3) if whisper_words else 30.0

    system_instruction = (
        "Kamu adalah Senior Documentary Video Director untuk kanal Sabih NU. "
        "Petakan transkrip word-level timestamps menjadi rangkaian adegan visual (scenes) untuk Remotion. "
        "Komponen tersedia: HookOpener (wajib 3.8-4.5s pertama), StatCallout, DocumentHighlighter, "
        "TimelineProgression, EditorialQuote, FramedMediaCard, SplitComparison, KineticKeywordWall, SoftProductSpotlight. "
        "ATURAN KETAT: Durasi tiap scene minimal 3.8 detik. Gunakan B-Roll secara BERURUTAN dari broll_000 sampai akhir; "
        "JANGAN PERNAH pakai broll_000 lagi di scene ke-2 dst. DILARANG menggunakan FastCutBurst. "
        "Gunakan FramedMediaCard untuk B-roll naratif biasa. Kunci start_sec dan end_sec tepat pada batas kata whisper_words."
    )

    user_prompt = (
        f"Konteks: {topic_context}
"
        f"Total Durasi: {total_dur} detik
"
        f"B-Roll tersedia (broll_000 hanya untuk scene_01): {json.dumps(available_brolls, ensure_ascii=False)}
"
        f"Transkrip Whisper: {json.dumps(whisper_words, ensure_ascii=False)}
"
        'Kembalikan JSON valid: {"total_duration_sec": ' + str(total_dur) + ', "words": [], "scenes": [{"id": "scene_01", "component": "HookOpener", "start_sec": 0.0, "end_sec": 4.0, "sfx": {"file": "sfx/hit_deep.wav", "volume": 0.25, "delay_frames": 2}, "props": {}}]}'
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )
    data = json.loads(response.text)
    data["words"] = whisper_words
    data["total_duration_sec"] = total_dur
    data["scenes"] = _sanitize_director_scenes(data.get("scenes", []), available_brolls, total_dur)
    return data
