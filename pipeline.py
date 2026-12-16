"""
pipeline.py — Orchestrator render pipeline auto-shorts-renderer v2.3.

═══════════════════════════════════════════════════════════════════════════
PERUBAHAN v2.3:
  - PROMPT API CLAUDE DIPERBARUI TOTAL (Tahap 3)
  - Claude dipaksa memahami skema JSON yang ketat & memilih hook sinematik
  - plan_source ditandai "claude" jika sukses via API
  - Fix durasi overlay (drop blip < 1.2 dtk)
═══════════════════════════════════════════════════════════════════════════
"""

import os
import re
import json
import math
import glob
import difflib
import subprocess
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.io import wavfile

import config as cfg
import smart_parser
from audio_utils import (
    sh,
    _concat_quote,
    probe,
    tighten_vo,
    prepare_vo,
    measure,
    align_whisper,
    load_sfx_segment,
)

# ── Re-export (kompatibilitas impor lama) ─────────────────────────────────
IS_LONG = cfg.IS_LONG
W, H = cfg.W, cfg.H
FPS = cfg.FPS
IMG_EXT = cfg.IMG_EXT
VID_EXT = cfg.VID_EXT
STILL_DUR = cfg.STILL_DUR
STILL_KB_END = cfg.STILL_KB_END
DRIFT = cfg.DRIFT
CUT_FRAMES = cfg.CUT_FRAMES
GRAIN = cfg.GRAIN
FINAL_CRF = cfg.FINAL_CRF
FINAL_MAXRATE = cfg.FINAL_MAXRATE
OVERLAY_MAX = cfg.OVERLAY_MAX
OVERLAY_MIN_GAP = cfg.OVERLAY_MIN_GAP
SKIP_PREFIXES = cfg.SKIP_PREFIXES
ALLOWED_OVERLAY_TYPES = cfg.ALLOWED_OVERLAY_TYPES
TARGET_LUFS = cfg.TARGET_LUFS
THEMES = cfg.THEMES
DEFAULT_STYLE_NOTE = cfg.DEFAULT_STYLE_NOTE
SFX_VARIANTS = cfg.SFX_VARIANTS
SFX_DEFAULT_FOR_TYPE = cfg.SFX_DEFAULT_FOR_TYPE
RIG_ENABLED = cfg.RIG_ENABLED
RENDER_CONCURRENCY = cfg.RENDER_CONCURRENCY
REMOTION_DIR = cfg.REMOTION_DIR


def norm(w: str) -> str:
    return re.sub(r"[^\w]", "", w.lower())


def similar(a: str, b: str) -> bool:
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.82


def find_trigger(words: List[dict], trig: str, after: int = 0) -> Optional[int]:
    if not trig:
        return None
    tk = [norm(x) for x in str(trig).split() if norm(x)]
    if not tk:
        return None
    for i in range(after, len(words) - len(tk) + 1):
        if all(similar(words[i + k]["n"], tk[k]) for k in range(len(tk))):
            return i
    return None


def build_shot_timeline(
    scene_pairs: List[dict],
    words: List[dict],
    dur: float,
    clips: List[dict],
    fps: float = FPS,
    hook_lines: Optional[List[str]] = None,
) -> List[dict]:
    """Build frame-aligned shots using each scene's explicitly assigned clip."""
    if not scene_pairs:
        return []
    if fps <= 0 or dur <= 0:
        raise ValueError("Durasi dan FPS timeline harus lebih besar dari nol.")
    # Hook graphics do not rescale voice-aligned shot boundaries.

    def clip_for_scene(scene: dict) -> dict:
        requested = str(scene.get("klip") or "").replace("\\", "/").strip().casefold()
        requested_name = os.path.basename(requested)
        exact = [
            clip for clip in clips
            if str(clip.get("name") or "").replace("\\", "/").casefold() == requested
            or os.path.basename(str(clip.get("name") or "").replace("\\", "/")).casefold() == requested_name
            or os.path.basename(str(clip.get("path") or "").replace("\\", "/")).casefold() == requested_name
        ]
        if not exact:
            raise ValueError(f"Klip scene tidak tersedia: {scene.get('klip')!r}")
        return exact[0]

    matched_indices: List[Optional[int]] = []
    cursor = 0
    for index, scene in enumerate(scene_pairs):
        phrase = str(scene.get("kalimat") or scene.get("narasi") or "")
        tokens = [norm(token) for token in phrase.split() if norm(token)]
        found = find_trigger(words, " ".join(tokens), cursor) if tokens else None
        if found is None and tokens:
            found = find_trigger(words, " ".join(tokens[:4]), cursor)
        if found is None:
            found = next(
                (word_index for word_index, word in enumerate(words)
                 if word_index >= cursor and word.get("s") == index),
                None,
            )
        matched_indices.append(found)
        if found is not None:
            cursor = found + max(1, len(tokens))

    starts = [0.0]
    for index in range(1, len(scene_pairs)):
        word_index = matched_indices[index]
        if word_index is not None:
            start = float(words[word_index]["t0"])
        else:
            start = dur * index / len(scene_pairs)
        starts.append(start)

    total_frames = max(1, round(dur * fps))
    if len(scene_pairs) > total_frames:
        raise ValueError("Jumlah scene melebihi jumlah frame timeline.")
    bounds = [0]
    for index, start in enumerate(starts[1:], 1):
        proposed = round(start * fps)
        min_bound = bounds[-1] + 1
        max_bound = total_frames - (len(scene_pairs) - index)
        bounds.append(max(min_bound, min(proposed, max_bound)))
    bounds.append(total_frames)

    shots: List[dict] = []
    for index, scene in enumerate(scene_pairs):
        clip = clip_for_scene(scene)
        frames = bounds[index + 1] - bounds[index]
        shot_dur = frames / fps
        clip_dur = float(clip.get("dur") or 0.0)
        loop = clip_dur < shot_dur
        shots.append({
            "i": index,
            "clip": clip,
            "ss": 0.0,
            "dur": shot_dur,
            "frames": frames,
            "t": bounds[index] / fps,
            "loop": loop,
        })
    return shots


# ═══════════════════════════════════════════════════════════════════════════
# 3. KONVERSI GAMBAR DIAM → KELIP
# ═══════════════════════════════════════════════════════════════════════════

