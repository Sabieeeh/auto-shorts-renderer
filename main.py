"""
main.py — Entry point pipeline auto-shorts-renderer v2.3 (FIX MODE RELOAD).
"""

import os
import json
import glob
import html

# Modul yang TIDAK bergantung pada VIDEO_MODE
from audio_utils import probe, prepare_vo, align_whisper
from drive_helper import (
    get_drive_service,
    find_folder,
    download_project_assets,
    download_file,
    list_folder_files,
    upload_or_update_file,
)
from telegram_helper import send_message, send_message_long, send_approval_card, send_clipper_preview


def _read_inputs() -> dict:
    folder_name = os.environ.get("INPUT_FOLDER_NAME", "").strip()
    mode = os.environ.get("INPUT_MODE", "plan").strip().lower()
    theme_override = os.environ.get("INPUT_THEME", "auto").strip().lower()
    project_note = os.environ.get("INPUT_NOTE", "").strip()
    edit_cmd = os.environ.get("INPUT_EDIT_CMD", "").strip()
    chat_id = (os.environ.get("INPUT_CHAT_ID") or os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    model = os.environ.get("AUTO_MODEL", "claude-sonnet-4-6").strip()

    assert folder_name, "INPUT_FOLDER_NAME kosong!"
    if mode not in ("plan", "render", "auto", "edit", "clipper", "clipper_plan", "clipper_edit", "clipper_render"):
        raise ValueError(f"INPUT_MODE tidak valid: '{mode}'")

    return {
        "folder_name": folder_name, "mode": mode,
        "theme_override": theme_override, "project_note": project_note,
        "edit_cmd": edit_cmd, "chat_id": chat_id, "model": model,
    }


def _download_clipper_files(drive, folder_id: str, proj_dir: str,
                            include_video: bool = True, include_state: bool = True) -> list:
    video_exts = (".mp4", ".mov", ".mkv", ".webm")
    allowed_notes = {"catatan.txt", "konteks.txt"}
    downloaded = []
    for item in list_folder_files(drive, folder_id):
        name = item["name"]
        lower = name.lower()
        is_video = lower.endswith(video_exts) and not lower.startswith(("clipper_", "short_", "long_"))
        if (include_video and is_video) or lower in allowed_notes or (include_state and lower == "clipper_state.json"):
            target = os.path.join(proj_dir, name)
            download_file(drive, item["id"], target)
            downloaded.append(name)
    return downloaded


def _resolve_force_mode(note: str) -> str:
    low = (note or "").lower()
    if "force:long" in low or "force long" in low: return "LONG"
    if "force:short" in low or "force short" in low: return "SHORT"
    return ""


def _ensure_anthropic_client():
    if os.environ.get("USE_API", "").strip().lower() not in ("1", "true", "yes", "on"):
        return None
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key: return None
    try:
        import anthropic
        return anthropic.Anthropic(api_key=api_key)
    except Exception:
        return None


def _build_state(folder, folder_id, plan, scene_pairs, clip_hints, clips, words, units, vo_dur, plan_mode, theme_override, cfg):
    chosen_theme = theme_override if theme_override != "auto" and theme_override in cfg.THEMES else cfg.safe_theme(plan.get("theme", ""))
    import smart_parser

    dropped_overlays = []
    overlays = smart_parser.sync_overlays_for_plan(
        plan.get("overlays", []),
        words,
        vo_dur,
        has_hook=bool(plan.get("hook_lines")),
        has_cta=bool(plan.get("cta_pertanyaan")),
        dropped_overlays=dropped_overlays,
    )

    return {
        "folder_name": folder["name"], "folder_id": folder_id,
        "plan_mode": plan_mode, "plan_source": plan.get("plan_source", "auto"),
        "markup_tags_found": plan.get("markup_tags_found", []),
        "vo_dur": vo_dur, "theme": chosen_theme,
        "topic": plan.get("topic", folder["name"]),
        "hook_lines": plan.get("hook_lines", []),
        "keywords": plan.get("keywords", []),
        "cta_text": plan.get("cta_pertanyaan", ""),
        "fakta_konkret": plan.get("fakta_konkret", []),
        "scenes": plan.get("scenes", []), "scene_pairs": scene_pairs,
        "overlays": overlays, "dropped_overlays": dropped_overlays,
        "clip_hints": clip_hints,
        "usable_names": [c["name"] for c in clips],
        "excluded_clips": [], "words": words, "units": units,
    }


def _load_downloaded_plan_state(proj_dir: str, downloaded_names: list) -> dict:
    downloaded = {os.path.basename(name).lower(): os.path.basename(name) for name in downloaded_names}
    candidates = [downloaded[name] for name in ("plan.json", "plan_state.json") if name in downloaded]
    if not candidates:
        raise FileNotFoundError(
            "Drive tidak mengunduh plan.json atau plan_state.json; jalankan /plan terlebih dahulu."
        )

    errors = []
    for name in candidates:
        path = os.path.join(proj_dir, name)
        try:
            if os.path.getsize(path) == 0:
                raise ValueError("file kosong")
            with open(path, encoding="utf-8") as state_file:
                state = json.load(state_file)
            if not isinstance(state, dict):
                raise ValueError("isi plan bukan objek JSON")
            if name.lower() == "plan_state.json":
                print("[plan] plan.json tidak valid; memakai plan_state.json.")
            return state
        except (OSError, UnicodeError, ValueError) as error:
            errors.append(f"{name}: {type(error).__name__}: {error}")

    raise ValueError("Tidak ada plan yang valid setelah diunduh: " + "; ".join(errors))


def main():
    inputs = _read_inputs()
    folder_name = inputs["folder_name"]
    mode = inputs["mode"]
    theme_override = inputs["theme_override"]
    project_note = inputs["project_note"]
    edit_cmd = inputs["edit_cmd"]
    chat_id = inputs["chat_id"]
    model = inputs["model"]

    work_dir = "/tmp/work_proj"
    proj_dir = os.path.join(work_dir, "assets")
    os.makedirs(proj_dir, exist_ok=True)
    plan_path = os.path.join(proj_dir, "plan.json")
    legacy_state_path = os.path.join(proj_dir, "plan_state.json")

    drive = get_drive_service()
    folder = find_folder(drive, folder_name)
    folder_id = folder["id"]
    print(f"[Drive] Folder ditemukan: {folder['name']} ({folder_id})")

    if mode == "render":
        remote_files = list_folder_files(drive, folder_id)
        if any(item["name"].lower() == "clipper_state.json" for item in remote_files):
            mode = "clipper_render"

    # Clipper memiliki state, planner, dan renderer sendiri; mode lama tetap di bawah.
    if mode in ("clipper", "clipper_plan", "clipper_edit", "clipper_render"):
        from clipper_pipeline import apply_clipper_edit, build_clipper_plan, render_clipper_video

        os.makedirs(proj_dir, exist_ok=True)
        remote_files = list_folder_files(drive, folder_id)
        has_clipper_state = any(item["name"].lower() == "clipper_state.json" for item in remote_files)
        if mode == "clipper_render" and not has_clipper_state:
            mode = "plan"
        else:
            _download_clipper_files(
                drive, folder_id, proj_dir,
                include_video=(mode in ("clipper", "clipper_plan", "clipper_render")),
                include_state=(mode in ("clipper_edit", "clipper_render")),
            )
            clipper_state_path = os.path.join(proj_dir, "clipper_state.json")
            if mode in ("clipper", "clipper_plan"):
                send_message(chat_id, f"⏳ <b>Menyusun kliping:</b> <code>{html.escape(folder_name)}</code>...")
                state = build_clipper_plan(proj_dir, work_dir)
                state["folder_name"] = folder["name"]
            elif mode == "clipper_edit":
                if not os.path.isfile(clipper_state_path):
                    raise FileNotFoundError("clipper_state.json belum tersedia; jalankan /kliping terlebih dahulu.")
                with open(clipper_state_path, encoding="utf-8") as state_file:
                    state = json.load(state_file)
                state = apply_clipper_edit(state, edit_cmd)
            else:
                if not os.path.isfile(clipper_state_path):
                    raise FileNotFoundError("clipper_state.json tidak ditemukan di folder Drive.")
                with open(clipper_state_path, encoding="utf-8") as state_file:
                    state = json.load(state_file)
                remo_dir = os.environ.get("REMOTION_DIR", "/tmp/remotion_overlay")
                final_mp4 = render_clipper_video(state, proj_dir, work_dir, remo_dir)
                uploaded = upload_or_update_file(
                    drive, folder_id, final_mp4, os.path.basename(final_mp4), "video/mp4"
                )
                link = uploaded.get("webViewLink", "https://drive.google.com")
                send_message(
                    chat_id,
                    f"✅ <b>KLIPING SELESAI</b>\n📁 <code>{html.escape(os.path.basename(final_mp4))}</code>\n"
                    f"🔗 <a href=\"{html.escape(link, quote=True)}\">Buka video di Google Drive</a>",
                )
                return

            with open(clipper_state_path, "w", encoding="utf-8") as state_file:
                json.dump(state, state_file, ensure_ascii=False, indent=2)
            upload_or_update_file(drive, folder_id, clipper_state_path, "clipper_state.json", "application/json")
            send_clipper_preview(chat_id, state)
            return

    state: dict = {}
    plan_mode: str = "SHORT"

    # ── CABANG 1: PLAN / AUTO ──────────────────────────────────────────────
    if mode in ("plan", "auto"):
        send_message(chat_id, f"⏳ <b>Memproses folder:</b> <code>{html.escape(folder_name)}</code>...")
        download_project_assets(drive, folder_id, proj_dir, include_media=True)

        audio_files = sorted(glob.glob(f"{proj_dir}/*.mp3") + glob.glob(f"{proj_dir}/*.m4a") + glob.glob(f"{proj_dir}/*.wav"))
        trx_files = sorted(glob.glob(f"{proj_dir}/transkrip*"))
        assert audio_files and trx_files, f"File vo/transkrip tidak ditemukan di {folder_name}"

        raw_text = open(trx_files[0], "rb").read().decode("utf-8-sig")
        all_txt = glob.glob(f"{proj_dir}/*.txt")
        shotlist_files = sorted([
            f for f in all_txt
            if "waktuvo" in os.path.basename(f).lower().replace(" ", "").replace("_", "").replace("-", "")
            or "shotlist" in os.path.basename(f).lower()
        ])

        if shotlist_files:
            vo_padat = audio_files[0]  # JANGAN POTONG JEDA untuk Dokumenter
        else:
            vo_padat = prepare_vo(audio_files[0], work_dir, proj_dir)
            
        vo_dur = probe(vo_padat)["dur"]
        force = _resolve_force_mode(project_note)
        if force:
            plan_mode = force
        else:
            plan_mode = "LONG" if vo_dur > 75.0 else "SHORT"
            
        print(f"[main] VO {vo_dur:.1f} dtk → mode {plan_mode}")

        # ── KUNCI PERBAIKAN: Set env DULU, baru import ──
        os.environ["VIDEO_MODE"] = plan_mode

        import config as cfg
        import smart_parser
        from pipeline import run_auto_director, scan_local_clips, run_auto_broll

        parsed_tags = smart_parser.parse_markup_tags(raw_text)
        clean_text = smart_parser.strip_tags(raw_text)
                # ═══ CEK TRANSKRIP & FOOTAGE (peringatan dini) ═══
        if not shotlist_files:
            try:
                from transcript_check import run_checks, format_report
                _chk = run_checks(raw_text, vo_dur, plan_mode, proj_dir)
                send_message(chat_id, format_report(_chk, folder_name))
            except Exception as e:
                print(f"[check] dilewati: {type(e).__name__}: {str(e)[:160]}")
        # ═════════════════════════════════════════════════

        words, units, unit_texts = align_whisper(vo_padat, clean_text, vo_dur, model_name=cfg.WHISPER_MODEL)
                # ═══ DETEKSI SHOTLIST MODE (BARU) ═══
        
        
        if shotlist_files:
            print("[main] Shotlist terdeteksi, beralih ke mode Dokumenter.")
            from shotlist_parser import parse_file
            from asset_resolver import resolve_all
            from telegram_card import format_shotlist_card

            shotlist = parse_file(shotlist_files[0])
            
            all_files = []
            for root, _, files in os.walk(proj_dir):
                for f in files:
                    if f.lower().endswith(('.mp4', '.mov', '.jpg', '.png')):
                        rel_path = os.path.relpath(os.path.join(root, f), proj_dir)
                        all_files.append(rel_path)

            resolution = resolve_all(shotlist, all_files)

            state = {
                "folder_name": folder["name"], "folder_id": folder_id,
                "plan_mode": plan_mode, "plan_source": "shotlist",
                "shotlist_mode": True,
                "vo_dur": vo_dur, "theme": cfg.safe_theme(theme_override if theme_override != "auto" else "hutan"),
                "topic": os.path.basename(shotlist_files[0]),
                "segments": shotlist["segments"],
                "asset_resolution": resolution,
                "words": words, "units": units,
                "overlays": [], "hook_lines": [], "keywords": [], "cta_text": "",
                "clip_hints": {}, "usable_names": all_files, "excluded_clips": []
            }

            for path in (plan_path, legacy_state_path):
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(state, fh, ensure_ascii=False, indent=2)
            upload_or_update_file(drive, folder_id, plan_path, "plan.json", "application/json")
            upload_or_update_file(drive, folder_id, legacy_state_path, "plan_state.json", "application/json")

            card_text = format_shotlist_card(shotlist, resolution)
            send_message(chat_id, card_text)

            if mode == "plan":
                return
            
            send_message(chat_id, "⚠️ Mode shotlist baru mendukung 'plan'. Render akan diimplementasi di langkah berikutnya.")
            return
        # ═══ AKHIR DETEKSI SHOTLIST ═══
        client = _ensure_anthropic_client()
        
        plan = run_auto_director(client, clean_text, cfg.DEFAULT_STYLE_NOTE, project_note, model=model, parsed_tags=parsed_tags)
                        # ═══ PIXABAY AUTO-BROLL ═══
        if False:  # Pixabay dimatikan
            from pixabay_helper import download_pixabay_video
            keywords = plan.get("keywords", [])
            print(f"[main] Mencari B-roll Pixabay untuk {len(keywords[:4])} kata kunci...")

            for kw in keywords[:4]:
                print(f"[main] Mengunduh footage untuk: {kw}")
                paths = download_pixabay_video(kw, proj_dir, per_page=1)
                for p in paths:
                    # Wajib diunggah ke Drive, kalau tidak hilang saat job render
                    upload_or_update_file(drive, folder_id, p, os.path.basename(p), "video/mp4")
        # ═════════════════════════
        clips = scan_local_clips(proj_dir, work_dir, extract_frames=True)
        clip_hints = run_auto_broll(client, clips, unit_texts, words, proj_dir, model=model, scenes=plan.get("scenes"))

        scene_pairs_path = os.path.join(proj_dir, "scene_pairs.json")
        try:
            scene_pairs = json.load(open(scene_pairs_path, encoding="utf-8")) if os.path.exists(scene_pairs_path) else []
        except Exception as e:
            print(f"(!) Gagal membaca scene_pairs.json: {e}")
            scene_pairs = []

        labels_path = os.path.join(proj_dir, "clip_labels.json")
        if os.path.exists(labels_path):
            upload_or_update_file(drive, folder_id, labels_path, "clip_labels.json", "application/json")

        state = _build_state(folder, folder_id, plan, scene_pairs, clip_hints, clips, words, units, vo_dur, plan_mode, theme_override, cfg)
        for path in (plan_path, legacy_state_path):
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(state, fh, ensure_ascii=False, indent=2)
        upload_or_update_file(drive, folder_id, plan_path, "plan.json", "application/json")
        upload_or_update_file(drive, folder_id, legacy_state_path, "plan_state.json", "application/json")

        send_approval_card(
            chat_id,
            state,
            plan_path=plan_path,
            include_actions=(mode == "plan"),
        )
        if mode == "plan":
            return

        send_message(chat_id, f"🚀 <b>Auto-render:</b> <code>{html.escape(folder_name)}</code> ({plan_mode})...")

    # ── CABANG 2: EDIT ─────────────────────────────────────────────────────
    elif mode == "edit":
        assets = download_project_assets(drive, folder_id, proj_dir, include_media=False)
        state = _load_downloaded_plan_state(proj_dir, assets["downloaded"])

        plan_mode = state.get("plan_mode", "SHORT")
        os.environ["VIDEO_MODE"] = plan_mode
        
        import config as cfg
        import smart_parser
        from pipeline import apply_edit_command

        state = apply_edit_command(state, edit_cmd)
        state.setdefault("plan_mode", plan_mode)
        dropped_overlays = []
        state["overlays"] = smart_parser.sync_overlays_for_plan(
            state.get("overlays", []),
            state.get("words", []),
            state.get("vo_dur", 0.0),
            has_hook=bool(state.get("hook_lines")),
            has_cta=bool(state.get("cta_text")),
            dropped_overlays=dropped_overlays,
        )
        state["dropped_overlays"] = dropped_overlays

        for path in (plan_path, legacy_state_path):
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(state, fh, ensure_ascii=False, indent=2)
        upload_or_update_file(drive, folder_id, plan_path, "plan.json", "application/json")
        upload_or_update_file(drive, folder_id, legacy_state_path, "plan_state.json", "application/json")
        send_approval_card(chat_id, state, plan_path=plan_path)
        return

    # ── CABANG 3: RENDER ───────────────────────────────────────────────────
    elif mode == "render":
        assets = download_project_assets(drive, folder_id, proj_dir, include_media=True)
        state = _load_downloaded_plan_state(proj_dir, assets["downloaded"])

        plan_mode = state.get("plan_mode", "SHORT")
        
        # ── KUNCI PERBAIKAN: Set env DULU, baru import ──
        os.environ["VIDEO_MODE"] = plan_mode
        import config as cfg

        send_message(chat_id, f"🎬 <b>Disetujui!</b> Render <b>{plan_mode}</b> ({state.get('vo_dur',0):.1f} dtk)...")

    # ── FALLTHROUGH: EKSEKUSI RENDER ───────────────────────────────────────
    if state.get("shotlist_mode"):
        from pipeline_shotlist import render_final_video_shotlist
        final_mp4 = render_final_video_shotlist(state, proj_dir, work_dir)
    else:
        from pipeline import render_final_video
        final_mp4 = render_final_video(state, proj_dir, work_dir)
    
    uploaded = upload_or_update_file(drive, folder_id, final_mp4, mime_type="video/mp4")
    
    link = uploaded.get("webViewLink", "https://drive.google.com")
    size_mb = os.path.getsize(final_mp4) / (1024 * 1024)
    
    done_msg = (
        f"✅ <b>RENDER SELESAI!</b>\n\n"
        f"🎬 Mode: <b>{plan_mode}</b>\n"
        f"📁 File: <code>{html.escape(os.path.basename(final_mp4))}</code> ({size_mb:.1f} MB)\n"
        f"🔗 <a href=\"{link}\">Buka Video di Google Drive</a>"
    )

    if plan_mode == "LONG":
        send_message_long(chat_id, done_msg)
    else:
        send_message(chat_id, done_msg)


if __name__ == "__main__":
    main()