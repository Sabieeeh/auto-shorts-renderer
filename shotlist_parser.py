"""
shotlist_parser.py — Parser tabel Waktu|VO|B-roll|Overlay menjadi struktur shot-level.
"""
import os
import re
import sys
import json
from typing import Any, Dict, List, Optional

_TIME_ROW = re.compile(r"^(\d+):(\d+)-(\d+):(\d+)")
_OV_MARKER = re.compile(r"\(\+(\d+)s\)")
_QUOTED = re.compile(r'"([^"]+)"')
_SHOT_SPLIT_LALU = re.compile(r",\s*lalu\s+(?:cut\s+(?:tajam\s+)?ke\s+)?", re.I)
_SHOT_SPLIT_CUT = re.compile(r",\s*cut\s+(?:tajam\s+)?ke\s+", re.I)
_LOKASI_BERLISENSI = re.compile(r"footage\s+berlisensi|footage\s+berita|dokumentasi\s+berlisensi", re.I)
_LOKASI_LOKAL = re.compile(r"dokumentasi\s+sendiri|footage\s+sendiri", re.I)

def _t(minute: str, sec: str) -> float:
    return int(minute) * 60 + int(sec)

def _parse_row(line: str) -> Optional[Dict[str, Any]]:
    if not line.strip(): return None
    parts = re.split(r"\t+", line)
    if len(parts) < 4: parts = re.split(r"\s{3,}", line)
    if len(parts) < 4: return None
    m = _TIME_ROW.match(parts[0].strip())
    if not m: return None
    return {
        "t0": _t(m.group(1), m.group(2)), "t1": _t(m.group(3), m.group(4)),
        "vo": parts[1].strip(), "broll": parts[2].strip(), "overlay": parts[3].strip(),
    }

def _split_broll(broll: str, min_words: int = 2) -> List[str]:
    if not broll.strip(): return []
    parts = _SHOT_SPLIT_LALU.split(broll)
    if len(parts) > 1: return [p.strip() for p in parts if p.strip()]
    parts = _SHOT_SPLIT_CUT.split(broll)
    if len(parts) > 1: return [p.strip() for p in parts if p.strip()]
    parts = [p.strip() for p in broll.split(",") if p.strip()]
    if len(parts) > 1 and all(len(p.split()) >= min_words for p in parts): return parts
    return [broll.strip()]

def _detect_role(desc: str) -> str:
    if _LOKASI_BERLISENSI.search(desc): return "licensed"
    if _LOKASI_LOKAL.search(desc): return "local"
    return "stock"

def _alloc_durations(shots: List[str], seg_dur: float) -> List[Dict[str, Any]]:
    if not shots: return []
    if len(shots) == 1:
        return [{"idx": 1, "desc": shots[0], "role": _detect_role(shots[0]), "t0": 0.0, "t1": round(seg_dur, 3)}]
    weights = [max(len(s.split()), 2) * (0.7 if i == 0 else 1.0) for i, s in enumerate(shots)]
    total_w = sum(weights) or 1
    result, t = [], 0.0
    for i, s in enumerate(shots):
        d = seg_dur * weights[i] / total_w
        t0 = round(t, 3); t += d; t1 = round(min(t, seg_dur), 3)
        result.append({"idx": i + 1, "desc": s, "role": _detect_role(s), "t0": t0, "t1": t1})
    result[-1]["t1"] = round(seg_dur, 3)
    return result