def still_to_clip(src: str, out_p: str, dur: float = STILL_DUR) -> bool:
    try:
        info = probe(src)
        iw, ih = int(info.get("w") or 0), int(info.get("h") or 0)
        if iw <= 0 or ih <= 0:
            return False
        max_fg_h = int(H * 0.88)
        sc = min(W / iw, max_fg_h / ih)
        fw = max(2, int(iw * sc) // 2 * 2)
        fh = max(2, int(ih * sc) // 2 * 2)
        k0 = 1.0 / STILL_KB_END
        grow = f"({k0:.5f}+(1-{k0:.5f})*t/{dur:.3f})"
        fc = (
            "[0:v]format=rgba,split=2[a][b];"
            f"[a]format=rgb24,scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},boxblur=25:5,eq=brightness=-0.10[bg];"
            f"[b]scale={fw}:{fh}:flags=lanczos[fg0];"
            f"[fg0]scale=w='trunc({fw}*{grow}/2)*2':h='trunc({fh}*{grow}/2)*2'"
            f":eval=frame:flags=lanczos[fg];"
            "[bg][fg]overlay=x='(W-w)/2':y='(H-h)/2':format=auto,format=yuv420p[v]"
        )
        n = int(round(dur * FPS))
        sh([
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", src,
            "-filter_complex", fc, "-map", "[v]",
            "-frames:v", str(n), "-r", str(FPS),
            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast",
            "-pix_fmt", "yuv420p", "-an", out_p,
        ])
        return os.path.exists(out_p) and os.path.getsize(out_p) > 1000
    except Exception as e:
        print(f"(!) Gagal konversi gambar {os.path.basename(src)}: {str(e)[:200]}")
        return False


def prepare_still_clips(clips: List[dict], work_dir: str) -> List[dict]:
    still_dir = os.path.join(work_dir, "stills")
    os.makedirs(still_dir, exist_ok=True)
    to_convert = []
    for c in clips:
        if not c.get("is_img"):
            continue
        out_p = os.path.join(still_dir, f"{c['key']}.mp4")
        cached = os.path.exists(out_p) and os.path.getsize(out_p) > 1000
        if cached:
            c.update(path=out_p, dur=STILL_DUR, is_img=False,
                     vertical=(not IS_LONG), still=True)
        else:
            to_convert.append((c, out_p))

    if to_convert:
        workers = max(1, min(4, os.cpu_count() or 2))
        print(f"Mengonversi {len(to_convert)} gambar menjadi klip ({workers} paralel)...")

        def _conv_item(item):
            c_obj, out_path = item
            ok = still_to_clip(c_obj["path"], out_path)
            return c_obj, out_path, ok

        with ThreadPoolExecutor(max_workers=workers) as ex:
            for c_obj, out_path, ok in ex.map(_conv_item, to_convert):
                if ok:
                    c_obj.update(path=out_path, dur=STILL_DUR, is_img=False,
                                 vertical=(not IS_LONG), still=True)
                    print("Gambar -> klip:", c_obj["name"])
                else:
                    c_obj["dur"] = STILL_DUR
    return clips


def cut_kind(i: int) -> Optional[str]:
    if i <= 0 or i % 5 != 0:
        return None
    return "zoom"


def motion_filter(fr: int, drift: float, kin, kout) -> str:
    n = CUT_FRAMES
    terms: List[str] = []
    if drift:
        terms.append(f"{drift}*on/{max(fr - 1, 1)}")
    xs: List[str] = []
    if kout:
        pr = f"max(0,(on-({fr}-{n}))/{n})"
        terms.append(f"{0.22 if kout == 'zoom' else 0.26}*pow({pr},2)")
        if kout == "whip":
            xs.append(f"+0.075*iw*pow({pr},2)")
    if kin:
        pr = f"max(0,({n}-on)/{n})"
        terms.append(f"{0.22 if kin == 'zoom' else 0.26}*pow({pr},2)")
        if kin == "whip":
            xs.append(f"-0.075*iw*pow({pr},2)")
    z = "1+" + "+".join(terms) if terms else "1"
    x = "iw/2-(iw/zoom/2)" + "".join(xs)
    return f"zoompan=z='{z}':x='{x}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}"


def build_captions(words: List[dict], units: List[List[int]],
                   keywords: List[str], dur: float) -> List[dict]:
    kw_tok = [[norm(x) for x in k.split()] for k in keywords]
    kw_single = {w for kw in kw_tok for w in kw if len(w) >= 6}

    if IS_LONG:
        max_line_chars = cfg.CAPTION_MAX_LINE_CHARS_LONG
        max_half_chars = cfg.CAPTION_MAX_HALF_CHARS_LONG
    else:
        max_line_chars = cfg.CAPTION_MAX_LINE_CHARS_SHORT
        max_half_chars = cfg.CAPTION_MAX_HALF_CHARS_SHORT

    def split_groups(ws):
        txt = " ".join(w["w"] for w in ws)
        if len(txt) <= max_line_chars:
            return [ws]
        k = math.ceil(len(txt) / max_line_chars)
        target = len(txt) / k
        groups, cur = [], []
        for w in ws:
            cur.append(w)
            if len(groups) < k - 1 and len(" ".join(x["w"] for x in cur)) >= target:
                groups.append(cur)
                cur = []
        if cur:
            groups.append(cur)
        merged = []
        for g in groups:
            if len(g) == 1 and merged:
                merged[-1].extend(g)
            else:
                merged.append(list(g))
        if len(merged) > 1 and len(merged[0]) == 1:
            merged[1] = merged[0] + merged[1]
            merged.pop(0)
        return merged

    def break2(ws):
        n = len(ws)
        if len(" ".join(w["w"] for w in ws)) <= max_half_chars or n < 4:
            return [ws]
        best = min(
            ((max(len(" ".join(x["w"] for x in ws[:i])),
                  len(" ".join(x["w"] for x in ws[i:]))), i)
             for i in range(2, n - 1)),
            key=lambda x: x[0],
        )
        return [ws[:best[1]], ws[best[1]:]]

    def flags_for(ws):
        norms = [w["n"] for w in ws]
        fl, cnt = [False] * len(ws), 0
        for kw in kw_tok:
            L = len(kw)
            if L == 0:
                continue
            for i in range(len(ws) - L + 1):
                if norms[i:i + L] == kw and not any(fl[i:i + L]) and cnt < 2:
                    for j in range(L):
                        fl[i + j] = True
                    cnt += 1
                    break
        if cnt == 0:
            for i, n in enumerate(norms):
                if n in kw_single:
                    fl[i] = True
                    break
        return fl

    cues: List[dict] = []
    for a, b in units:
        for g in split_groups(words[a:b]):
            fl = flags_for(g)
            idx = {id(w): f for w, f in zip(g, fl)}
            capl = [
                [{"w": w["w"], "kw": bool(idx[id(w)]),
                  "t0": w["t0"], "t1": w["t1"]} for w in ln]
                for ln in break2(g)
            ]
            cues.append({
                "s": max(g[0]["t0"] - 0.04, 0.0),
                "e": g[-1]["t1"] + 0.12,
                "cap": capl,
            })

    for i in range(1, len(cues)):
        if cues[i]["s"] < cues[i - 1]["e"] + 0.03:
            cues[i - 1]["e"] = max(cues[i]["s"] - 0.03, cues[i - 1]["s"] + 0.15)
    if cues:
        cues[-1]["e"] = min(cues[-1]["e"], dur)
    return [{"s": c["s"], "e": c["e"], "lines": c["cap"]} for c in cues]


def _normalize_overlay_type(o: dict) -> dict:
    t = str(o.get("type") or "").strip().lower()
    if t in ALLOWED_OVERLAY_TYPES:
        return o

    if t == "list":
        items = o.get("items") or []
        first_txt = str(
            items[0].get("text") if items and isinstance(items[0], dict) else ""
        ).strip()
        o["type"] = "floating_card"
        o["badge"] = str(o.get("title") or "POIN UTAMA").upper()
        o["value"] = (first_txt or "FAKTA PENTING").upper()
        o["label"] = ""
        return o

    if t == "stat":
        lbl = str(o.get("label") or o.get("text") or "DATA UTAMA").strip().upper()
        o["type"] = "kinetic_typo"
        o.setdefault("kicker", "FAKTA")
        o.setdefault("lines", [lbl[:24]])
        return o

    if t in ("icon", "map"):
        txt = str(o.get("label") or o.get("text") or o.get("sub") or "FOKUS").strip().upper()
        o["type"] = "camera_beat"
        o["label"] = txt[:26]
        return o

    if t in ("lower", "quote"):
        o["type"] = "marker_quote"
        return o

    if t == "qmark" and o.get("label"):
        o["lines"] = [f"{str(o['label']).upper()}?"]
    o["type"] = "kinetic_typo"
    o.setdefault(
        "lines", [str(o.get("text") or o.get("label") or "SOROTAN").upper()[:24]]
    )
    return o


def lock_overlays(words: List[dict], overlays: List[dict],
                  hook_lines: List[str], cta_text: str, dur: float) -> List[dict]:
    default_dur = {
        "roto_typo": 3.0 if IS_LONG else 2.5,
        "stat_counter": 3.0 if IS_LONG else 2.5,
        "kinetic_typo": 2.8 if IS_LONG else 2.3,
        "marker_quote": 3.2 if IS_LONG else 2.6,
        "floating_card": 3.4 if IS_LONG else 2.8,
        "draw_on": 2.8 if IS_LONG else 2.3,
        "camera_beat": 2.4 if IS_LONG else 2.0,
    }
    ovs: List[dict] = []

    extra: List[dict] = []
    if hook_lines:
        extra.append({
            "type": "kinetic_typo", "at": 0.15, "lines": hook_lines,
            "dur": 3.2 if IS_LONG else 2.8, "sfx": "thud", "_fixed": True,
        })
    if cta_text:
        extra.append({
            "type": "kinetic_typo", "at": max(0.0, dur - 3.2),
            "lines": [cta_text], "dur": 3.0, "sfx": "ding",
            "_fixed": True, "_is_cta": True,
        })

    for o in extra + overlays:
        o = _normalize_overlay_type(json.loads(json.dumps(o)))
        if "at" in o:
            o["t0"] = (
                float(o["at"]) if float(o["at"]) >= 0
                else max(dur + float(o["at"]), 0.0)
            )
        else:
            i = find_trigger(words, o.get("trigger", ""))
            if i is None:
                continue
            o["t0"] = words[i]["t0"]
        if o["t0"] >= dur - 0.3:
            continue
        ovs.append(o)

    prio = {
        "roto_typo": 0, "stat_counter": 1, "floating_card": 2,
        "marker_quote": 3, "kinetic_typo": 4, "draw_on": 5, "camera_beat": 6,
    }

    def _span(o):
        return o["t0"], o["t0"] + o.get("dur", default_dur.get(o["type"], 2.6))

    def _clash(a, b):
        (a0, a1), (b0, b1) = _span(a), _span(b)
        return a0 < b1 + OVERLAY_MIN_GAP and b0 < a1 + OVERLAY_MIN_GAP

    kept = [o for o in ovs if o.get("_fixed")]
    for o in sorted((o for o in ovs if not o.get("_fixed")),
                    key=lambda o: (prio.get(o["type"], 4), o["t0"])):
        if len(kept) >= OVERLAY_MAX:
            print(f"[overlay] dilewati (kuota {OVERLAY_MAX}): {o['type']} @ {o['t0']:.1f}s")
            continue
        if any(_clash(o, k) for k in kept if not k.get("_fixed")):
            print(f"[overlay] dilewati (rapat < {OVERLAY_MIN_GAP:.0f}s): {o['type']} @ {o['t0']:.1f}s")
            continue
        kept.append(o)

    ovs = kept
    ovs.sort(key=lambda o: o["t0"])

    final_ovs: List[dict] = []
    for k, o in enumerate(ovs):
        o.pop("_fixed", None)
        desired = o.get("dur", default_dur.get(o["type"], 2.6))
        available = dur - o["t0"]
        if k + 1 < len(ovs):
            available = min(available, ovs[k + 1]["t0"] - o["t0"])
        is_fixed = bool(o.get("_is_cta")) or bool(o.get("_from_tag"))

        if available < 1.2 and not is_fixed:
            print(f"[overlay] DROP (durasi terlalu pendek {available:.2f}s): {o['type']} @ {o['t0']:.1f}s")
            continue

        if is_fixed and available < 1.5:
            available = 1.5

        actual = min(desired, available)
        o["t1"] = max(o["t0"] + actual, o["t0"] + 0.3)

        for it in o.get("items", []):
            if "abs" in it:
                it["_t"] = max(0.0, it["abs"] - o["t0"])
        final_ovs.append(o)

    return final_ovs


# ═══════════════════════════════════════════════════════════════════════════
# 8. AUTO DIRECTOR (API CLAUDE SUPER PROMPT)
# ═══════════════════════════════════════════════════════════════════════════

def _extract_claude_text(resp) -> str:
    return "".join(
        b.text for b in resp.content if getattr(b, "type", "") == "text"
    ).strip()


def _parse_json_loose(txt: str) -> dict:
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt.strip())
    a, b = txt.find("{"), txt.rfind("}")
    assert a >= 0 and b > a, f"Balasan tidak berisi JSON: {txt[:200]}"
    return json.loads(txt[a:b + 1])


def _clean_hook_line(s: str) -> str:
    return re.sub(r"[*]+", "", str(s or "")).strip().upper()


def _sanitize_plan(p: dict) -> dict:
    if not isinstance(p, dict):
        raise ValueError("Rencana bukan objek JSON")

    raw_scenes = p.get("scenes") or p.get("kalimat") or []
    scenes, ovs, kw_pool = [], [], []

    for idx, sc in enumerate(raw_scenes, 1):
        if not isinstance(sc, dict):
            continue
        narasi = str(sc.get("narasi") or sc.get("text") or "").strip()
        visual_literal = str(sc.get("visual_literal") or "").strip()
        kw = str(sc.get("keyword_cari") or "").strip()
        try:
            skor = int(sc.get("skor_penting") or 0)
        except Exception:
            skor = 0

        ov = sc.get("overlay")
        valid_ov = None
        if isinstance(ov, dict) and ov.get("type") in ALLOWED_OVERLAY_TYPES:
            if ov.get("trigger") or narasi:
                if not ov.get("trigger"):
                    words_t = re.sub(r"[^a-zA-Z0-9\s]", "", narasi.lower()).split()
                    ov["trigger"] = " ".join(words_t[:3])
                ov["alasan"] = str(ov.get("alasan") or "").strip()
                valid_ov = ov
                ovs.append(ov)

        if kw:
            kw_pool.append(kw.upper())
        if narasi:
            scenes.append({
                "no": idx, "narasi": narasi,
                "visual_literal": visual_literal, "keyword_cari": kw,
                "skor_penting": skor, "overlay": valid_ov,
            })

    if not ovs and scenes:
        mid_idx = min(len(scenes) - 1, max(0, len(scenes) // 3))
        sc_fb = scenes[mid_idx]
        sc_fb["skor_penting"] = 5
        trig_fb = " ".join(re.sub(r"[^a-zA-Z0-9\s]", "", sc_fb["narasi"].lower()).split()[:4])
        ov_fb = {
            "type": "kinetic_typo", "trigger": trig_fb or "fakta utama",
            "kicker": "SOROTAN", "lines": [" ".join(sc_fb["narasi"].split()[:3]).upper() or "FAKTA UTAMA"],
            "alasan": "Sorotan utama otomatis",
        }
        sc_fb["overlay"] = ov_fb
        ovs.append(ov_fb)

    raw_kws = [str(x).strip().upper() for x in (p.get("keywords") or []) if str(x).strip()]
    merged_kws = list(dict.fromkeys(kw_pool + raw_kws))[:10]

    cta_q = str(p.get("cta_pertanyaan") or "").strip()

    return {
        "theme": cfg.safe_theme(p.get("theme", "")),
        "topic": str(p.get("topic") or "video"),
        "hook_lines": [_clean_hook_line(x) for x in (p.get("hook_lines") or []) if _clean_hook_line(x)][:3],
        "fakta_konkret": [str(x).strip() for x in (p.get("fakta_konkret") or []) if str(x).strip()][:5],
        "cta_pertanyaan": cta_q,
        "keywords": merged_kws,
        "scenes": scenes,
        "overlays": ovs,
    }


def _call_claude_api(client, prompt: str, model: str) -> dict:
    resp = client.messages.create(
        model=model, max_tokens=8000,
        messages=[{"role": "user", "content": prompt}],
    )
    return _parse_json_loose(_extract_claude_text(resp))


def run_auto_director(
    client, text: str, style_note: str, project_note: str,
    model: str = "claude-sonnet-4-6",
    parsed_tags: Optional[Dict[str, Any]] = None,
) -> dict:
    if parsed_tags is None:
        parsed_tags = {}

    use_api = (
        client is not None
        and os.environ.get("USE_API", "").strip().lower() in ("1", "true", "yes", "on")
    )

    base_plan: Dict[str, Any]
    if use_api:
        max_ov = "12-18 item" if IS_LONG else "4-6 item"
        note_combined = style_note
        if project_note.strip():
            note_combined += f"\nCATATAN KHUSUS PROYEK INI: {project_note.strip()}"
        
        # ── PROMPT SUPER DETAIL UNTUK CLAUDE ──
        prompt = f"""Kamu adalah editor dokumenter & sutradara visual profesional.
Tugasmu adalah memecah transkrip narasi menjadi daftar scene per kalimat, DAN membuat overlay visual yang tajam.

TRANSKRIP:
{text}

CATATAN GAYA & PROYEK:
{note_combined}

ATURAN PERENCANAAN WAJIB:
1. "scenes": Pecah per kalimat/frasa utama. Setiap scene WAJIB punya:
   - "narasi": teks persis kalimat tersebut.
   - "visual_literal": apa yang harus tampak nyata di layar untuk membuktikan kalimat itu.
   - "keyword_cari": 2-4 kata benda/aksi konkret untuk pencarian klip.
   - "skor_penting": angka 1-5 (5 = klimaks/angka/nama tokoh penting; 1 = transisi).
   - "overlay": null untuk skor 1-3. HANYA isi objek overlay pada skor 4-5 dengan JARAK minimal 6 detik antar overlay (total maks {max_ov}).
2. "hook_lines": Array 2 string (maks 2-3 kata per string). Pilih frasa paling sensasional/mengejutkan dari awal transkrip. DILARANG pakai tanggal/bulan/hari.
3. "topic": 2-4 kata topik utama.
4. "cta_pertanyaan": Ambil pertanyaan dari akhir transkrip.
5. "keywords": Array 5-8 string kata kunci visual.
6. "fakta_konkret": Array 3-5 fakta dari transkrip yang mengandung data/angka/nama spesifik.

PILIHAN TIPE OVERLAY:
- "roto_typo": Teks raksasa di belakang subjek. Field: "lines": ["TEKS ATAS", "TEKS BAWAH"].
- "kinetic_typo": Teks dinamis. Field: "kicker": "KATA KUNCI", "lines": ["BARIS 1", "BARIS 2"].
- "marker_quote": Kutipan bergaris. Field: "badge": "FAKTA", "text": "Isi kutipan maks 50 karakter".
- "stat_counter": Angka berjalan. Field: "value": 100, "label": "KORBAN", "prefix": "", "suffix": "%".
- "floating_card": Kartu mengambang. Field: "badge": "DATA", "value": "ANGKA", "label": "SUB".
- "camera_beat": Fokus kamera. Field: "label": "FOKUS".

OUTPUT HARUS BERUPA JSON VALID DENGAN STRUKTUR SEPERTI INI:
{{
  "theme": "bumi",
  "topic": "...",
  "hook_lines": ["...", "..."],
  "cta_pertanyaan": "...",
  "fakta_konkret": ["...", "..."],
  "keywords": ["...", "..."],
  "scenes": [
    {{
      "narasi": "...",
      "visual_literal": "...",
      "keyword_cari": "...",
      "skor_penting": 5,
      "overlay": {{
        "type": "kinetic_typo",
        "trigger": "kata pemicu dari narasi",
        "kicker": "...",
        "lines": ["...", "..."],
        "alasan": "..."
      }}
    }}
  ]
}}
"""
        try:
            print("[Planner] Mode API Claude (Super Prompt)...")
            raw_plan = _call_claude_api(client, prompt, model)
            base_plan = _sanitize_plan(raw_plan)
            base_plan["plan_source"] = "claude"
        except Exception as e:
            print(f"[Planner] API gagal, fallback offline: {str(e)[:200]}")
            base_plan = smart_parser.extract_highlights_offline(text)
    else:
        print("[Planner] Mode OFFLINE (smart_parser).")
        base_plan = smart_parser.extract_highlights_offline(text)

    merged = smart_parser.merge_with_tags(base_plan, parsed_tags)

    if not merged.get("scenes"):
        raise ValueError("Plan tidak memiliki scenes valid.")
    if not merged.get("overlays"):
        merged["overlays"] = _overlays_from_scenes(merged)
    return merged


def _overlays_from_scenes(plan: Dict[str, Any]) -> List[Dict[str, Any]]:
    if plan.get("overlays"):
        return list(plan["overlays"])
    out: List[Dict[str, Any]] = []
    for sc in plan.get("scenes", []):
        ov = sc.get("overlay")
        if isinstance(ov, dict) and ov.get("type"):
            out.append(ov)
    return out


def scan_local_clips(proj_dir: str, work_dir: str, extract_frames: bool = True) -> List[dict]:
    frames_root = os.path.join(work_dir, "frames")
    os.makedirs(frames_root, exist_ok=True)
    cands = [
        p for p in sorted(glob.glob(f"{proj_dir}/*"))
        if p.lower().endswith(VID_EXT + IMG_EXT)
        and not os.path.basename(p).lower().startswith(SKIP_PREFIXES)
    ]
    clips: List[dict] = []
    for p in cands:
        name = os.path.basename(p)
        try:
            info = probe(p)
        except Exception as e:
            print(f"(!) Lewati {name} (tidak terbaca): {str(e)[:120]}")
            continue
        if not info.get("w"):
            print(f"(!) Lewati {name} (tanpa stream video)")
            continue
        is_img = p.lower().endswith(IMG_EXT)
        if is_img:
            info["dur"] = STILL_DUR
        key = re.sub(r"\W", "_", name)
        info.update(path=p, name=name, key=key, is_img=is_img)
        d = os.path.join(frames_root, key)
        os.makedirs(d, exist_ok=True)
        if extract_frames and not glob.glob(f"{d}/*.jpg"):
            if is_img:
                sh(["ffmpeg", "-y", "-v", "error", "-i", p,
                    "-vf", "scale=480:-2", "-q:v", "4", f"{d}/0001.jpg"])
            else:
                total = info.get("dur") or 0.0
                for n_i, frac in enumerate((0.1, 0.37, 0.63, 0.9), 1):
                    sh(["ffmpeg", "-y", "-v", "error",
                        "-ss", f"{total * frac:.2f}", "-i", p,
                        "-frames:v", "1", "-vf", "scale=480:-2",
                        "-q:v", "4", f"{d}/{n_i:04d}.jpg"], check=False)
        info["frames"] = sorted(glob.glob(f"{d}/*.jpg"))
        clips.append(info)
    return clips


def _is_news_image_name(name: str) -> bool:
    return bool(re.match(r"^(?:(?:01|02)_)?berita_.*\.(?:png|jpg)$", name.lower()))


def _gemini_vision_label(frames: List[str], clip_name: str):
    return None


def _local_broll_matcher(kals: List[dict], klips: List[dict]) -> Dict[str, Any]:
    if not klips:
        return {"pilihan": []}

    pilihan: List[dict] = []
    used_clips = set()
    for idx, k in enumerate(kals):
        available = [c for c in klips if c["id"] not in used_clips] or klips
        best_c = max(
            available,
            key=lambda c: smart_parser.clip_match_score(
                f'{k.get("kalimat", "")} {k.get("keyword", "")}',
                c.get("nama_file", ""), c.get("deskripsi_visual", ""),
            ),
        )
        used_clips.add(best_c["id"])
        best_sc = smart_parser.clip_match_score(
            f'{k.get("kalimat", "")} {k.get("keyword", "")}',
            best_c.get("nama_file", ""), best_c.get("deskripsi_visual", ""),
        )
        trig = " ".join(re.sub(r"[^a-zA-Z0-9\s]", "", k.get("kalimat", "").lower()).split()[:4])
        pilihan.append({
            "no": k.get("no", idx + 1), "kalimat": k.get("kalimat", ""),
            "frasa_trigger": trig, "id_klip": best_c["id"], "alasan": f"Kecocokan kata kunci ({best_sc} poin)",
        })
    return {"pilihan": pilihan}


def run_auto_broll(
    client, clips: List[dict], unit_texts: List[str], words: List[dict],
    proj_dir: str, model: str = "claude-sonnet-4-6",
    scenes: Optional[List[dict]] = None,
) -> Dict[str, str]:
    cache_p = os.path.join(proj_dir, "clip_labels.json")
    try:
        cache = json.load(open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else {}
    except Exception:
        cache = {}

    dirty = False
    for c in clips:
        sz = os.path.getsize(c["path"])
        if c["name"] in cache and cache[c["name"]].get("size") == sz and cache[c["name"]].get("deskripsi"):
            continue
        try:
            out = _gemini_vision_label(c.get("frames") or [], c["name"])
            if out and out.get("deskripsi"):
                cache[c["name"]] = {"size": sz, **out}
            else:
                clean_nm = re.sub(r"^\d+_", "", os.path.splitext(c["name"])[0]).replace("_", " ")
                cache[c["name"]] = {"size": sz, "deskripsi": clean_nm, "tag": clean_nm.split(), "ada_orang": True, "wajah_jelas": False}
            dirty = True
        except Exception as e:
            print(f"(!) Gagal label {c['name']}: {str(e)[:140]}")
            clean_nm = re.sub(r"^\d+_", "", os.path.splitext(c["name"])[0]).replace("_", " ")
            cache[c["name"]] = {"size": sz, "deskripsi": clean_nm, "tag": clean_nm.split(), "ada_orang": True, "wajah_jelas": False}
            dirty = True

    if dirty:
        with open(cache_p, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False, indent=2)

    ids = {f"K{i + 1:02d}": c for i, c in enumerate(clips)}
    klip_list = [
        {
            "id": k, "nama_file": c["name"],
            "deskripsi_visual": cache.get(c["name"], {}).get("deskripsi", c["name"]),
            "ada_orang": cache.get(c["name"], {}).get("ada_orang", False),
        }
        for k, c in ids.items()
    ]

    if scenes:
        kal_list = [
            {"no": idx + 1, "kalimat": sc.get("narasi", ""), "visual_yang_dibutuhkan": sc.get("visual_literal", ""), "keyword": sc.get("keyword_cari", "")}
            for idx, sc in enumerate(scenes) if sc.get("narasi")
        ]
    else:
        kal_list = [{"no": idx + 1, "kalimat": u, "visual_yang_dibutuhkan": u} for idx, u in enumerate(unit_texts)]

    hints: Dict[str, str] = {}
    scene_pairs: List[dict] = []

    use_api = (
        client is not None
        and os.environ.get("USE_API", "").strip().lower() in ("1", "true", "yes", "on")
    )
    numbered_clips = sorted(
        (clip for clip in clips if smart_parser.numbered_footage_number(clip["name"]) is not None),
        key=lambda clip: smart_parser.numbered_footage_number(clip["name"]),
    )

    try:
        if numbered_clips:
            print("[B-roll] Urutan footage bernomor dikunci; pencocokan Claude dilewati.")
            res_match = {"pilihan": []}
        elif False and use_api and klip_list:  # Claude clip reshuffle disabled
            # ── PROMPT MATCHING BROLL CLAUDE ──
            match_prompt = f"""Kamu adalah asisten editor dokumenter. Pasangkan SETIAP kalimat narasi dengan 1 klip video/gambar yang PALING MEMBUKTIKAN isi kalimat tersebut.

DAFTAR KALIMAT:
{json.dumps(kal_list, ensure_ascii=False)}

DAFTAR KLIP TERSEDIA:
{json.dumps(klip_list, ensure_ascii=False)}

ATURAN:
- Pasangkan setiap "no" dengan 1 "id_klip" (K01, K02, dst).
- Gunakan semua klip unik sebelum mengulang klip mana pun.
- Cocokkan nama tokoh yang disebut secara spesifik dengan nama file/label klipnya.
- Hindari klip wawancara/talking-head untuk narasi tentang alam atau produk kecuali relevan.

OUTPUT JSON VALID:
{{
  "pilihan": [
    {{"no": 1, "kalimat": "...", "frasa_trigger": "...", "id_klip": "K01", "alasan": "..."}}
  ]
}}
"""
            res_match = _call_claude_api(client, match_prompt, model)
        else:
            res_match = _local_broll_matcher(kal_list, klip_list)

        proposed = {
            int(p["no"]): p for p in res_match.get("pilihan", [])
            if str(p.get("no", "")).isdigit()
        }
        used_clips = set()
        news_clips = [
            clip for clip in clips
            if re.match(r"\d{2}_berita_", clip["name"].lower())
        ]
        for scene_index, k in enumerate(kal_list):
            kal_txt = str(k.get("kalimat") or "").strip()
            preferred = ids.get(proposed.get(int(k["no"]), {}).get("id_klip"))
            available = [c for c in clips if c["name"] not in used_clips] or clips
            if numbered_clips:
                best_c = numbered_clips[scene_index % len(numbered_clips)]
            elif scene_index == 0 and news_clips:
                best_c = news_clips[0]
            else:
                best_c = max(
                    available,
                    key=lambda c: smart_parser.clip_match_score(
                        f'{kal_txt} {k.get("keyword", "")}',
                        c["name"], cache.get(c["name"], {}).get("deskripsi", ""),
                    ) + (2 if preferred and c["name"] == preferred["name"] else 0),
                )
            used_clips.add(best_c["name"])
            p = proposed.get(int(k["no"]), {})
            trig = str(p.get("frasa_trigger") or "").strip()
            if not trig and kal_txt:
                trig = " ".join(re.sub(r"[^a-zA-Z0-9\s]", "", kal_txt.lower()).split()[:4])
            if trig:
                hints[trig] = best_c["name"]
            scene_pairs.append({
                "no": k.get("no"), "kalimat": kal_txt,
                "klip": best_c["name"], "alasan": str(p.get("alasan") or "").strip(),
            })
    except Exception as e:
        print(f"(!) Pencocokan B-roll gagal: {str(e)[:180]}")

    try:
        with open(os.path.join(proj_dir, "scene_pairs.json"), "w", encoding="utf-8") as fh:
            json.dump(scene_pairs, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return hints


def apply_edit_command(state: dict, raw_cmd: str) -> dict:
    m = re.match(r"\s*(/\w+)\s*(?:\|\s*)?(.*)$", raw_cmd or "", re.S)
    if not m:
        return state
    cmd, arg = m.group(1).lower(), m.group(2).strip()
    if "|" in arg:
        _, arg = arg.split("|", 1)
        arg = arg.strip()

    if cmd == "/hapus":
        nums: set = set()
        for tok in re.split(r"[,\s]+", arg):
            if "-" in tok:
                a, b = tok.split("-", 1)
                if a.isdigit() and b.isdigit():
                    nums.update(range(int(a), int(b) + 1))
            elif tok.isdigit():
                nums.add(int(tok))
        state["overlays"] = [o for i, o in enumerate(state.get("overlays", []), 1) if i not in nums]

    elif cmd == "/tema":
        t = arg.lower()
        if t in THEMES:
            state["theme"] = t

    elif cmd == "/hook":
        state["hook_lines"] = [] if arg == "-" else [h.strip().upper() for h in arg.split("|") if h.strip()]

    elif cmd == "/cta":
        state["cta_text"] = "" if arg == "-" else arg.upper()

    elif cmd == "/klip":
        items = list(state.get("clip_hints", {}).items())
        scene_pairs = state.get("scene_pairs", [])
        usable = state.get("usable_names", [])
        for chunk in arg.split(";"):
            chunk = chunk.strip()
            if not chunk or "=" not in chunk:
                continue
            k, v = [x.strip() for x in chunk.split("=", 1)]
            if not k or not v:
                continue
            matched_name = next((nm for nm in usable if nm.lower() == v.lower()), None) or next((nm for nm in usable if v.lower() in nm.lower()), None)
            if not matched_name:
                continue
            if k.isdigit():
                idx = int(k)
                if scene_pairs:
                    if not 1 <= idx <= len(scene_pairs):
                        continue
                    scene_pairs[idx - 1]["klip"] = matched_name
                    if idx <= len(items):
                        items[idx - 1] = (items[idx - 1][0], matched_name)
                else:
                    if not 1 <= idx <= len(items):
                        continue
                    items[idx - 1] = (items[idx - 1][0], matched_name)
            else:
                items.append((k, matched_name))
        state["clip_hints"] = dict(items)

    elif cmd == "/buang_klip":
        bad = {x.strip().lower() for x in arg.split(",") if x.strip()}
        state["excluded_clips"] = list(set(state.get("excluded_clips", [])) | bad)
        state["clip_hints"] = {f: nm for f, nm in state.get("clip_hints", {}).items() if not any(b in nm.lower() for b in bad)}

    return state


def _build_sfx_stem(sfx_events: List[tuple], dur: float, SR: int) -> np.ndarray:
    stem = np.zeros((int(dur * SR) + SR, 2), dtype=np.float32)
    aliases = {"hit": "thud", "whoosh": "swipe"}
    cache: Dict[str, Optional[np.ndarray]] = {}
    for t_ev, variant in sfx_events:
        filename = aliases.get(variant, variant)
        if filename not in cache:
            sfx_path = os.path.join(
                os.path.dirname(__file__), "public", "sfx", f"{filename}.mp3"
            )
            try:
                cache[filename] = load_sfx_segment(
                    sfx_path, sample_rate=SR, gain_db=cfg.SFX_GAIN_DB
                )
            except Exception as error:
                print(f"[sfx] Gagal membaca {filename}.mp3, dilewati: {error}")
                cache[filename] = None
        seg = cache[filename]
        if seg is None:
            continue
        st = int(t_ev * SR)
        if st < len(stem):
            end = min(st + len(seg), len(stem))
            stem[st:end] += seg[:end - st]
    return stem[:int(dur * SR)]


def _safe_rm(path: str) -> None:
    try:
        if os.path.isfile(path):
            os.remove(path)
        elif os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
    except Exception as e:
        print(f"[cleanup] gagal hapus {path}: {str(e)[:120]}")


def render_final_video(state: dict, proj_dir: str, work_dir: str, remo_dir: str = REMOTION_DIR) -> str:
    os.makedirs(work_dir, exist_ok=True)
    studio_style = os.environ.get("STUDIO_STYLE") == "1"
    use_modular = os.environ.get("USE_MODULAR_DIRECTOR", "").strip().lower() in ("1", "true", "yes", "on")
    vo_path = os.path.join(work_dir, "VO_padat.wav")
    audio_cands = sorted(glob.glob(f"{proj_dir}/*.mp3") + glob.glob(f"{proj_dir}/*.m4a") + glob.glob(f"{proj_dir}/*.wav"))
    vo_source = audio_cands[0] if audio_cands else None
    vo_path = prepare_vo(vo_source, work_dir, proj_dir, cached_path=vo_path)

    vo_info = probe(vo_path)
    dur = vo_info["dur"]
    assert dur > 1.0, "Durasi VO terlalu pendek."
    n_frames = round(dur * FPS)

    words = state["words"]
    units = state["units"]
    keywords = state.get("keywords", [])
    theme_name = cfg.safe_theme(state.get("theme", ""))
    topic = state.get("topic", "video")
    hook_lines = state.get("hook_lines", [])
    cta_text = state.get("cta_text", "")
    excluded = {x.lower() for x in state.get("excluded_clips", [])}

    caps = build_captions(words, units, keywords, dur)
    ovs = [dict(overlay) for overlay in state["overlays"]]
    for overlay in ovs:
        _normalize_overlay_type(overlay)
    if hook_lines:
        hook_t0 = 0.15
        ovs.append({
            "type": "kinetic_typo", "t0": hook_t0,
            "t1": min(dur, hook_t0 + (3.2 if IS_LONG else 2.8)),
            "lines": hook_lines,
            "sfx": "click" if theme_name == "vox" else "thud",
            "_fixed": True,
        })
    if cta_text:
        cta_t0 = max(0.0, dur - 3.2)
        ovs.append({
            "type": "kinetic_typo", "t0": cta_t0,
            "t1": min(dur, cta_t0 + 3.0), "lines": [cta_text],
            "sfx": "ding", "_fixed": True, "_is_cta": True,
        })
    ovs.sort(key=lambda overlay: (overlay["t0"], not bool(overlay.get("_fixed"))))

    sfx_events: List[tuple] = []
    for o in ovs:
        t0 = round(o["t0"], 2)
        variant = (
            cfg.SFX_VOX_BY_TYPE.get(o["type"])
            if theme_name == "vox" else None
        ) or o.get("sfx") or SFX_DEFAULT_FOR_TYPE.get(o["type"], "hit")
        if variant not in SFX_VARIANTS:
            variant = "hit"
        sfx_events.append((t0, variant))
    sfx_events.sort()

    clips = [c for c in scan_local_clips(proj_dir, work_dir, extract_frames=False) if not any(ex in c["name"].lower() for ex in excluded)]
    news_image_sources = {
        clip["key"]: clip["path"]
        for clip in clips
        if clip.get("is_img") and _is_news_image_name(clip.get("name", ""))
    }
    vox_news_sources = {
        key: path for key, path in news_image_sources.items()
        if theme_name == "vox"
    }
    assert clips, "Tidak ada klip B-roll tersisa untuk dirender!"
    clips = prepare_still_clips(clips, work_dir)

    hook_cut = 2.2 if IS_LONG else 1.4
    body_cut = 4.2 if IS_LONG else 2.4
    hook_window = 5.0 if IS_LONG else 3.0
    grade = "eq=contrast=1.04:saturation=1.05:gamma_r=1.03:gamma_b=0.96,colorbalance=rm=0.03:bm=-0.03"
    scene_pairs = state.get("scene_pairs", [])
    if scene_pairs:
        shots = build_shot_timeline(
            scene_pairs, words, dur, clips, FPS, hook_lines=hook_lines,
        )
    else:
        cut_ts = [0.0]
        while cut_ts[-1] < dur - 0.01:
            step = hook_cut if cut_ts[-1] < hook_window else body_cut
            if dur - (cut_ts[-1] + step) < 1.5:
                step = dur - cut_ts[-1]
            cut_ts.append(min(cut_ts[-1] + step, dur))
        bounds = [round(t * FPS) for t in cut_ts]
        bounds[-1] = n_frames
        shots = []
        for index, (first, last) in enumerate(zip(bounds, bounds[1:])):
            clip = clips[index % len(clips)]
            frames = last - first
            shot_dur = frames / FPS
            loop = float(clip.get("dur") or 0.0) < shot_dur
            shots.append({
                "i": index, "clip": clip, "ss": 0.0, "dur": shot_dur,
                "frames": frames, "t": first / FPS, "loop": loop,
            })

    for shot in shots:
        is_news_image = shot["clip"]["key"] in vox_news_sources
        if shot["i"] == 0:
            if shot["clip"].get("still"):
                sfx_events.append((shot["t"], "shutter"))
        else:
            transition_sfx = "shutter" if shot["clip"].get("still") else "swipe"
            sfx_events.append((shot["t"], transition_sfx))
        if theme_name == "vox" and is_news_image:
            sfx_events.append((shot["t"], "paper"))

    shots_dir = os.path.join(work_dir, "shots")
    os.makedirs(shots_dir, exist_ok=True)

    phone_png = os.path.join(work_dir, "phone.png")
    if not IS_LONG and not os.path.exists(phone_png):
        sd = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sd).rounded_rectangle([80, 427, 1000, 962], radius=56, fill=(0, 0, 0, 130))
        l_ph = sd.filter(ImageFilter.GaussianBlur(18))
        d_ph = ImageDraw.Draw(l_ph)
        d_ph.rounded_rectangle([80, 413, 1000, 948], radius=56, fill=(17, 17, 17, 255), outline=(64, 64, 64, 255), width=3)
        hole = Image.new("L", (W, H), 255)
        ImageDraw.Draw(hole).rounded_rectangle([100, 433, 980, 928], radius=26, fill=0)
        l_ph.putalpha(Image.fromarray(np.minimum(np.array(l_ph.getchannel("A")), np.array(hole)).astype(np.uint8)))
        l_ph.save(phone_png)

    scale_up_w = int(W * 1.5)
    scale_up_h = int(H * 1.5)
    n_sh = len(shots)

    def render_shot(s: dict) -> str:
        c, fr = s["clip"], s["frames"]
        is_news_image = c["key"] in news_image_sources
        out_p = os.path.join(shots_dir, f"s{s['i']:03d}.mp4")
        kin = cut_kind(s["i"] - 1) if s["i"] > 0 else None
        kout = cut_kind(s["i"]) if s["i"] < n_sh - 1 else None
        still = bool(c.get("still"))
        drift = 0.0 if still else DRIFT
        pre = ["-stream_loop", "-1"] if s["loop"] else []
        input_path = news_image_sources.get(c["key"], c["path"])
        if c["is_img"] or is_news_image: pre = ["-loop", "1"]
        base = ["ffmpeg", "-y", "-v", "error"] + pre + ["-ss", f"{s['ss']:.3f}", "-t", f"{s['dur'] + 0.4:.3f}", "-i", input_path, "-an"]
        out = ["-frames:v", str(fr), "-r", "30", "-c:v", "libx264", "-crf", "16", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out_p]

        if IS_LONG:
            g = "" if still else f"{grade},"
            if c.get("vertical", False) and not still:
                fc = (f"[0:v]fps=30,{grade},split=2[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=35:6,eq=brightness=-0.12[bg];[b]scale=-2:{H}:flags=lanczos[fg];[bg][fg]overlay=x='(W-w)/2':y='(H-h)/2',scale={scale_up_w}:{scale_up_h},{motion_filter(fr, drift, kin, kout)},format=yuv420p[v]")
                sh(base + ["-filter_complex", fc, "-map", "[v]"] + out)
            else:
                vf = f"fps=30,{g}scale={scale_up_w}:{scale_up_h}:force_original_aspect_ratio=increase,crop={scale_up_w}:{scale_up_h},{motion_filter(fr, drift, kin, kout)},format=yuv420p"
                sh(base + ["-vf", vf] + out)
        else:
            if is_news_image:
                fc = (
                    f"[0:v]split=2[a][b];"
                    f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,"
                    f"crop={W}:{H},boxblur=40:8,eq=brightness=-0.16[bg];"
                    f"[b]scale=960:1920:force_original_aspect_ratio=decrease:flags=lanczos[fg];"
                    f"[bg][fg]overlay=(W-w)/2:(H-h)/2:format=auto,"
                    f"scale={scale_up_w}:{scale_up_h},"
                    f"{motion_filter(fr, 0.0, kin, kout)},format=yuv420p[v]"
                )
                sh(base + ["-filter_complex", fc, "-map", "[v]"] + out)
            elif c.get("vertical", True):
                g = "" if still else f"{grade},"
                vf = f"fps=30,{g}scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,{motion_filter(fr, drift, kin, kout)},format=yuv420p"
                sh(base + ["-vf", vf] + out)
            else:
                zp = f"zoompan=z='1+{DRIFT}*on/{max(fr - 1, 1)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=880x495:fps=30"
                fc = (f"[0:v]fps=30,{grade},split=2[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:6,eq=brightness=-0.12[bg];[b]scale=880:495:force_original_aspect_ratio=increase,crop=880:495,{zp}[fg];[bg][fg]overlay=100:433[t];[t][1:v]overlay=0:0:format=auto,format=yuv420p[v0];[v0]scale=1620:2880,{motion_filter(fr, 0.0, kin, kout)},format=yuv420p[v]")
                inp = base[:-1] + ["-loop", "1", "-i", phone_png, "-an"]
                sh(inp + ["-filter_complex", fc, "-map", "[v]"] + out)
        return out_p

    workers = max(1, min(4, os.cpu_count() or 2))
    print(f"Memotong {n_sh} shot B-roll ({workers} paralel)...")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(render_shot, s) for s in shots]
        try:
            for f in as_completed(futs): f.result()
        except Exception:
            for f in futs: f.cancel()
            raise

    list_txt = os.path.join(work_dir, "list.txt")
    with open(list_txt, "w") as fh:
        for s in shots:
            shot_p = os.path.join(shots_dir, f"s{s['i']:03d}.mp4")
            fh.write(f"file '{_concat_quote(shot_p)}'\n")
    base_mp4 = os.path.join(work_dir, "base.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_txt, "-c", "copy", base_mp4])
    _safe_rm(shots_dir); _safe_rm(list_txt)

    try:
        from remotion_builder import prepare_remotion_project
    except ImportError as e:
        raise RuntimeError(f"Gagal import remotion_builder: {e}")

    roto_video_path = os.path.join(proj_dir, "roto_fg.webm")
    has_talking_head = os.path.isfile(roto_video_path)
    prepare_remotion_project(
        remo_dir,
        is_long=IS_LONG,
        theme=theme_name,
        roto_video_path=roto_video_path if has_talking_head else None,
    )
    os.makedirs(f"{remo_dir}/out", exist_ok=True); os.makedirs(f"{remo_dir}/public", exist_ok=True)

    _hex = lambda t: "#%02X%02X%02X" % tuple(t)
    _t = THEMES[theme_name]
    t_props = {
        "name": theme_name,
        "hex": {"green": _hex(_t["g"]), "dark": _hex(_t["d"]), "mid": _hex(_t["m"]), "cream": _hex(_t["c"]), "orange": _hex(_t["a"]), "black": _hex(_t["k"]), "red": _hex(_t.get("red", _t["a"]))},
        "vars": {"--g": "%d,%d,%d" % _t["g"], "--d": "%d,%d,%d" % _t["d"], "--a": "%d,%d,%d" % _t["a"], "--c": "%d,%d,%d" % _t["c"], "--v": "%d,%d,%d" % _t["v"]},
    }

    news_cards: List[dict] = []
    if theme_name == "vox":
        for index, shot in enumerate(shots):
            clip = shot["clip"]
            source_path = vox_news_sources.get(clip["key"])
            if not source_path:
                continue
            extension = os.path.splitext(source_path)[1].lower()
            public_name = f"vox_news_{index:03d}{extension}"
            shutil.copy2(
                source_path,
                os.path.join(remo_dir, "public", public_name),
            )
            news_cards.append({
                "src": public_name,
                "t0": shot["t"],
                "dur": shot["dur"],
                "source": "BERITA",
            })

    glass_src = None
    blur_p = f"{remo_dir}/public/base_blur.mp4"
    backdrop_video_file = ""
    if has_talking_head:
        backdrop_video_file = "talking_head_backdrop.mp4"
        shutil.copy2(
            base_mp4,
            os.path.join(remo_dir, "public", backdrop_video_file),
        )
    try:
        bw, bh = (480, 270) if IS_LONG else (270, 480)
        sh(["ffmpeg", "-y", "-v", "error", "-i", base_mp4, "-vf", f"scale={bw}:{bh}:flags=area,gblur=sigma=2.2,scale={W}:{H}:flags=bicubic,eq=brightness=-0.04", "-an", "-c:v", "libx264", "-crf", "24", "-preset", "veryfast", "-g", "15", "-pix_fmt", "yuv420p", blur_p])
        glass_src = "base_blur.mp4"
    except Exception as e:
        print(f"[peringatan] Latar kaca dilewati: {str(e)[:200]}")

    conc = str(RENDER_CONCURRENCY)
    roto_tmp_files: List[str] = []
    try:
        from roto_helper import extract_roto_layer
    except ImportError:
        extract_roto_layer = None

    if extract_roto_layer:
        for idx_ov, o in enumerate(ovs):
            if o.get("type") == "roto_typo":
                seg_dur = max(0.4, o["t1"] - o["t0"])
                seg_mp4 = os.path.join(work_dir, f"roto_in_{idx_ov}.mp4")
                roto_name = f"roto_{idx_ov}.webm"
                roto_out = os.path.join(remo_dir, "public", roto_name)
                roto_tmp_files.append(seg_mp4)
                try:
                    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{o['t0']:.3f}", "-t", f"{seg_dur:.3f}", "-i", base_mp4, "-an", "-c:v", "libx264", "-crf", "18", "-preset", "ultrafast", "-pix_fmt", "yuv420p", seg_mp4])
                    if extract_roto_layer(seg_mp4, roto_out, fps=FPS):
                        o["rotoSrc"] = roto_name
                        print(f"[roto] Layer subjek aktif: {roto_name}")
                    else:
                        o["_rotoDisabled"] = True
                        print(f"[roto] Fallback ke teks biasa untuk overlay #{idx_ov + 1}")
                except Exception as e:
                    o["_rotoDisabled"] = True
                    print(f"[roto] Gagal overlay #{idx_ov + 1}, fallback: {str(e)[:120]}")

    legacy_ovs = ovs
    studio_overlay_file = None
    if studio_style:
        from studio_adapter import build_studio_props, studio_overlay_indices

        studio_props = build_studio_props(
            ovs, dur, FPS, "long" if IS_LONG else "short"
        )
        studio_indices = set(studio_overlay_indices(ovs, dur))
        legacy_ovs = [
            overlay for index, overlay in enumerate(ovs) if index not in studio_indices
        ]
        with open(f"{remo_dir}/studio_props.json", "w") as fh:
            json.dump(studio_props, fh, sort_keys=True)

    def render_overlay(glass):
        props = {"overlays": legacy_ovs, "fps": FPS, "durationInFrames": n_frames, "images": [], "newsCards": news_cards, "captions": caps, "theme": t_props, "glassSrc": glass, "applyGlobalRig": RIG_ENABLED}
        props["hasTalkingHead"] = has_talking_head
        if has_talking_head:
            props["rotoVideoFile"] = "roto_fg.webm"
            props["backdropVideoFile"] = backdrop_video_file
        with open(f"{remo_dir}/props.json", "w") as fh: json.dump(props, fh, sort_keys=True)

        ov_file, codec = f"{remo_dir}/out/overlay.webm", "vp9"
        try:
            sh(["npx", "remotion", "render", "src/index.ts", "Overlay", ov_file, "--props=props.json", "--codec=vp9", "--pixel-format=yuva420p", "--image-format=png", "--crf=18", "--overwrite", f"--concurrency={conc}"], cwd=remo_dir)
        except Exception as e:
            print(f"[peringatan] VP9 gagal ({str(e)[-300:]}); beralih ke ProRes 4444...")
            codec = "prores"
            ov_file = f"{remo_dir}/out/overlay.mov"
            sh(["npx", "remotion", "render", "src/index.ts", "Overlay", ov_file, "--props=props.json", "--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png", "--overwrite", f"--concurrency={conc}"], cwd=remo_dir)
        return ov_file, codec

    def render_studio_overlay(codec):
        studio_file = f"{remo_dir}/out/studio_overlay.webm" if codec == "vp9" else f"{remo_dir}/out/studio_overlay.mov"
        command = [
            "npx", "remotion", "render", "src/index-studio.ts", "StudioOverlay",
            studio_file, "--props=studio_props.json", "--image-format=png",
            "--overwrite", f"--concurrency={conc}",
        ]
        if codec == "vp9":
            command.extend([
                "--codec=vp9", "--pixel-format=yuva420p", "--crf=18",
            ])
        else:
            command.extend([
                "--codec=prores", "--prores-profile=4444",
                "--pixel-format=yuva444p10le",
            ])
        sh(command, cwd=remo_dir)
        return studio_file

    overlay_file, used_codec = None, "vp9"
    if not use_modular:
        try:
            overlay_file, used_codec = render_overlay(glass_src)
        except Exception as e:
            if glass_src is None: raise
            print(f"[peringatan] Render dgn latar kaca gagal ({str(e)[-300:]}); mengulang tanpa latar kaca...")
            overlay_file, used_codec = render_overlay(None)

        if studio_style:
            studio_overlay_file = render_studio_overlay(used_codec)

    if use_modular:
        try:
            from scripts.gemini_director import build_director_timeline
            whisper_words = [
                {"word": w.get("w", ""), "start": float(w.get("t0", 0.0)), "end": float(w.get("t1", 0.0))}
                for w in words if w.get("w")
            ]
            broll_files = []
            for idx_c, c in enumerate(clips):
                ext = os.path.splitext(c["path"])[1].lower()
                pub_broll = f"broll_{idx_c:03d}{ext}"
                shutil.copy2(c["path"], os.path.join(remo_dir, "public", pub_broll))
                broll_files.append(pub_broll)
            try:
                tl_data = build_director_timeline(whisper_words, broll_files, topic_context=topic)
                print("[ModularDirector] Timeline dibuat oleh Gemini AI Director!")
            except Exception as ge:
                print(f"[ModularDirector] Fallback timeline berurutan ({str(ge)[:120]})")
                fallback_scenes = []
                n_clips = max(1, len(broll_files))
                for idx_s, sh_item in enumerate(shots or [{"t": 0.0, "dur": dur}]):
                    t_start = round(float(sh_item["t"]), 3)
                    t_end = round(dur if idx_s == len(shots or [1]) - 1 else min(dur, float(sh_item["t"] + sh_item["dur"])), 3)
                    b_src = broll_files[idx_s % n_clips] if broll_files else ""
                    is_vid = not b_src.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
                    if idx_s == 0:
                        fallback_scenes.append({
                            "id": "scene_01", "component": "HookOpener",
                            "start_sec": t_start, "end_sec": t_end,
                            "sfx": {"file": "sfx/hit_deep.wav", "volume": 0.25, "delay_frames": 1},
                            "props": {"badge": "DOKUMENTER", "headline": " ".join(hook_lines) if hook_lines else topic.upper(), "subheadline": "", "bgVideoSrc": b_src},
                        })
                    elif idx_s == len(shots or [1]) - 1 and cta_text:
                        fallback_scenes.append({
                            "id": f"scene_{idx_s + 1:02d}", "component": "SoftProductSpotlight",
                            "start_sec": t_start, "end_sec": t_end,
                            "sfx": {"file": "sfx/chime_soft.wav", "volume": 0.20, "delay_frames": 0},
                            "props": {"badge": "PERLENGKAPAN", "productName": "Dry Bag & Sandal Gunung", "benefitLine": "Siapkan perlengkapan aman di jalur sungai", "ctaHint": cta_text, "bgVideoSrc": b_src},
                        })
                    else:
                        fallback_scenes.append({
                            "id": f"scene_{idx_s + 1:02d}", "component": "FramedMediaCard",
                            "start_sec": t_start, "end_sec": t_end, "sfx": None,
                            "props": {"mediaSrc": b_src, "isVideo": is_vid, "locationTag": topic.upper(), "caption": ""},
                        })
                tl_data = {"total_duration_sec": dur, "words": whisper_words, "scenes": fallback_scenes}
            tl_data["total_duration_sec"] = dur
            mod_props = {"timeline": tl_data, "durationInFrames": n_frames}
            with open(os.path.join(remo_dir, "modular_props.json"), "w", encoding="utf-8") as mfh:
                json.dump(mod_props, mfh, ensure_ascii=False)
            mod_mp4 = os.path.join(remo_dir, "out", "modular_base.mp4")
            sh(["npx", "remotion", "render", "src/index.ts", "ModularDirector", mod_mp4, "--props=modular_props.json", "--codec=h264", "--crf=17", "--overwrite", f"--concurrency={conc}"], cwd=remo_dir)
            if os.path.isfile(mod_mp4) and os.path.getsize(mod_mp4) > 10000:
                shutil.copy2(mod_mp4, base_mp4)
                print("[ModularDirector] Base video berhasil diganti dengan 10 komponen modular!")
        except Exception as me:
            print(f"[ModularDirector] Gagal, beralih ke overlay standar: {str(me)[:200]}")
            overlay_file, used_codec = render_overlay(glass_src)

    for p in roto_tmp_files: _safe_rm(p)

    SR = 48000
    stem = _build_sfx_stem(sfx_events, dur, SR)
    stem_wav = os.path.join(work_dir, "SFX_stem.wav")
    wavfile.write(stem_wav, SR, stem.astype(np.float32))

    mix_wav = os.path.join(work_dir, "mix.wav")
    pan = "pan=stereo|c0=c0|c1=c0" if vo_info.get("ch", 1) == 1 else "pan=stereo|c0=0.5*c0+0.5*c1|c1=0.5*c0+0.5*c1"
    gain = 0.0
    for _ in range(cfg.LOUDNESS_MAX_ITER):
        fc = f"[0:a]aresample=48000,afade=t=in:d=0.01,acompressor=threshold=0.09:ratio=3:attack=4:release=60,volume={gain:.2f}dB,alimiter=limit=0.63:attack=2:release=30:level=0,{pan}[v];[v][1:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.7:level=0[m]"
        sh(["ffmpeg", "-y", "-v", "error", "-i", vo_path, "-i", stem_wav, "-filter_complex", fc, "-map", "[m]", "-ar", "48000", "-ac", "2", "-t", f"{dur:.4f}", mix_wav])
        lufs, _ = measure(mix_wav)
        if not math.isfinite(lufs) or abs(lufs - TARGET_LUFS) < cfg.LOUDNESS_TOLERANCE:
            break
        gain = max(-30.0, min(30.0, gain + (TARGET_LUFS - lufs)))

    slug = re.sub(r"[^a-z0-9]+", "_", str(topic).lower()).strip("_")[:40] or "video"
    prefix = "Long" if IS_LONG else "Short"
    out_name = f"{prefix}_{slug}.mp4"
    final_mp4 = os.path.join(work_dir, out_name)

    if overlay_file is None:
        fc_clean = "[0:v]format=yuv420p,vignette=angle=PI/4.5" + (f",noise=alls={GRAIN}:allf=t" if GRAIN else "") + "[v]"
        sh(["ffmpeg", "-y", "-v", "error", "-i", base_mp4, "-i", mix_wav, "-filter_complex", fc_clean, "-map", "[v]", "-map", "1:a", "-frames:v", str(n_frames), "-shortest", "-c:v", "libx264", "-crf", str(FINAL_CRF), "-maxrate", FINAL_MAXRATE, "-bufsize", "20M", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", final_mp4])
    else:
        legacy_overlay_in = ["-c:v", "libvpx-vp9", "-i", overlay_file] if used_codec == "vp9" else ["-i", overlay_file]
        if studio_overlay_file:
            studio_overlay_in = ["-c:v", "libvpx-vp9", "-i", studio_overlay_file] if used_codec == "vp9" else ["-i", studio_overlay_file]
            if has_talking_head:
                ov_in = legacy_overlay_in + studio_overlay_in
                fc_final = "[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto[base];[2:v]format=rgba[studio];[base][studio]overlay=0:0:format=auto,format=yuv420p,vignette=angle=PI/4.5" + (f",noise=alls={GRAIN}:allf=t" if GRAIN else "") + "[v]"
            else:
                ov_in = studio_overlay_in + legacy_overlay_in
                fc_final = "[1:v]format=rgba[studio];[2:v]format=rgba[ov];[0:v][studio]overlay=0:0:format=auto[base];[base][ov]overlay=0:0:format=auto,format=yuv420p,vignette=angle=PI/4.5" + (f",noise=alls={GRAIN}:allf=t" if GRAIN else "") + "[v]"
            audio_input = "3:a"
        else:
            ov_in = legacy_overlay_in
            fc_final = "[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p,vignette=angle=PI/4.5" + (f",noise=alls={GRAIN}:allf=t" if GRAIN else "") + "[v]"
            audio_input = "2:a"
        sh(["ffmpeg", "-y", "-v", "error", "-i", base_mp4] + ov_in + ["-i", mix_wav, "-filter_complex", fc_final, "-map", "[v]", "-map", audio_input, "-frames:v", str(n_frames), "-shortest", "-c:v", "libx264", "-crf", str(FINAL_CRF), "-maxrate", FINAL_MAXRATE, "-bufsize", "20M", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", final_mp4])

    try:
        _safe_rm(base_mp4); _safe_rm(blur_p); _safe_rm(mix_wav); _safe_rm(stem_wav)
        if overlay_file: _safe_rm(overlay_file)
        if studio_overlay_file: _safe_rm(studio_overlay_file)
        _safe_rm(os.path.join(work_dir, "stills")); _safe_rm(os.path.join(work_dir, "frames")); _safe_rm(os.path.join(work_dir, "phone.png"))
    except Exception as e:
        print(f"[cleanup] ringan gagal: {str(e)[:120]}")

    print(f"[render] selesai: {final_mp4} ({os.path.getsize(final_mp4) / (1024 * 1024):.1f} MB)")
    return final_mp4


__all__ = [
    "sh", "_concat_quote", "probe", "tighten_vo", "prepare_vo", "measure", "align_whisper",
    "DEFAULT_STYLE_NOTE", "THEMES", "ALLOWED_OVERLAY_TYPES",
    "run_auto_director", "scan_local_clips", "run_auto_broll",
    "apply_edit_command", "render_final_video",
    "norm", "similar", "find_trigger", "still_to_clip", "prepare_still_clips",
    "cut_kind", "motion_filter", "build_captions", "lock_overlays",
    "_normalize_overlay_type", "_safe_rm",
]
