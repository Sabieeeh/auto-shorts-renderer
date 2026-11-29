"""
telegram_card.py — Mengubah output resolver menjadi pesan HTML untuk Telegram.
"""
import html
from typing import Dict, Any

_TIER_ICON = {
    1: "✅", 2: "✅", 2.5: "⚠️", 3: "⚠️", 4: "❌"
}
_TIER_LABEL = {
    1: "Lokal", 2: "Lisensi", 2.5: "Cocok Longgar", 3: "Remotion", 4: "Butuh File"
}

def format_shotlist_card(shotlist: dict, resolution: dict) -> str:
    lines = []
    lines.append("🎬 <b>SHOTLIST SIAP DITINJAU</b>")
    lines.append(f"📊 <b>Total:</b> {shotlist['n_segments']} segmen, {shotlist['n_shots']} shot\n")

    need_file = 0
    ready = 0

    for seg in shotlist.get("segments", []):
        seg_no = seg["seg_no"]
        t0, t1 = seg["t_start"], seg["t_end"]
        
        lines.append(f"<b>[{seg_no:02d}]</b> <code>{t0:.0f}-{t1:.0f}s</code> — <i>\"{html.escape(seg['vo'][:50])}...\"</i>")
        
        for i, shot in enumerate(seg["shots"], 1):
            key = f"seg_{seg_no:03d}_shot_{i}"
            res = resolution.get(key, {})
            tier = res.get("tier", 4)
            icon = _TIER_ICON.get(tier, "❌")
            label = _TIER_LABEL.get(tier, "Unknown")
            path = html.escape(res.get("path", "—"))
            desc = html.escape(shot["desc"][:45])
            
            if tier == 4:
                need_file += 1
                lines.append(f"  {icon} {desc} → <b>{label}</b>")
            else:
                ready += 1
                lines.append(f"  {icon} {desc} → <code>{path[-25:]}</code>")

            # Tambahkan overlay jika ada di shot ini (opsional, agar tidak terlalu panjang)
            # if shot.get("overlays"):
            #     for ov in shot["overlays"]:
            #         lines.append(f"      ✨ {ov['type']}")

    lines.append("\n📈 <b>Status:</b>")
    lines.append(f"✅ Siap: {ready} shot")
    if need_file > 0:
        lines.append(f"❌ Butuh file: {need_file} shot")
        lines.append(f"\nSilakan upload file yang kurang ke folder <code>footage_lokal/</code> di Drive, lalu jalankan <code>plan</code> ulang.")
    else:
        lines.append(f"\n🎉 Semua shot resolved. Siap render!")
        
    return "\n".join(lines)

if __name__ == "__main__":
    import sys
    from shotlist_parser import parse_file
    from asset_resolver import resolve_all

    if len(sys.argv) < 2: sys.exit(1)
    
    shotlist = parse_file(sys.argv[1])
    
    mock_files = [
        "footage_lokal/01_timelapse_jakarta_macet.mp4",
        "footage_lokal/jalan_setapak_hutan_baduy.mov",
        "footage_lisensi/seba_iring_iringan.mp4",
        "footage_lokal/matahari_terbit_bukit.mp4"
    ]
    
    res = resolve_all(shotlist, mock_files)
    msg = format_shotlist_card(shotlist, res)
    
    print("=== MULAI PESAN TELEGRAM ===")
    print(msg)
    print("=== AKHIR PESAN TELEGRAM ===")
