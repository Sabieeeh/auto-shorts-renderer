"""Pipeline kliping mandiri untuk satu video mentah."""

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import config


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}
IGNORED_PREFIXES = ("clipper_", "short_", "long_")
DEFAULT_SOURCE = "Sumber: Instagram @dedimulyadi71"


def _probe(path: str) -> dict:
    from pipeline import probe

    return probe(path)


def _align_whisper(*args, **kwargs):
    from audio_utils import align_whisper

    return align_whisper(*args, **kwargs)


def scan_clipper_source(proj_dir: str) -> Dict[str, Any]:
    """Temukan satu video sumber dan catatan opsional pada folder proyek."""
    root = Path(proj_dir)
    videos = sorted(
        path for path in root.iterdir()
        if path.is_file()
        and path.suffix.lower() in VIDEO_EXTENSIONS
        and not path.name.lower().startswith(IGNORED_PREFIXES)
    )
    if len(videos) != 1:
        raise ValueError(
            f"Folder harus berisi tepat satu video sumber; ditemukan {len(videos)}."
        )

    notes = []
    for name in ("catatan.txt", "konteks.txt"):
        path = root / name
        if path.is_file():
            text = path.read_text(encoding="utf-8-sig").strip()
            if text:
                notes.append(text)
    return {"video": str(videos[0]), "notes": "\n".join(notes)}


def _transcribe_audio(audio_path: str) -> str:
    from faster_whisper import WhisperModel

    model_name = getattr(config, "WHISPER_MODEL", "small")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        audio_path,
        language="id",
        beam_size=5,
        condition_on_previous_text=False,
    )
    return " ".join(str(segment.text).strip() for segment in segments).strip()