def _classify_overlay(quoted: str, rest: str, full_spec: str) -> Dict[str, Any]:
    low = full_spec.lower()
    title_m = re.search(r"(?:judul\s+besar|title)\s+([^\"+,]+?)(?:\s*\+|\s*sub\b|\s*,|$)", full_spec, re.I)
    title = title_m.group(1).strip() if title_m else ""
    if "lower third" in low: return {"type": "marker_quote", "badge": "INFO", "text": quoted or title, "_default_dur": 3.0}
    if "count-up" in low or "count up" in low or "angka" in low:
        num = re.search(r"(\d+)", full_spec)
        return {"type": "stat_counter", "value": int(num.group(1)) if num else 0, "label": quoted or title or full_spec[:24], "_default_dur": 3.0}
    if "peta" in low or "map" in low: return {"type": "map_pin_reveal", "payload": full_spec, "_default_dur": 5.0}
    if "timeline" in low: return {"type": "timeline", "payload": full_spec, "_default_dur": 4.5}
    if "terbelah" in low or "split" in low: return {"type": "split_screen", "payload": full_spec, "_default_dur": 4.0}
    if "diagram" in low or "zona" in low: return {"type": "zone_diagram", "payload": full_spec, "_default_dur": 4.5}
    if "daftar poin" in low or "checklist" in low: return {"type": "icon_checklist", "payload": full_spec, "_default_dur": 4.0}
    if "logo" in low or "subscribe" in low or "tombol" in low: return {"type": "cta_strip", "payload": quoted or title or full_spec[:24], "_default_dur": 2.5}
    if title and quoted and title.upper() != quoted.upper(): return {"type": "kinetic_typo", "lines": [title, quoted], "_default_dur": 3.0}
    if title: return {"type": "kinetic_typo", "lines": [title], "_default_dur": 2.5}
    if quoted: return {"type": "kinetic_typo", "lines": [quoted], "_default_dur": 2.2}
    return {"type": "kinetic_typo", "lines": [full_spec[:24]], "_default_dur": 2.0}

def _parse_one_overlay(raw_spec: str, offset: int, seg_t0: float, seg_dur: float) -> Dict[str, Any]:
    qm = _QUOTED.search(raw_spec)
    quoted = qm.group(1).strip() if qm else ""
    rest = raw_spec.replace(qm.group(0), "", 1).strip() if qm else raw_spec
    ov = _classify_overlay(quoted, rest, raw_spec)
    ov["offset"] = offset
    ov["t0"] = round(seg_t0 + offset, 3)
    ov["t1"] = round(min(seg_t0 + seg_dur, ov["t0"] + ov.get("_default_dur", 2.2)), 3)
    return ov

def _parse_overlay_cell(cell: str, seg_t0: float, seg_dur: float) -> List[Dict[str, Any]]:
    cell = (cell or "").strip()
    if not cell: return []
    markers = list(_OV_MARKER.finditer(cell))
    if not markers: return [_parse_one_overlay(cell, 0, seg_t0, seg_dur)]
    events = []
    for i, m in enumerate(markers):
        offset = int(m.group(1)); start = m.end()
        end = markers[i + 1].start() if i + 1 < len(markers) else len(cell)
        spec = cell[start:end].strip().rstrip(",").strip()
        if spec: events.append(_parse_one_overlay(spec, offset, seg_t0, seg_dur))
    for i, ev in enumerate(events):
        if i + 1 < len(events): ev["t1"] = round(min(ev["t1"], events[i + 1]["t0"] - 0.15), 3)
    return events

def parse_shotlist(raw: str) -> Dict[str, Any]:
    segments = []
    for line in raw.splitlines():
        row = _parse_row(line)
        if not row: continue
        t0, t1 = row["t0"], row["t1"]; dur = t1 - t0
        if dur <= 0 or not row["vo"]: continue
        segments.append({
            "seg_no": len(segments) + 1, "t_start": t0, "t_end": t1, "vo": row["vo"],
            "shots": _alloc_durations(_split_broll(row["broll"]), dur),
            "overlays": _parse_overlay_cell(row["overlay"], t0, dur),
        })
    return {
        "version": "1.0", "total_dur": round(segments[-1]["t_end"] if segments else 0.0, 3),
        "n_segments": len(segments), "n_shots": sum(len(s["shots"]) for s in segments),
        "n_overlays": sum(len(s["overlays"]) for s in segments), "segments": segments,
    }

def parse_file(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8-sig") as f:
        return parse_shotlist(f.read())

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(1)
    path = sys.argv[1]; as_json = "--json" in sys.argv
    if not os.path.exists(path): sys.exit(1)
    result = parse_file(path)
    if as_json: print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Total: {result['total_dur']}s | Segmen: {result['n_segments']} | Shot: {result['n_shots']} | Overlay: {result['n_overlays']}")
