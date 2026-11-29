import os
import re
import json
import math
import glob
import subprocess
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional

import numpy as np
from scipy.io import wavfile

import config as cfg
from audio_utils import sh, _concat_quote, probe
import pipeline  # Import modul lama untuk memakai fungsi helper-nya

def render_final_video_shotlist(state: dict, proj_dir: str, work_dir: str, remo_dir: str = cfg.REMOTION_DIR) -> str:
    vo_path = os.path.join(work_dir, "VO_padat.wav")
    if not os.path.exists(vo_path):
        from audio_utils import tighten_vo
        audio_cands = sorted(glob.glob(f"{proj_dir}/*.mp3") + glob.glob(f"{proj_dir}/*.m4a") + glob.glob(f"{proj_dir}/*.wav"))
        assert audio_cands, f"File audio VO tidak ditemukan di {proj_dir}"
        vo_path = tighten_vo(audio_cands[0], work_dir)
        
    dur = probe(vo_path)["dur"]
    n_frames = round(dur * cfg.FPS)
    
    segments = state["segments"]
    resolution = state["asset_resolution"]
    words = state["words"]
    units = state["units"]
    
    # 1. Susun daftar shot (timeline)
    flat_shots = []
    for seg in segments:
        seg_no = seg["seg_no"]
        for idx, shot in enumerate(seg.get("shots", []), 1):
            key = f"seg_{seg_no:03d}_shot_{idx}"
            res = resolution.get(key, {})
            
            path = res.get("path")
            if not path or path == "PLACEHOLDER":
                # Fallback: pakai video pertama yang ada jika belum di-resolve
                avail = state.get("usable_names", [])
                path = avail[0] if avail else ""
            if path == "GENERATED":
                path = state.get("usable_names", [""])[0] # Remotion akan menimpanya nanti

            abs_t0 = seg["t_start"] + shot["t0"]
            abs_t1 = seg["t_start"] + shot["t1"]
            
            if abs_t1 > abs_t0 and path:
                flat_shots.append({
                    "t0": abs_t0, "t1": abs_t1, "clip_path": os.path.join(proj_dir, path),
                    "clip_key": key
                })

    # 2. Siapkan klip untuk render
    clips_for_render = []
    for s in flat_shots:
        try:
            info = probe(s["clip_path"])
            clips_for_render.append({
                "path": s["clip_path"], "key": s["clip_key"],
                "dur": info["dur"], "w": info.get("w", cfg.W), "h": info.get("h", cfg.H),
                "vertical": info.get("vertical", False), "is_img": s["clip_path"].lower().endswith(cfg.IMG_EXT), "still": False,
            })
        except Exception:
            pass

    clips_for_render = pipeline.prepare_still_clips(clips_for_render, work_dir)
    
    # 3. Render potongan video
    shots_dir = os.path.join(work_dir, "shots")
    os.makedirs(shots_dir, exist_ok=True)
    shots_meta = []
    for i, (s, c) in enumerate(zip(flat_shots, clips_for_render)):
        dur_seg = s["t1"] - s["t0"]
        fr = round(dur_seg * cfg.FPS)
        shots_meta.append({
            "i": i, "clip": c, "ss": 0.0, "dur": dur_seg,
            "frames": fr, "t": s["t0"], "loop": c["dur"] < dur_seg,
        })

    print(f"Merender {len(shots_meta)} shot untuk shotlist...")
    
    def _render_shot(s: dict) -> str:
        c, fr = s["clip"], s["frames"]
        out_p = os.path.join(shots_dir, f"s{s['i']:03d}.mp4")
        still = bool(c.get("still"))
        pre = ["-stream_loop", "-1"] if s["loop"] else []
        if c["is_img"]: pre = ["-loop", "1"]
        
        # KITA HAPUS "-an" DI SINI AGAR SUARA ASLI VIDEO (AMBIENT) TERDENGAR
        base = ["ffmpeg", "-y", "-v", "error"] + pre + ["-ss", f"{s['ss']:.3f}", "-t", f"{s['dur'] + 0.4:.3f}", "-i", c["path"]]
        out = ["-frames:v", str(fr), "-r", str(cfg.FPS), "-c:v", "libx264", "-crf", "16", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out_p]
        
        if cfg.IS_LONG:
            vf = f"fps={cfg.FPS},scale={cfg.W*1.5}:{cfg.H*1.5}:force_original_aspect_ratio=increase,crop={cfg.W*1.5}:{cfg.H*1.5},zoompan=z='1+0.025*on/{max(fr-1, 1)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={cfg.W}x{cfg.H}:fps={cfg.FPS},format=yuv420p"
            sh(base + ["-vf", vf] + out)
        else:
            vf = f"fps={cfg.FPS},scale=1620:2880:force_original_aspect_ratio=increase,crop=1620:2880,zoompan=z='1+0.025*on/{max(fr-1, 1)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={cfg.W}x{cfg.H}:fps={cfg.FPS},format=yuv420p"
            sh(base + ["-vf", vf] + out)
        return out_p

    workers = max(1, min(4, os.cpu_count() or 2))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_render_shot, s) for s in shots_meta]
        for f in as_completed(futs): f.result()

    # 4. Gabungkan video
    list_txt = os.path.join(work_dir, "list.txt")
    with open(list_txt, "w") as fh:
        for s in shots_meta:
            shot_p = os.path.join(shots_dir, f"s{s['i']:03d}.mp4")
            fh.write(f"file '{_concat_quote(shot_p)}'\n")
    base_mp4 = os.path.join(work_dir, "base.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_txt, "-c", "copy", base_mp4])

    # 5. Render Overlay (Remotion)
    from remotion_builder import prepare_remotion_project
    prepare_remotion_project(remo_dir, is_long=cfg.IS_LONG)
    os.makedirs(f"{remo_dir}/out", exist_ok=True); os.makedirs(f"{remo_dir}/public", exist_ok=True)
    
    ovs = []
    script_total = segments[-1]["t_end"] if segments else dur
    scale = dur / script_total  # Penyesuaian waktu Overlay
    
    for seg in segments:
        for ov in seg.get("overlays", []):
            o = dict(ov)
            o.pop("_default_dur", None)
            o.pop("offset", None)
            
            # Skala waktu overlay agar pas dengan VO asli
            o["t0"] = o["t0"] * scale
            o["t1"] = o["t1"] * scale
            
            # Fallback tipe agar Remotion tidak crash
            if o["type"] not in cfg.ALLOWED_OVERLAY_TYPES:
                o["type"] = "kinetic_typo"
                o["lines"] = [o.get("payload", "INFO")[:24]]
            ovs.append(o)

    caps = pipeline.build_captions(words, units, state.get("keywords", []), dur)
    
    _t = cfg.THEMES[cfg.safe_theme(state.get("theme", "bumi"))]
    _hex = lambda t: "#%02X%02X%02X" % tuple(t)
    t_props = {"hex": {"green": _hex(_t["g"]), "dark": _hex(_t["d"]), "mid": _hex(_t["m"]), "cream": _hex(_t["c"]), "orange": _hex(_t["a"]), "black": _hex(_t["k"])}, "vars": {"--g": "%d,%d,%d" % _t["g"], "--d": "%d,%d,%d" % _t["d"], "--a": "%d,%d,%d" % _t["a"], "--c": "%d,%d,%d" % _t["c"], "--v": "%d,%d,%d" % _t["v"]}}
    
    props = {"overlays": ovs, "fps": cfg.FPS, "durationInFrames": n_frames, "images": [], "captions": caps, "theme": t_props, "glassSrc": None, "applyGlobalRig": True}
    with open(f"{remo_dir}/props.json", "w") as fh: json.dump(props, fh, sort_keys=True)

    ov_file = f"{remo_dir}/out/overlay.webm"
    sh(["npx", "remotion", "render", "src/index.ts", "Overlay", ov_file, "--props=props.json", "--codec=vp9", "--pixel-format=yuva420p", "--image-format=png", "--crf=18", "--overwrite", f"--concurrency=2"], cwd=remo_dir)

    # 6. Final Mux (Gabung Video + Audio VO + Ambient Sound dari video asli)
    mix_wav = vo_path
    slug = re.sub(r"[^a-z0-9]+", "_", str(state.get("topic", "video")).lower()).strip("_")[:40] or "video"
    prefix = "Long" if cfg.IS_LONG else "Short"
    final_mp4 = os.path.join(work_dir, f"{prefix}_{slug}.mp4")

    # AMBIENT SOUND: Volume video asli 15%, VO 100%. Lalu digabung (amix).
    fc = "[1:v]format=rgba[ov];[0:v][ov]overlay=0:0:format=auto,format=yuv420p[v];[0:a]volume=0.15[bg_a];[2:a]volume=1.0[vo_a];[bg_a][vo_a]amix=inputs=2:normalize=0[a]"
    
    sh(["ffmpeg", "-y", "-v", "error", "-i", base_mp4, "-c:v", "libvpx-vp9", "-i", ov_file, "-i", mix_wav, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-frames:v", str(n_frames), "-shortest", "-c:v", "libx264", "-crf", "22", "-maxrate", "10M", "-bufsize", "20M", "-preset", "medium", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", final_mp4])

    shutil.rmtree(shots_dir, ignore_errors=True)
    return final_mp4