def _sentences(text: str) -> List[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def _short_title(lines: List[str], max_chars: int = 26) -> List[str]:
    words = " ".join(str(line) for line in lines).upper().split()
    result: List[str] = []
    current = ""
    for word in words:
        word = word[:max_chars]
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                result.append(current)
            current = word
            if len(result) == 2:
                break
    if current and len(result) < 2:
        result.append(current)
    return result


def _fallback_copy(transcript: str, notes: str) -> Dict[str, Any]:
    sentences = _sentences(transcript)
    hook = sentences[0] if sentences else transcript
    hook_words = re.findall(r"[\w'-]+", hook, flags=re.UNICODE)
    title_lines = _short_title([" ".join(hook_words[:8]) or "FAKTA MENARIK"])
    context = " ".join(sentences[:2]) or "Video ini menyajikan informasi dari rekaman yang diunggah."

    source = DEFAULT_SOURCE
    for line in notes.splitlines():
        match = re.match(r"\s*sumber\s*:\s*(.+)", line, flags=re.IGNORECASE)
        if match:
            source = match.group(1).strip()
            break
    return {"judul": title_lines[:2], "konteks": context, "sumber": source}


def _generate_copy(transcript: str, notes: str) -> Dict[str, Any]:
    fallback = _fallback_copy(transcript, notes)
    try:
        from main import _ensure_anthropic_client
        from pipeline import _call_claude_api

        client = _ensure_anthropic_client()
        if client is None:
            return fallback
        prompt = f"""Buat metadata kliping berbahasa Indonesia berdasarkan transkrip.
Keluarkan JSON saja dengan kunci judul (array maksimal 2 baris kapital, pendek dan mengandung hook),
konteks (1-2 kalimat faktual yang hanya didukung transkrip), dan sumber (teks sumber).
Sumber bawaan: {fallback['sumber']}. Catatan pengguna boleh mengganti sumber.

TRANSKRIP:\n{transcript[:12000]}\n
CATATAN:\n{notes[:3000]}"""
        generated = _call_claude_api(
            client, prompt, os.environ.get("AUTO_MODEL", "claude-sonnet-4-6").strip()
        )
        title = generated.get("judul")
        if isinstance(title, str):
            title = title.splitlines()
        if not isinstance(title, list) or not title:
            return fallback
        context = str(generated.get("konteks") or fallback["konteks"]).strip()
        source = str(generated.get("sumber") or fallback["sumber"]).strip()
        note_source = re.search(r"(?im)^\s*sumber\s*:\s*(.+)$", notes)
        if note_source:
            source = note_source.group(1).strip()
        return {
            "judul": _short_title([str(line).strip() for line in title if str(line).strip()]),
            "konteks": context,
            "sumber": source,
        }
    except Exception as error:
        print(f"[clipper] LLM tidak tersedia, memakai fallback offline: {error}")
        return fallback


def _make_keep_segments(words: List[dict], units: List[List[int]], duration: float,
                        silence_threshold: float = 0.75,
                        target_duration: float = 65.0) -> List[dict]:
    """Bentuk rentang ujaran; gap panjang dibuang dan batas durasi di kalimat."""
    sentence_ranges: List[dict] = []
    for sentence_index, (start_index, end_index) in enumerate(units):
        sentence_words = words[start_index:end_index]
        if not sentence_words:
            continue
        runs: List[List[dict]] = [[sentence_words[0]]]
        for word in sentence_words[1:]:
            if float(word["t0"]) - float(runs[-1][-1]["t1"]) > silence_threshold:
                runs.append([word])
            else:
                runs[-1].append(word)
        for run in runs:
            sentence_ranges.append({
                "start": max(0.0, float(run[0]["t0"]) - 0.08),
                "end": min(duration, float(run[-1]["t1"]) + 0.08),
                "sentence": sentence_index,
            })

    selected: List[dict] = []
    selected_duration = 0.0
    completed_sentences = set()
    for segment in sentence_ranges:
        sentence = segment["sentence"]
        segment_duration = segment["end"] - segment["start"]
        if sentence not in completed_sentences and selected_duration and selected_duration + segment_duration > target_duration:
            break
        selected.append({"start": segment["start"], "end": segment["end"]})
        selected_duration += segment_duration
        completed_sentences.add(sentence)

    return selected or [{"start": 0.0, "end": min(duration, target_duration)}]


def build_clipper_plan(proj_dir: str, work_dir: str) -> Dict[str, Any]:
    source = scan_clipper_source(proj_dir)
    os.makedirs(work_dir, exist_ok=True)
    audio_path = os.path.join(work_dir, "clipper_source.wav")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", source["video"],
        "-vn", "-ac", "1", "-ar", "16000", audio_path,
    ], check=True, capture_output=True)

    transcript = _transcribe_audio(audio_path)
    if not transcript:
        raise ValueError("Whisper tidak menemukan transkrip pada video sumber.")
    duration = float(_probe(source["video"]).get("dur") or 0.0)
    words, units, _ = _align_whisper(
        audio_path, transcript, duration, model_name=getattr(config, "WHISPER_MODEL", "small")
    )
    copy = _generate_copy(transcript, source["notes"])
    keep_segments = _make_keep_segments(words, units, duration)
    state = {
        "folder_name": Path(proj_dir).name,
        "source_video": os.path.basename(source["video"]),
        "transcript": transcript,
        "words": words,
        "units": units,
        "keep_segments": keep_segments,
        "duration_estimate": sum(s["end"] - s["start"] for s in keep_segments),
        **copy,
    }
    state_path = os.path.join(proj_dir, "clipper_state.json")
    with open(state_path, "w", encoding="utf-8") as state_file:
        json.dump(state, state_file, ensure_ascii=False, indent=2)
    return state


def apply_clipper_edit(state: dict, command_text: str) -> dict:
    match = re.match(r"^\s*/(judul|konteks|sumber)\s+([^|]+)\|\s*(.*?)\s*$", command_text, re.I)
    if not match:
        raise ValueError("Format: /judul|/konteks|/sumber FOLDER | TEKS")
    field, folder_name, value = match.groups()
    if state.get("folder_name", "").casefold() != folder_name.strip().casefold():
        raise ValueError(f"Folder perintah '{folder_name.strip()}' tidak cocok dengan state.")
    key = field.lower()
    if key == "judul":
        lines = [line.strip().upper() for line in value.split("|") if line.strip()]
        if not lines:
            raise ValueError("Judul tidak boleh kosong.")
        state["judul"] = lines[:2]
    else:
        if not value:
            raise ValueError(f"{key.capitalize()} tidak boleh kosong.")
        state[key] = value
    return state


