#!/usr/bin/env python3
"""Download and normalize seven CC0 sound effects from Freesound/Openverse."""

import json
import os
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
SFX_DIR = ROOT / "public" / "sfx"
CC0_URL = "https://creativecommons.org/publicdomain/zero/1.0/"

SOURCES = {
    "click.mp3": {
        "title": "Mouse click sounds",
        "creator": "Masgame",
        "url": "https://cdn.freesound.org/previews/347/347544_5662401-hq.mp3",
        "page": "https://freesound.org/people/Masgame/sounds/347544/",
    },
    "swipe.mp3": {
        "title": "Whoosh_Simple_ER_SFX_1.wav",
        "creator": "Alex_hears_things",
        "url": "https://cdn.freesound.org/previews/521/521044_2309965-hq.mp3",
        "page": "https://freesound.org/people/Alex_hears_things/sounds/521044/",
    },
    "pop.mp3": {
        "title": "bop sound effect button",
        "creator": "Troube",
        "url": "https://cdn.freesound.org/previews/686/686542_12843138-hq.mp3",
        "page": "https://freesound.org/people/Troube/sounds/686542/",
    },
    "shutter.mp3": {
        "title": "Camera Shutter Click",
        "creator": "Kodack",
        "url": "https://cdn.freesound.org/previews/271/271010_2276808-hq.mp3",
        "page": "https://freesound.org/people/Kodack/sounds/271010/",
    },
    "paper.mp3": {
        "title": "Singular Page Turn.wav",
        "creator": "Flem0527",
        "url": "https://cdn.freesound.org/previews/630/630019_12715066-hq.mp3",
        "page": "https://freesound.org/people/Flem0527/sounds/630019/",
    },
    "ding.mp3": {
        "title": "Soft-Notifications - Bell - LowDing.mp3",
        "creator": "LegitCheese",
        "url": "https://cdn.freesound.org/previews/571/571511_2226836-hq.mp3",
        "page": "https://freesound.org/people/LegitCheese/sounds/571511/",
    },
    "thud.mp3": {
        "title": "Kick pan 01.wav",
        "creator": "nfrae",
        "url": "https://cdn.freesound.org/previews/625/625868_1540717-hq.mp3",
        "page": "https://freesound.org/people/nfrae/sounds/625868/",
    },
}


def _run(command: list[str]) -> str:
    result = subprocess.run(
        command, check=True, capture_output=True, text=True
    )
    return result.stdout


def _validate_audio(path: Path) -> None:
    metadata = json.loads(_run([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,sample_rate", "-show_entries", "format=duration",
        "-of", "json", str(path),
    ]))
    audio_streams = [
        stream for stream in metadata.get("streams", [])
        if stream.get("codec_type") == "audio"
    ]
    duration = float(metadata.get("format", {}).get("duration", 0))
    if (
        not audio_streams
        or audio_streams[0].get("sample_rate") != "44100"
        or not 0 < duration <= 1.51
    ):
        raise RuntimeError(f"Audio output tidak valid: {path}")


def download_sfx() -> None:
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="real-sfx-") as temp_dir:
        temp_root = Path(temp_dir)
        for filename, source in SOURCES.items():
            request = Request(
                source["url"],
                headers={"User-Agent": "auto-shorts-renderer SFX downloader"},
            )
            with urlopen(request, timeout=30) as response:
                audio_data = response.read()
                content_type = response.headers.get("Content-Type", "").lower()
            if len(audio_data) < 1000 or "text/html" in content_type:
                raise RuntimeError(f"Sumber bukan file audio yang valid: {source['url']}")

            input_path = temp_root / f"source_{filename}"
            output_path = SFX_DIR / filename
            input_path.write_bytes(audio_data)
            subprocess.run([
                "ffmpeg", "-nostdin", "-y", "-v", "error",
                "-i", str(input_path),
                "-af",
                "silenceremove=start_periods=1:start_duration=0.01:"
                "start_threshold=-50dB,atrim=duration=1.45,asetpts=PTS-STARTPTS",
                "-ar", "44100", "-ac", "2", "-codec:a", "libmp3lame",
                "-b:a", "128k", str(output_path),
            ], check=True, capture_output=True, text=True)
            _validate_audio(output_path)
            print(f"[sfx] Siap: {output_path.relative_to(ROOT)}")

    attribution = [
        "Sound effects downloaded from Freesound and marked CC0 1.0 in Openverse.",
        f"License: {CC0_URL}",
        "",
    ]
    for filename, source in SOURCES.items():
        attribution.extend([
            f"{filename}: {source['title']} by {source['creator']}",
            f"  Source: {source['page']}",
            f"  License: {CC0_URL}",
        ])
    (SFX_DIR / "SOURCES.txt").write_text(
        "\n".join(attribution) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    download_sfx()
