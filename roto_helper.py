"""
roto_helper.py — Ekstraksi subjek dengan alpha channel untuk overlay roto_typo.

═══════════════════════════════════════════════════════════════════════════
PERUBAHAN v2.1 (Batch A fix):
  - Verifikasi 3 lapis sebelum pakai webm:
    1. Alpha channel (pix_fmt yuva) valid?
    2. Rasio opaque wajar (8%–92%)?
    3. Ukuran file wajar (>= 15 KB/detik)?
  - Kalau salah satu gagal → return False → pipeline fallback ke KineticTypo
    (tidak ada lagi layar hitam / subjek melayang di frame).
═══════════════════════════════════════════════════════════════════════════
"""

import os
import shutil
import subprocess

import numpy as np
from PIL import Image


def extract_roto_layer(src_mp4: str, out_webm: str, fps: int = 30) -> bool:
    """
    Pisahkan subjek utama dari latar menjadi video alpha transparan (VP9 yuva420p).

    Returns:
        True  jika webm valid (alpha OK, ukuran wajar, rasio opaque wajar)
        False jika gagal / kualitas alpha rusak → caller WAJIB fallback ke
              overlay non-roto (KineticTypo biasa)
    """
    tmp_dir = out_webm + "_frames"
    try:
        from rembg import remove, new_session

        session = new_session("u2netp")
        os.makedirs(tmp_dir, exist_ok=True)

        # 1. Extract frames dari mp4
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", src_mp4, "-r", str(fps),
                "-vf", "scale=540:-2", f"{tmp_dir}/in_%04d.png",
            ],
            check=True,
        )

        frames = sorted(
            f for f in os.listdir(tmp_dir)
            if f.startswith("in_") and f.endswith(".png")
        )
        if not frames:
            print("[roto] tidak ada frame yang diekstrak")
            return False

        # 2. Remove background per frame + validasi alpha
        for fn in frames:
            inp_path = os.path.join(tmp_dir, fn)
            inp = Image.open(inp_path).convert("RGBA")
            out = remove(inp, session=session)

            # FIX BARU #1: validasi rasio opaque (subjek harus ada & tidak
            # menutupi seluruh frame)
            alpha_arr = np.array(out.split()[3]).astype(np.float32)
            opaque_ratio = alpha_arr.mean() / 255.0
            if opaque_ratio < 0.08 or opaque_ratio > 0.92:
                print(
                    f"[roto] frame {fn} alpha tidak wajar "
                    f"({opaque_ratio * 100:.1f}% opaque) — fallback"
                )
                return False

            out.save(os.path.join(tmp_dir, "out_" + fn[3:]))

        # 3. Encode ke VP9 alpha
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-framerate", str(fps),
                "-i", f"{tmp_dir}/out_%04d.png",
                "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                "-crf", "26", "-an", out_webm,
            ],
            check=True,
        )

        if not os.path.exists(out_webm):
            return False

        # 4. FIX BARU #2: verifikasi pix_fmt webm
        probe_r = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=pix_fmt",
                "-of", "csv=p=0", out_webm,
            ],
            capture_output=True, text=True,
        )
        pix_fmt = (probe_r.stdout or "").strip().lower()
        if "yuva" not in pix_fmt:
            print(f"[roto] webm tanpa alpha channel (pix_fmt={pix_fmt}) — fallback")
            return False

        # 5. FIX BARU #3: verifikasi ukuran file (>= 15 KB/detik)
        size_kb = os.path.getsize(out_webm) / 1024
        dur_est = len(frames) / fps
        min_size = dur_est * 15
        if size_kb < min_size:
            print(
                f"[roto] webm terlalu kecil "
                f"({size_kb:.0f} KB untuk {dur_est:.1f} dtk, min {min_size:.0f} KB) — fallback"
            )
            return False

        print(f"[roto] webm valid: {size_kb:.0f} KB, {dur_est:.1f} dtk, pix_fmt={pix_fmt}")
        return True

    except Exception as e:
        print(f"[roto] dilewati ({str(e)[:160]})")
        return False
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def export_rvm_assets(
    src_video: str,
    out_webm: str,
    out_mp3: str,
    model_variant: str = "resnet50",
    downsample_ratio: float = 0.5,
    green_spill_suppression: float = 0.65,
) -> bool:
    """Export a full-resolution RVM alpha WebM and extract its source audio."""
    if model_variant not in {"resnet50", "mobilenetv3"}:
        raise ValueError("model_variant must be 'resnet50' or 'mobilenetv3'")
    if not 0.5 <= downsample_ratio <= 1.0:
        raise ValueError("downsample_ratio must be between 0.5 and 1.0")
    if not 0.0 <= green_spill_suppression <= 1.0:
        raise ValueError("green_spill_suppression must be between 0.0 and 1.0")

    cap = None
    encoder = None
    try:
        import cv2
        import torch

        os.makedirs(os.path.dirname(os.path.abspath(out_webm)), exist_ok=True)
        os.makedirs(os.path.dirname(os.path.abspath(out_mp3)), exist_ok=True)

        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = torch.hub.load(
            "PeterL1n/RobustVideoMatting", model_variant, trust_repo=True
        ).to(device).eval()

        cap = cv2.VideoCapture(src_video)
        if not cap.isOpened():
            raise RuntimeError(f"cannot open source video: {src_video}")

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        if not np.isfinite(fps) or fps <= 0:
            fps = 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if width <= 0 or height <= 0 or total_frames <= 0:
            raise RuntimeError("source video has invalid dimensions or no frames")

        encoder = subprocess.Popen(
            [
                "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
                "-an", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
                "-auto-alt-ref", "0", "-metadata:s:v:0", "alpha_mode=1",
                "-b:v", "6M", "-deadline", "good", "-cpu-used", "2",
                out_webm,
            ],
            stdin=subprocess.PIPE,
        )

        encoder_stdin = encoder.stdin
        if encoder_stdin is None:
            raise RuntimeError("could not open ffmpeg input pipe")
        recurrent_state = [None] * 4
        with torch.no_grad():
            for _ in range(total_frames):
                ret, frame = cap.read()
                if not ret:
                    break

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                source = (
                    torch.from_numpy(rgb)
                    .permute(2, 0, 1)
                    .unsqueeze(0)
                    .float()
                    .to(device) / 255.0
                )
                foreground, pha, *recurrent_state = model(
                    source,
                    *recurrent_state,
                    downsample_ratio=downsample_ratio,
                )

                foreground_np = (
                    foreground[0].permute(1, 2, 0).cpu().numpy() * 255.0
                ).clip(0, 255)
                alpha_2d = pha[0, 0].cpu().numpy()
                alpha_2d = np.clip((alpha_2d - 0.30) / 0.55, 0.0, 1.0)
                foreground_np[alpha_2d < 0.05] = 0.0

                if green_spill_suppression > 0:
                    red = foreground_np[:, :, 0]
                    green = foreground_np[:, :, 1]
                    blue = foreground_np[:, :, 2]
                    spill = np.maximum(0.0, green - np.maximum(red, blue))
                    foreground_np[:, :, 1] = np.clip(
                        green - spill * green_spill_suppression, 0, 255
                    )

                alpha = (alpha_2d[:, :, None] * 255.0).clip(0, 255).astype(np.uint8)
                rgba = np.concatenate(
                    [foreground_np.astype(np.uint8), alpha], axis=-1
                )
                encoder_stdin.write(rgba.tobytes())

        cap.release()
        cap = None
        encoder_stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("ffmpeg failed to encode the alpha WebM")
        encoder = None

        subprocess.run(
            [
                "ffmpeg", "-y", "-i", src_video, "-map", "0:a:0", "-vn",
                "-acodec", "libmp3lame", "-q:a", "2", out_mp3,
            ],
            check=True,
        )
        return (
            os.path.isfile(out_webm)
            and os.path.getsize(out_webm) > 0
            and os.path.isfile(out_mp3)
            and os.path.getsize(out_mp3) > 0
        )
    except Exception as e:
        print(f"[roto-rvm] export failed ({str(e)[:160]})")
        return False
    finally:
        if cap is not None:
            cap.release()
        if encoder is not None:
            if encoder.stdin is not None and not encoder.stdin.closed:
                try:
                    encoder.stdin.close()
                except OSError:
                    pass
            encoder.wait()