def _rebased_words(state: dict) -> List[dict]:
    result = []
    offset = 0.0
    for segment in state["keep_segments"]:
        start, end = float(segment["start"]), float(segment["end"])
        for word in state.get("words", []):
            word_start, word_end = float(word["t0"]), float(word["t1"])
            if word_end <= start or word_start >= end:
                continue
            copied = dict(word)
            copied["t0"] = offset + max(word_start, start) - start
            copied["t1"] = offset + min(word_end, end) - start
            result.append(copied)
        offset += end - start
    return result


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_") or "video"


def render_clipper_video(state: dict, proj_dir: str, work_dir: str, remo_dir: str) -> str:
    source = os.path.join(proj_dir, state["source_video"])
    if not os.path.isfile(source):
        raise FileNotFoundError(f"Video sumber tidak ditemukan: {state['source_video']}")
    os.makedirs(work_dir, exist_ok=True)
    segment_paths = []
    for index, segment in enumerate(state["keep_segments"]):
        start, end = float(segment["start"]), float(segment["end"])
        if end <= start:
            continue
        segment_path = os.path.join(work_dir, f"clipper_segment_{index:03d}.mp4")
        filter_complex = (
            "[0:v]split=2[bgsrc][fgsrc];"
            "[bgsrc]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=35:6,eq=brightness=-0.12[bg];"
            "[fgsrc]scale=1020:980:force_original_aspect_ratio=decrease:flags=lanczos,"
            "format=rgba,pad=1020:980:(ow-iw)/2:(oh-ih)/2:color=0x00000000[fg];"
            "[bg][fg]overlay=(W-w)/2:430+(980-h)/2:format=auto,format=yuv420p[v]"
        )
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-i", source,
            "-t", f"{end - start:.3f}", "-filter_complex", filter_complex,
            "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-ac", "2", "-shortest", segment_path,
        ], check=True, capture_output=True)
        segment_paths.append(segment_path)
    if not segment_paths:
        raise ValueError("Rencana kliping tidak memiliki segmen video.")

    concat_list = os.path.join(work_dir, "clipper_concat.txt")
    with open(concat_list, "w", encoding="utf-8") as concat_file:
        for path in segment_paths:
            concat_file.write(f"file '{path.replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'\n")
    joined_path = os.path.join(work_dir, "clipper_joined.mp4")
    normalized_path = os.path.join(work_dir, "clipper_normalized.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_list,
        "-c", "copy", joined_path,
    ], check=True, capture_output=True)
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", joined_path, "-map", "0:v:0", "-map", "0:a:0?",
        "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac",
        "-b:a", "192k", normalized_path,
    ], check=True, capture_output=True)

    from remotion_builder import prepare_remotion_project

    prepare_remotion_project(remo_dir)
    duration = sum(float(s["end"]) - float(s["start"]) for s in state["keep_segments"])
    props_path = os.path.join(remo_dir, "clipper_props.json")
    with open(props_path, "w", encoding="utf-8") as props_file:
        json.dump({
            "judul": state.get("judul", []),
            "konteks": state.get("konteks", ""),
            "sumber": state.get("sumber", DEFAULT_SOURCE),
            "words": _rebased_words(state),
            "durationInFrames": max(1, round(duration * 30)),
        }, props_file, ensure_ascii=False)
    overlay_path = os.path.join(remo_dir, "out", "clipper_overlay.webm")
    os.makedirs(os.path.dirname(overlay_path), exist_ok=True)
    subprocess.run([
        "npx", "remotion", "render", "src/index.ts", "ClipperOverlay", overlay_path,
        "--props=clipper_props.json", "--codec=vp9", "--pixel-format=yuva420p",
        "--image-format=png", "--crf=18", "--overwrite",
    ], cwd=remo_dir, check=True, capture_output=True)

    final_path = os.path.join(work_dir, f"Clipper_{_slug(state.get('folder_name', 'video'))}.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", normalized_path, "-i", overlay_path,
        "-filter_complex", "[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v]",
        "-map", "[v]", "-map", "0:a:0?", "-c:v", "libx264", "-crf", "18",
        "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", final_path,
    ], check=True, capture_output=True)
    return final_path


__all__ = [
    "scan_clipper_source", "build_clipper_plan", "apply_clipper_edit",
    "render_clipper_video",
]