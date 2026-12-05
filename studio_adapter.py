from typing import Any, Dict, List, Optional, Tuple


_ANCHORS = ("tl", "tc", "tr")
_FROM = ("top", "left", "right", "bottom")
_ROTATES = (-2, 1.5, -1, 2)


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return " ".join(str(part) for part in value if part is not None).strip()
    return str(value).strip()


def _convert_overlay(
    overlay: Dict[str, Any], at: float, dur: float, ordinal: int
) -> Optional[Dict[str, Any]]:
    overlay_type = str(overlay.get("type") or "").strip().lower()
    anchor = _ANCHORS[ordinal % len(_ANCHORS)]
    rotate = _ROTATES[ordinal % len(_ROTATES)]
    base = {"at": at, "dur": dur, "anchor": anchor}

    if overlay_type in ("card", "floating_card"):
        headline = _text(
            overlay.get("headline")
            or overlay.get("value")
            or overlay.get("text")
            or overlay.get("label")
            or overlay.get("badge")
            or "FAKTA"
        )
        lines = overlay.get("lines")
        if not isinstance(lines, list):
            label = _text(overlay.get("label"))
            lines = [label] if label and label != headline else []
        else:
            lines = [_text(line) for line in lines if _text(line)]
        return {
            **base,
            "type": "card",
            "headline": headline,
            "kicker": _text(overlay.get("kicker") or overlay.get("badge")) or None,
            "lines": lines,
            "width": overlay.get("width"),
            "rotate": rotate,
            "from": _FROM[ordinal % len(_FROM)],
        }

    if overlay_type in ("draw_on", "draw_circle") and str(
        overlay.get("shape") or "circle"
    ).strip().lower() == "circle":
        return {**base, "type": "focus", "rotate": rotate}

    is_hook = overlay_type == "hook" or (
        overlay_type == "kinetic_typo"
        and bool(overlay.get("_fixed"))
        and not bool(overlay.get("_is_cta"))
    )
    if is_hook:
        text = _text(overlay.get("text") or overlay.get("lines"))
        if not text:
            return None
        return {**base, "type": "stamp", "text": text, "rotate": rotate}

    if overlay_type in ("stat", "stat_counter", "chart", "angka"):
        value = overlay.get("value")
        display_value = (
            f"{_text(overlay.get('prefix'))}{_text(value) or '0'}"
            f"{_text(overlay.get('suffix'))}"
        )
        label = _text(overlay.get("label") or overlay.get("text") or "DATA")
        return {
            **base,
            "type": "stat",
            "value": display_value,
            "label": label,
            "caption": _text(overlay.get("caption")) or None,
            "width": overlay.get("width"),
            "rotate": rotate,
        }

    return None


def _selected_elements(
    overlays: List[Dict[str, Any]], duration_sec: float
) -> List[Tuple[int, Dict[str, Any]]]:
    candidates = []
    for index, overlay in enumerate(overlays):
        try:
            start = max(0.0, float(overlay.get("t0", 0)))
            end = min(duration_sec, float(overlay.get("t1", start)))
        except (TypeError, ValueError):
            continue
        if end <= start:
            continue
        candidates.append((start, end, index, overlay))

    selected: List[Tuple[int, Dict[str, Any]]] = []
    intervals: List[Tuple[float, float]] = []
    for start, end, index, overlay in sorted(candidates):
        element = _convert_overlay(overlay, start, end - start, len(selected))
        if element is None:
            continue
        active = sum(1 for _, active_end in intervals if active_end > start)
        if active >= 2:
            continue
        selected.append((index, element))
        intervals.append((start, end))
    return selected


def build_studio_props(
    overlays: List[Dict[str, Any]], duration_sec: float, fps: int, fmt: str
) -> Dict[str, Any]:
    elements = [element for _, element in _selected_elements(overlays, duration_sec)]
    return {
        "format": fmt,
        "fps": fps,
        "scenes": [
            {
                "id": "s0",
                "start": 0,
                "end": duration_sec,
                "elements": elements,
            }
        ],
        "preview": False,
    }


def studio_overlay_indices(
    overlays: List[Dict[str, Any]], duration_sec: float
) -> List[int]:
    return [index for index, _ in _selected_elements(overlays, duration_sec)]