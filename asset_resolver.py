"""
asset_resolver.py — Mencocokkan setiap shot dari shotlist ke file asli di Drive.
Tier 1: Footage Lokal (nama file cocok dengan deskripsi shot)
Tier 2: Footage Lisensi (ditandai di script)
Tier 3: Generated (peta, diagram, timeline - dibuat Remotion)
Tier 4: Placeholder (butuh footage dari user)
"""
import re
import os
from typing import List, Dict, Any, Optional

def _normalize(text: str) -> str:
    # Hanya ambil huruf dan angka, jadikan lowercase
    return re.sub(r"[^a-z0-9\s]", " ", text.lower())

def _fuzzy_match(desc: str, files: List[str], threshold: float = 0.4) -> Optional[str]:
    """Cocokkan deskripsi shot dengan nama file berdasarkan irisan kata."""
    if not files: return None
    desc_words = set(_normalize(desc).split())
    best_file, best_score = None, 0.0
    
    for f in files:
        file_words = set(_normalize(os.path.basename(f)).split())
        if not file_words: continue
        # Skor = jumlah kata yang sama / total kata file
        overlap = len(desc_words & file_words)
        score = overlap / len(file_words) if file_words else 0
        
        if score > best_score:
            best_file, best_score = f, score
            
    return best_file if best_score >= threshold else None

def resolve_all(shotlist: dict, available_files: List[str]) -> Dict[str, Any]:
    """
    Iterasi semua shot di shotlist, tentukan tier dan file-nya.
    Output: dict dengan key 'seg_XXX_shot_Y'
    """
    resolution = {}
    
    # Filter file berdasarkan folder (jika user menaruh di subfolder)
    local_files = [f for f in available_files if "footage_lokal/" in f]
    license_files = [f for f in available_files if "footage_lisensi/" in f]
    all_media = [f for f in available_files if f.lower().endswith(('.mp4', '.mov', '.jpg', '.png'))]

    for seg in shotlist.get("segments", []):
        seg_no = seg["seg_no"]
        for i, shot in enumerate(seg["shots"], 1):
            key = f"seg_{seg_no:03d}_shot_{i}"
            desc = shot["desc"]
            role = shot.get("role", "stock")
            
            # 1. Coba cari di footage_lokal
            match = _fuzzy_match(desc, local_files)
            if match:
                resolution[key] = {"path": match, "tier": 1, "status": "OK"}
                continue
                
            # 2. Coba cari di footage_lisensi
            match = _fuzzy_match(desc, license_files)
            if match:
                resolution[key] = {"path": match, "tier": 2, "status": "OK (Lisensi)"}
                continue
                
            # 3. Cek apakah ini visual generated (peta, diagram, dll)
            low_desc = desc.lower()
            if any(k in low_desc for k in ["peta", "diagram", "timeline", "terbelah", "animasi", "grafik"]):
                resolution[key] = {"path": "GENERATED", "tier": 3, "status": "Remotion"}
                continue
                
            # 4. Cari match longgar di semua file
            match = _fuzzy_match(desc, all_media, threshold=0.2)
            if match:
                resolution[key] = {"path": match, "tier": 2.5, "status": "Match Longgar"}
                continue
                
            # 5. Placeholder
            resolution[key] = {"path": "PLACEHOLDER", "tier": 4, "status": "Butuh File"}
            
    return resolution

if __name__ == "__main__":
    import json, sys
    from shotlist_parser import parse_file
    
    if len(sys.argv) < 2: sys.exit(1)
    shotlist = parse_file(sys.argv[1])
    
    # Mock file untuk testing (nanti diganti list file dari Drive asli)
    mock_files = [
        "footage_lokal/01_timelapse_jakarta_macet.mp4",
        "footage_lokal/jalan_setapak_hutan_baduy.mov",
        "footage_lisensi/seba_iring_iringan.mp4",
        "footage_lokal/matahari_terbit_bukit.mp4"
    ]
    
    res = resolve_all(shotlist, mock_files)
    print(json.dumps(res, indent=2))
